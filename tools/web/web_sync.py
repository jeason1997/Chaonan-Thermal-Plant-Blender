"""从本工程保存过的 Blender 文件生成离线网页资源。先完整校验再发布，不改源文件。"""
from argparse import ArgumentParser
from pathlib import Path
import subprocess,sys,json,os,time,uuid,zlib,base64,re
from datetime import datetime
from web_dist import publish

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'blender/src'))
WEB=ROOT/'web'
CACHE=ROOT/'tmp/web'

def signature(blend):
    s=blend.stat()
    return (s.st_size,s.st_mtime_ns)

def once(blend,package):
    start=time.monotonic()
    stamp=signature(blend)
    label=datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
    dest=CACHE/('pending-'+label)
    dest.mkdir(parents=True)
    env=dict(os.environ,CN_WEB_BLEND=str(blend.relative_to(ROOT)),CN_WEB_ASSETS=str(dest.relative_to(ROOT)),
             PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',TEMP=str(CACHE),TMP=str(CACHE),TMPDIR=str(CACHE),
             OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for script in ('web_geometry','web_textures','web_forest','web_pack','web_mobile_assets'):
        print('开始',script,'（只读源工程）',flush=True)
        subprocess.run([sys.executable,'-B',f'tools/web/{script}.py'],cwd=ROOT,env=env,check=True)
    for name in ('environment','tower','forest','surfaces','catalog','mobile'):
        assert (dest/(name+'.js')).stat().st_size>50,name
    index=json.loads((dest/'catalog.js').read_text('utf8').split('window.CN_MAP=')[1].split(';')[0])
    for k,(name,nv,ni,size,_,tier) in enumerate(index):
        assert tier in range(9) and ni<=56000*3
        buf=(dest/name).read_bytes()
        assert buf.startswith(f'CN_SECTOR({k},"'.encode())
        blob=base64.b64decode(buf.split(b'"')[1],validate=True)
        assert len(blob)==size and len(zlib.decompress(blob))==nv*10+ni*4
    info=json.loads((CACHE/'export/scene.json').read_text('utf8'))
    assert sum(p[2] for p in index if p[5]!=8)==3*info['report']['三角面']
    if signature(blend)!=stamp:raise RuntimeError('导出期间源工程又被保存，保留旧版网页，请重新运行。')
    version=dict(id=label,source=blend.name,size=stamp[0],modified=stamp[1]//1000000,
                 report=info['report'],approximated=len(info['fallbacks']))
    (dest/'version.js').write_text('window.CN_VERSION='+json.dumps(version,ensure_ascii=False)+';\n','utf8')
    # 原子重命名只涉及本工具在工程内生成的资源目录。上一份资源保留在缓存，方便恢复。
    live=WEB/'assets'
    backup=CACHE/('previous-'+label)
    if live.is_symlink() or live.resolve().parent!=WEB.resolve():raise ValueError('资源目录链接无效')
    allowed=r'(?:(?:catalog|environment|surfaces|tower|forest|version|mobile)|sector-\d+)\.js'
    if live.exists() and any(not p.is_file() or p.is_symlink() or not re.fullmatch(allowed,p.name) for p in live.iterdir()):
        raise ValueError('生成目录中存在其他文件，已保留现有网页。请检查 web/assets。')
    if live.exists():live.rename(backup)
    try:dest.rename(live)
    except Exception:
        if backup.exists():backup.rename(live)
        raise
    if backup.exists():
        # 滚动保留上一轮生成文件，避免每次保存都累计一整套约百兆的扇区。
        last=CACHE/'previous-assets'
        last.mkdir(exist_ok=True)
        if last.is_symlink() or last.resolve().parent!=CACHE.resolve():raise ValueError('备份目录链接无效')
        for part in backup.iterdir():part.replace(last/part.name)
        backup.rmdir()
    print('网页已更新，请刷新原标签页。',version,'用时',round(time.monotonic()-start,1),'秒',flush=True)
    if package:publish(site=True,archive=True)
    return stamp

def main():
    p=ArgumentParser()
    p.add_argument('source',nargs='?',type=Path,help='相对于项目根目录的 Blender 文件')
    p.add_argument('--watch',action='store_true',help='监看所选工程的保存操作')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--zip',action='store_true',help='从 Blender 同步并生成站点和离线包')
    mode.add_argument('--zip-only',action='store_true',help='仅用已有网页生成离线包')
    mode.add_argument('--site-only',action='store_true',help='仅用已有网页生成 output/site')
    args=p.parse_args()
    if args.site_only or args.zip_only:
        if args.watch or args.source:p.error('仅发布已有网页时不能同时指定监看或工程文件')
        return publish(site=args.site_only,archive=args.zip_only)
    from flight_render import PROJECT
    CACHE.mkdir(parents=True,exist_ok=True)
    source=(ROOT/(args.source or PROJECT)).resolve(strict=True)
    if not source.is_relative_to(ROOT) or source.suffix.lower()!='.blend':
        raise ValueError('请选择本工程目录中的已保存 .blend 文件。')
    # 由操作系统对导出缓存加锁，中途退出自动释放。
    import msvcrt
    with (CACHE/'sync.lock').open('a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('另一个网页导出正在使用缓存，请稍后再试。')
        if not args.watch:return once(source,args.zip)
        print('监看工程保存，按 Ctrl+C 退出。',source.name,flush=True)
        version=WEB/'assets/version.js'
        previous=None
        if version.is_file():
            saved=json.loads(version.read_text('utf8').split('=',1)[1].strip().rstrip(';'))
            stamp=signature(source)
            if (saved['source'],saved['size'],saved['modified'])==(source.name,stamp[0],stamp[1]//1000000):previous=stamp
        while True:
            time.sleep(2)
            try:
                cur=signature(source)
                if cur==previous:continue
                time.sleep(3)
                if signature(source)!=cur:continue
                previous=cur
                once(source,args.zip)
            except FileNotFoundError as exc:
                if source.exists():print('缺少导出依赖，等待下一次保存。',exc,flush=True)
                continue
            except Exception as exc:print('同步失败，等待下一次保存。',exc,flush=True)
if __name__=='__main__':
    main()
