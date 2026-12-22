"""从网页桌面资源生成手机贴图包。执行 python -B tools/web/web_mobile_assets.py，无需启动 Blender。"""
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TILES = ('asphalt', 'concrete', 'plaster', 'metal', 'gravel')


def asset_dir():
    rel = Path(os.environ.get('CN_WEB_ASSETS') or 'web/assets')
    folder = (ROOT / rel).resolve()
    if rel.anchor or not folder.is_relative_to(ROOT):
        raise ValueError('CN_WEB_ASSETS 必须是项目内的相对路径')
    return folder


def read_js(folder, name, key):
    text = (folder / name).read_text('utf8')
    prefix, sep, body = text.partition('window.' + key)
    if not sep or not body.lstrip().startswith('='):
        raise ValueError(f'{name} 缺少 {key}')
    value = body.lstrip()[1:].strip().removesuffix(';')
    if key == 'CN_TEXTURES.stack':
        # tower.js 的数据网址由单引号包裹，始终作为数据读取，不执行 JavaScript。
        if not re.fullmatch(r"""(['"])data:image/[\w.+-]+;base64,[\w+/=]+\1""", value):
            raise ValueError('tower.js 中的贴图格式不正确')
        return value[1:-1], prefix
    return json.loads(value), prefix


def encode(data):
    return base64.b64encode(data).decode('ascii')


def compact(value):
    return json.dumps(value, separators=(',', ':'), allow_nan=False)


def resize(key, url):
    raw = base64.b64decode(url.split(',', 1)[1], validate=True)
    tree = key == 'tree'
    size = {'sky': (1024, 512), 'stack': (512, 2048), 'tree': (1024, 1024)}.get(key, (512, 512))
    mode = 'RGBA' if tree else 'RGB'
    with Image.open(BytesIO(raw)) as image:
        original = image.size
        reduced = image.convert(mode).resize(size, Image.Resampling.LANCZOS)
    buf = BytesIO()
    if key.endswith('Aux') or key == 'sky':
        # 高度、粗糙度和环境遮蔽分居三个通道，避免色度抽样损伤独立数据。
        kind = 'jpeg'
        reduced.save(buf, 'JPEG', quality=93, optimize=True, subsampling=0)
    else:
        kind = 'webp'
        reduced.save(buf, 'WEBP', quality=92 if key in ('stack', 'tree', 'ash') else 89,
                     method=4, exact=True)
    payload = buf.getvalue()
    with Image.open(BytesIO(payload)) as check:
        check.load()
        if check.size != size or check.mode != mode:
            raise ValueError(f'{key} 缩放或通道校验失败')
        if tree and check.getextrema()[3] != reduced.getextrema()[3]:
            raise ValueError('树木透明通道校验失败')
    print(key, original, '→', size, len(payload), flush=True)
    return f'data:image/{kind};base64,' + encode(payload), original[0]*original[1], size[0]*size[1]


def pack_trees(trees):
    # 源数据保留三位小数。按各列最小值取无符号差值，常量列不占逐株空间。
    values = np.asarray(trees, dtype='f8').reshape(-1, 7)
    units = np.array([1000, 1000, 1000, 1000, 1000, 1, 1000])
    integers = np.rint(values * units).astype('i8')
    if not np.isfinite(values).all() or not np.array_equal(integers / units, values):
        raise ValueError('树木落点表不符合三位小数精度或树种编号格式')
    origin = integers.min(0) if len(values) else np.zeros(7, 'i8')
    delta = integers - origin
    widths = [(int(col.max(initial=0)).bit_length() + 7) // 8 for col in delta.T]
    if max(widths) > 4:
        raise ValueError('树木跨度超出了可编码范围')
    packed = np.empty((len(values), sum(widths)), dtype='u1')
    offset = 0
    for col, width in zip(delta.T, widths):
        # 大端字节序使 JS 按字节累乘即可，避免 32 位有符号溢出。
        for n in reversed(range(width)):
            packed[:, offset] = (col >> (8*n)) & 255
            offset += 1
    print('林木', len(values), '株，每株', sum(widths), '字节，共', packed.nbytes, '字节')
    return len(values), origin.tolist(), widths, units.tolist(), encode(packed.tobytes())


# 两套渲染器都将回调中的七列即时复制到自己的八列实例缓冲。
# 不建立、也不保留数万个 JS 子数组。每次遍历复用一行，便于切换渲染器时重新读取。
READER = """(function(n,origin,width,units,encoded){
 return {length:n,forEach(fn,self){
  const row=new Float32Array(7),raw=atob(encoded);
  let p=0;
  for(let i=0;i<n;i++){
   for(let j=0;j<7;j++){
    let q=0;
    for(let k=0;k<width[j];k++)q=q*256+raw.charCodeAt(p++);
    row[j]=(q+origin[j])/units[j];
   }
   fn.call(self,row,i,this);
  }
 }};
})"""


def main():
    folder = asset_dir()
    textures, credits = read_js(folder, 'surfaces.js', 'CN_TEXTURES')
    textures['stack'], _ = read_js(folder, 'tower.js', 'CN_TEXTURES.stack')
    forest, _ = read_js(folder, 'forest.js', 'CN_FOREST')
    required = {tile + suffix for tile in TILES for suffix in ('', 'Aux')} | {'sky', 'stack', 'ash'}
    missing = required.difference(textures)
    if missing:
        raise ValueError(f'缺失表面贴图 {sorted(missing)}')
    small = {}
    before = after = 0
    for key, value in [*textures.items(), ('tree', forest['atlas'])]:
        url, source_pixels, output_pixels = resize(key, value)
        before += source_pixels
        after += output_pixels
        if key == 'tree':
            forest['atlas'] = url
        else:
            small[key] = url
    args = pack_trees(forest.pop('trees'))
    script = (credits + '// 手机资源由 tools/web/web_mobile_assets.py 生成。\n'
              + 'window.CN_TEXTURES=' + compact(small) + ';\n'
              + 'window.CN_FOREST=' + compact(forest) + ';\n'
              + 'window.CN_FOREST.trees=' + READER + '(' + ','.join(map(compact, args)) + ');\n')
    target = folder / 'mobile.js'
    stage = folder / 'mobile.js.part'
    stage.write_text(script, encoding='utf8', newline='\n')
    stage.replace(target)
    old = sum((folder / name).stat().st_size for name in ('surfaces.js', 'tower.js', 'forest.js'))
    print(target.relative_to(ROOT), old, '→', target.stat().st_size, '字节')
    print('解码 RGBA8 基础层', before*4, '→', after*4, '字节')


if __name__ == '__main__':
    main()
