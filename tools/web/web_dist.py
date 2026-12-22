"""网页发布只带运行所需的文件。离线包另附一份中文使用说明。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import shutil
import zipfile

from web_serve import ROOT, WEB, CACHE, PAGES, ASSET

SITE = ROOT / 'output/site'
ARCHIVE = ROOT / 'output/web/潮南热电厂_网页漫游.zip'
README = '使用说明.md'


def source(name):
    path = WEB / name
    if path.resolve() != path or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f'网页资源缺失或路径异常，请先同步网页：{name}')
    return path


def files():
    # 仅允许已知的静态文件以及目录表中依序引用的模型分块。
    # 不遍历来源目录，避免带入快捷脚本、个人文件和上一版遗留的模型。
    catalog = source('assets/catalog.js').read_text('utf8')
    rows = json.loads(catalog.split('window.CN_MAP=', 1)[-1].split(';', 1)[0])
    if not rows or not any(row[5] == 0 for row in rows):
        raise ValueError('目录表中没有首屏模型')
    names = set(PAGES)
    names.update(f'assets/{key}.js' for key in
                 ('version', 'catalog', 'environment', 'tower', 'forest', 'mobile', 'surfaces'))
    for i, row in enumerate(rows):
        if row[0] != f'sector-{i:02}.js':
            raise ValueError(f'第 {i} 个模型分块名称异常')
        names.add('assets/' + row[0])
    return {name: source(name) for name in sorted(names)}


def index_html(paths):
    # 给入口脚本和样式附上内容版本，子路径部署时无需指定域名和仓库名。
    html = paths['index.html'].read_text('utf8')
    def stamp(match):
        kind, name = match.groups()
        digest = hashlib.sha256(paths[name].read_bytes()).hexdigest()[:16]
        return f'{kind}="{name}?v={digest}"'
    return re.sub(r'(src|href)="([^"?]+)\?v=[^"]*"', stamp, html).encode('utf8')


def generated_site():
    if not SITE.exists():
        return
    for item in SITE.rglob('*'):
        rel = item.relative_to(SITE).as_posix()
        if item.resolve() == item:
            if rel == 'assets' and item.is_dir():
                continue
            if item.is_file() and (rel in PAGES or ASSET.fullmatch(rel)):
                continue
        raise ValueError(f'已保留含额外文件或链接的 output/site，请检查 {rel}')


def publish(*, site=False, archive=False):
    paths = files()
    index = index_html(paths)
    for directory in [CACHE, SITE, ARCHIVE.parent]:
        if directory.resolve() != directory:
            raise ValueError(f'发布目录不能使用链接：{directory.relative_to(ROOT)}')
    CACHE.mkdir(parents=True, exist_ok=True)
    if site:
        generated_site()
    with TemporaryDirectory(dir=CACHE, prefix='publish-') as tmp:
        work = Path(tmp)
        if archive:
            dest = work / 'web.zip'
            ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as z:
                for name, path in paths.items():
                    if name == 'index.html':
                        z.writestr(name, index)
                    else:
                        z.write(path, name)
                z.write(source(README), README)
            with zipfile.ZipFile(dest) as z:
                if set(z.namelist()) != set(paths) | {README} or z.testzip() is not None:
                    raise ValueError('离线包回读校验失败')
        if site:
            SITE.parent.mkdir(parents=True, exist_ok=True)
            stage = work / 'site'
            (stage / 'assets').mkdir(parents=True)
            for name, path in paths.items():
                if name == 'index.html':
                    (stage / name).write_bytes(index)
                else:
                    shutil.copyfile(path, stage / name)
            old = work / 'previous'
            if SITE.exists():
                SITE.rename(old)
            try:
                stage.rename(SITE)
            except OSError:
                if old.exists():
                    old.rename(SITE)
                raise
            print('静态站点', SITE.relative_to(ROOT), len(paths), '个文件', flush=True)
        if archive:
            dest.replace(ARCHIVE)
            print('网页离线包', ARCHIVE.relative_to(ROOT), ARCHIVE.stat().st_size, '字节', flush=True)
