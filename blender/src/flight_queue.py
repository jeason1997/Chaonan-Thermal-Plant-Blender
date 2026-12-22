"""可续算的全天候 4K 漫游队列。独占锁保护同一批帧，所有子进程无窗口运行。"""
from datetime import datetime,timedelta
import os,sys,msvcrt,subprocess,time,json,traceback,re,ctypes,shutil
from hashlib import file_digest
sys.dont_write_bytecode=True
from master_queue import child_env,executable,replace
from flight_render import ROOT,PROJECT,VIDEO,BASE,JOB,FRAMES,COUNT,STOP
from flight_check import inspect,frame_path
from flight_status import STAGES,encoding_stage,publish
LOG=JOB/'queue.log'
STATE=JOB/'status.json'
FLAGS=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS

class Queue:
    def __init__(self,log):
        self.log=log
        self.pid=None
        self.done=set()
        self.frame=self.latest=0
        self.eta=''
        self.times={}
        self.info=''
        self.update=0.
        self.stage=0
        self.stage_done=None
        for path in [JOB/'initial.log',LOG]:
            if path.exists():
                for f,d in re.findall(r'完成正式帧 (\d+) ([0-9.]+)',path.read_text('utf8',errors='replace')):
                    self.times[int(f)]=float(d)

    def report(self,phase,detail='',end=False):
        now=datetime.now()
        useful=[s for i,s in self.times.items() if i in self.done]
        recent=useful[-120:]
        avg=sum(recent)/len(recent) if recent else 0.
        remaining=COUNT-len(self.done)
        eta=''
        if len(recent)>=3 and remaining>0 and not end:
            eta=(now+timedelta(seconds=avg*remaining)).strftime('%m月%d日 %H:%M')
        data=dict(phase=phase,updated=now.strftime('%Y-%m-%d %H:%M:%S'),done=len(self.done),
                  total=COUNT,frame=self.frame,latest=self.latest,average=round(avg,2),
                  eta=eta,detail=detail,finished=end,worker=os.getpid(),child=self.pid)
        # done 仅指渲染帧数量。终态也可能是失败或暂停，不能把 finished 当作发布成功。
        data.update(stage=self.stage,stage_name=STAGES[self.stage],
                    stage_done=self.stage_done if self.stage else len(self.done))
        if end and phase=='已完成':
            info=VIDEO.stat()
            data.update(video_bytes=info.st_size,video_modified_ns=info.st_mtime_ns)
        replace(STATE,json.dumps(data,ensure_ascii=False,indent=2))
        try:
            publish(data)
        except Exception:
            traceback.print_exc(file=self.log)
        self.update=time.monotonic()

    def accept(self,i,show):
        try:
            inspect(i,show)
        except (OSError,ValueError) as ex:
            print('图像未通过解码，保留原文件并重算',i,ex,file=self.log,flush=True)
            if frame_path(i).is_file():frame_path(i).rename(JOB/f'{i:04}.{time.time_ns()}.bad.png')
            return False
        self.done.add(i)
        if show:self.latest=i
        return True

    def scan(self):
        self.done.clear()
        self.latest=0
        self.report('检查已保存的帧')
        found=sorted((p for p in FRAMES.glob('????.png') if p.stem.isdecimal() and 0<int(p.stem)<=COUNT),
                     key=lambda p:p.stat().st_mtime_ns)
        for path in found:
            if STOP.exists():return
            self.accept(int(path.stem),path==found[-1])
            if time.monotonic()-self.update>10:self.report('检查已保存的帧')

    def run(self,cmd,encoding=False):
        phase='编码并核验 HDR10' if encoding else '载入 4K 场景'
        if encoding:self.stage,self.stage_done=1,0
        self.report(phase)
        p=subprocess.Popen(cmd,cwd=ROOT,env=child_env(),creationflags=FLAGS,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        self.pid=p.pid
        try:
            for raw in p.stdout:
                line=raw.decode('utf8','replace').strip()
                if not line:continue
                print(datetime.now().isoformat(timespec='seconds'),line,file=self.log,flush=True)
                start=re.match(r'开始正式帧 (\d+)',line)
                finished=re.match(r'完成正式帧 (\d+) ([0-9.]+)',line)
                if start:
                    if not (JOB/'source.sha256').exists():self.check_source()
                    self.frame=int(start[1])
                    self.report('正在渲染')
                elif finished:
                    i=int(finished[1])
                    self.times[i]=float(finished[2])
                    if not self.accept(i,True):raise RuntimeError(f'第 {i} 帧校验失败')
                    self.frame=0
                    self.report('已写入正式帧')
                elif encoding:
                    if STOP.exists():
                        p.terminate()
                        p.wait()
                        return 0
                    event=encoding_stage(line,COUNT)
                    if event is not None:self.stage,self.stage_done=event
                    self.report(phase,line[-135:])
                elif time.monotonic()-self.update>22:self.report(phase)
            return p.wait()
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()
            self.pid=None

    def check_source(self):
        # 场景中的图像均已打包。续算前确认当前工程仍与这一批缓存帧匹配。
        path=JOB/'source.sha256'
        if not PROJECT.is_file():
            if path.exists() and any(FRAMES.glob('????.png')):
                raise RuntimeError('本批次的动画工程已移走，请先恢复与这些帧匹配的工程。')
            return
        with PROJECT.open('rb') as fp:
            digest=file_digest(fp,'sha256').hexdigest()
        if path.exists() and digest!=path.read_text('ascii').strip() and any(FRAMES.glob('????.png')):
            raise RuntimeError('工程已变化。请保留现有帧，另存整个 production_coast 目录后再启动新批次。')
        replace(path,digest)

    def execute(self):
        self.check_source()
        self.scan()
        failures=0
        while len(self.done)<COUNT and not STOP.exists():
            src=PROJECT if PROJECT.is_file() else BASE
            cmd=[str(executable()),'-b','--factory-startup','--disable-autoexec',str(src.relative_to(ROOT)),
                 '--python-exit-code','5','-P','src/flight_render.py','--','--resume']
            before=len(self.done)
            code=self.run(cmd)
            if STOP.exists():break
            if code==0 and len(self.done)==COUNT:break
            if len(self.done)>before:failures=0
            failures+=1
            if failures>2 or shutil.disk_usage(JOB).free<24*1024**3:
                raise RuntimeError(f'Blender 返回 {code}，请查阅队列日志，已完成帧均保留')
            self.report('等待重试','稍后从最近的有效帧继续')
            time.sleep(20*failures)
            self.scan()
        self.frame=0
        if not STOP.exists():
            if len(self.done)!=COUNT:raise RuntimeError('图像序列不完整')
            self.check_source()
            VIDEO.parent.mkdir(parents=True,exist_ok=True)
            if self.run([sys.executable,'-B','-u','src/flight_encode.py'],encoding=True):
                raise RuntimeError('编码或逐帧回读未通过，原始图像已保留')
        if STOP.exists():self.report('已暂停','已完成的图像已保存',True)
        elif VIDEO.is_file() and VIDEO.stat().st_size:
            self.stage,self.stage_done=4,COUNT
            self.report('已完成','4K HDR10 成片已通过逐帧回读',True)
        else:raise RuntimeError('未生成成片')

def main():
    os.chdir(ROOT)
    FRAMES.mkdir(exist_ok=True,parents=True)
    if '--pause' in sys.argv:
        STOP.touch()
        return
    with (JOB/'render.lock').open('a+b') as lock,LOG.open('a',encoding='utf8') as logfile:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            print('已有渲染队列运行中。')
            return
        if '--resume' in sys.argv:STOP.unlink(missing_ok=True)
        print(datetime.now(),'队列开始',os.getpid(),file=logfile,flush=True)
        q=Queue(logfile)
        try:
            q.execute()
        except Exception as exc:
            traceback.print_exc(file=logfile)
            q.report('已停止',str(exc),True)
            raise
        finally:
            print(datetime.now(),'结束',file=logfile,flush=True)

if __name__=='__main__':main()
