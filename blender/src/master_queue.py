"""高画质漫游的本地队列。仅在本工程内更新状态和检查点，断电后可从完整帧继续。"""
from pathlib import Path
from datetime import datetime, timedelta
from html import escape
from time import monotonic, sleep, time
import argparse, ctypes, json, msvcrt, os, queue, re, shutil, subprocess, sys, threading, traceback

ROOT=Path(__file__).resolve().parents[1]
T=ROOT/'tmp'
JOB=T/'tour/hdr10'
FRAMES=JOB/'frames'
STATE=JOB/'status.json'
PAGE=ROOT/'漫游渲染进度.html'
LOG=ROOT/'logs/漫游HDR10渲染.log'
STOP=JOB/'暂停'
PROJECT=ROOT/'潮南热电厂.blend'
COUNT=900
HERO=(1,181,451,900)
LOCK=JOB/'render.lock'

def replace(path, text):
    tmp=path.with_name(path.name+'.part')
    tmp.write_text(text,encoding='utf8')
    for _ in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            sleep(.2)
    print('文件被其他程序占用，稍后刷新',path.name,flush=True)

def intact(f):
    try:
        with f.open('rb') as s:
            if s.read(26)!=bytes.fromhex('89504e470d0a1a0a0000000d4948445200000500000002d01002'):
                return False
            s.seek(-12,2)
            return s.read()==bytes.fromhex('0000000049454e44ae426082')
    except OSError:
        return False

def files():
    return {int(f.stem):f for f in FRAMES.glob('????.png') if f.stem.isdecimal() and 1<=int(f.stem)<=COUNT}

class Status:
    def __init__(self):
        self.done={i for i,f in files().items() if intact(f)}
        self.latest=max(self.done,default=0,key=lambda i:(FRAMES/f'{i:04}.png').stat().st_mtime)
        self.samples=0
        self.frame=0
        self.times=[]
        self.pid=None
        self.last=0
        self.phase='准备场景'
        self.detail=''
    def report(self,phase=None,force=False):
        if phase:
            self.phase=phase
        if not force and monotonic()-self.last<7:
            return
        self.last=monotonic()
        now=datetime.now()
        recent=self.times[-30:]
        avg=sum(recent)/len(recent) if recent else 0
        remaining=COUNT-len(self.done)
        eta=(now+timedelta(seconds=remaining*avg)).strftime('%m 月 %d 日 %H:%M') if len(recent)>=3 and remaining else ''
        data=dict(status=self.phase,updated=now.isoformat(timespec='seconds'),supervisor=os.getpid(),
                  blender=self.pid,frame=self.frame,samples=self.samples,done=len(self.done),total=COUNT,
                  latest=self.latest,average=round(avg,2),eta=eta,detail=self.detail)
        replace(STATE,json.dumps(data,ensure_ascii=False,indent=2))
        percent=len(self.done)/COUNT*100
        msg=f'第 {self.frame:04} 帧　·　固定采样 8 次' if self.frame else self.detail
        path=f'tmp/tour/hdr10/frames/{self.latest:04}.png'
        img=f'<a href="{path}"><img src="{path}" alt="最近一帧"></a>' if self.latest else ''
        links=''.join(f'<a href="tmp/tour/hdr10/frames/{i:04}.png">第 {i} 帧</a>' for i in HERO if i in self.done)
        for name,title in [('潮南漫游_A_720p30_HDR10.mp4','播放 HDR10 成片')]:
            if (ROOT/name).is_file():
                links+=f'<a href="{name}">{title}</a>'
        estimated=f'依最近 {len(recent)} 帧粗估，约 {eta} 出齐图像。' if eta else '近景和空中的每帧用时会有差别。'
        auto='' if self.phase in ('已完成','已暂停','已停止') else '<meta http-equiv="refresh" content="15">'
        replace(PAGE,f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{auto}
<title>厂房内街 · 漫游渲染</title>
<style>body{{background:#111823;color:#ecf2fb;font:16px/1.7 "Microsoft YaHei",sans-serif;max-width:920px;margin:4vh auto;padding:0 5vw;font-variant-numeric:tabular-nums}}h1{{font-size:clamp(23px,4vw,36px);margin:.25em 0}}header,footer{{color:#a3b1c6;font-size:14px}}section{{display:flex;justify-content:space-between;flex-wrap:wrap;color:#91dcc8}}progress{{width:100%;height:12px;accent-color:#73d7bf}}img{{width:100%;display:block;border-radius:6px;margin:12px 0}}nav a{{color:#93c9ff;text-decoration:none;display:inline-block;margin:0 26px 8px 0}}footer{{margin-top:12px}}</style>
<header>潮南热电厂　 /　 A · 厂房内街　 /　 HDR10　 /　 1280 × 720　 30 fps　 30 秒</header>
<h1>{escape(self.phase)}　{len(self.done)} / 900</h1>
<section><span>{escape(msg)}</span><span>{percent:.2f}%</span></section>
<progress value="{len(self.done)}" max="900"></progress>
{img}<nav>{links}</nav>
<footer>更新于 {now:%Y-%m-%d %H:%M:%S}　{estimated}<br>
Cycles · 每像素 8 次采样 · 线性 EXR + PQ 16 位中间帧 · HEVC Main 10　<br>
浏览器显示的 PQ 中间帧可能偏暗，最终效果以 HDR10 播放为准。<br>当前显示最近完成的第 {self.latest} 帧。页面每 15 秒刷新，关闭页面不影响任务。若更新时间长时间停滞，请检查日志。</footer></html>""")

def executable():
    search=[os.getenv('BLENDER'),shutil.which('blender')]
    for base in [Path.home()/'AppData/Local/Programs',Path(os.getenv('LOCALAPPDATA','.'))/'Programs',
                 Path(os.getenv('ProgramFiles','.'))]:
        search.append(base/'Blender Foundation/Blender 5.2/blender.exe')
    for p in search:
        if p and Path(p).is_file():
            return Path(p)
    raise FileNotFoundError('找不到 Blender 5.2，需设置 BLENDER')

def child_env():
    env=os.environ.copy()
    for k in ('TMP','TEMP','TMPDIR','HOME','USERPROFILE','BLENDER_USER_RESOURCES','OPTIX_CACHE_PATH',
              'CUDA_CACHE_PATH','LOCALAPPDATA','XDG_CACHE_HOME'):
        env[k]=str(T)
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    return env

def run_frames(status,log):
    import av
    from encode_master import read_png
    check=av.CodecContext.create('png','r')
    # 续算时逐一解码校验，把损坏的帧留在原目录供诊断。
    for i,path in files().items():
        try:
            read_png(path,check)
        except (OSError,ValueError,av.FFmpegError):
            path.rename(path.with_suffix(f'.{time():.0f}.bad'))
            status.done.discard(i)
    picked=[]
    for i in range(1,COUNT+1):
        if i not in status.done and i not in picked:
            picked.append(i)
    if not picked or STOP.exists():
        return
    if shutil.disk_usage(JOB).free<12*1024**3:
        raise RuntimeError('可用空间少于 12 GiB，保留现有帧')
    cmd=[str(executable()),'-b','--factory-startup','--disable-autoexec','--debug-cycles',PROJECT.name,
         '--python-exit-code','5','-P','src/render_master.py','--',
         '--resume','--frames',*map(str,picked)]
    p=subprocess.Popen(cmd,cwd=ROOT,env=child_env(),creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
    status.pid=p.pid
    status.report('正在载入正式场景',True)
    lines=queue.Queue()
    def drain():
        try:
            for raw in p.stdout:
                lines.put(raw.decode('utf8','replace').strip())
        finally:
            lines.put(None)
    threading.Thread(target=drain,daemon=True).start()
    mem=(ctypes.c_ulonglong*8)()
    mem[0]=64
    checkpoint=0.
    try:
        while True:
            try:
                line=lines.get(timeout=1.)
            except queue.Empty:
                line=''
            if line is None:
                break
            if monotonic()-checkpoint>1.:
                checkpoint=monotonic()
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(mem) and (mem[2]>>20<2000 or mem[4]>>20<2650):
                    raise RuntimeError('为工作桌面保留内存，已停止当前帧')
                status.report()
            start=re.match(r'开始正式帧 (\d+)',line)
            batch=re.search(r'\| Rendered (\d+) samples in .*seconds per sample',line)
            finish=re.match(r'完成正式帧 (\d+) ([\d.]+)',line)
            if start:
                status.frame=int(start[1])
                status.samples=0
                status.report('正在渲染',True)
            elif batch:
                status.samples+=int(batch[1])
                continue
            elif finish:
                i=int(finish[1])
                read_png(FRAMES/f'{i:04}.png',check)
                status.done.add(i)
                status.latest=i
                status.times.append(float(finish[2]))
                status.frame=0
                status.samples=0
                status.report('已保存正式帧',True)
            elif line and 'cycles ' in line and not re.search('ERROR|Error|failed|Total render time|Average time per sample',line):
                continue
            if line and not line.startswith('|'):
                print(line,file=log,flush=True)
        if p.wait():
            raise RuntimeError(f'Blender 返回 {p.returncode}，已保留可用帧，请检查日志')
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait()
        status.pid=None

def check_source():
    # 断点跟随同一份场景。同名文件保存过之后，不允许把两次建模结果拼成一部影片。
    from hashlib import sha256
    digest=sha256()
    with PROJECT.open('rb') as source:
        for block in iter(lambda:source.read(1<<20),b''):
            digest.update(block)
    stamp=JOB/'source.sha256'
    key=digest.hexdigest()
    if files() and (not stamp.exists() or stamp.read_text('ascii').strip()!=key):
        raise RuntimeError('主工程已更改或旧帧缺少来源记录。请先归档 tmp/tour/hdr10，再开始新批次。')
    replace(stamp,key)

def main():
    os.chdir(ROOT)
    FRAMES.mkdir(exist_ok=True,parents=True)
    LOG.parent.mkdir(exist_ok=True,parents=True)
    with LOCK.open('a+b') as lock, LOG.open('a',encoding='utf8') as log:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            print('队列已运行，无需重复启动。')
            return
        print(datetime.now(),'检查已有帧',file=log,flush=True)
        status=Status()
        try:
            check_source()
            if '--continue' in sys.argv:
                STOP.unlink(missing_ok=True)
            status.report('正在校验已完成帧',True)
            run_frames(status,log)
            status.frame=0
            if STOP.exists():
                status.report('已暂停',True)
                return
            if len(status.done)!=COUNT:
                raise RuntimeError('图像序列未完整写入，请检查日志')
            check_source()
            status.report('正在编码和校验 HDR10',True)
            cmd=[sys.executable,'-B','src/encode_hdr10.py']
            subprocess.run(cmd,env=child_env(),cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                           stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,check=True)
            status.detail='已验证 HDR10 成片'
            status.report('已完成',True)
        except Exception as exc:
            traceback.print_exc(file=log)
            status.frame=0
            status.detail=str(exc)
            status.report('已停止',True)
            raise

if __name__=='__main__':
    main()
