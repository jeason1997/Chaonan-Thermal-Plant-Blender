"""打包项目现有扫描贴图。运行 python -B tools/web/web_textures.py，无需启动 Blender。"""
import base64
from io import BytesIO
import json
import os
from pathlib import Path

import av
import numpy as np
from PIL import Image
from scipy import fft, ndimage

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'blender/materials'
DEST = ROOT / os.environ.get('CN_WEB_ASSETS','web/assets') / 'surfaces.js'
CACHE = ROOT / 'tmp/web/textures'
TILES = {
    'asphalt': 'worn_asphalt',
    'concrete': 'concrete_floor_02',
    'plaster': 'grey_plaster_03',
    'metal': 'rusty_metal_03',
    'gravel': 'gravel_concrete_04',
}
SIZE = (1024, 1024)


def tile(path, mode='RGB'):
    with Image.open(path) as im:
        assert im.size == (2048, 2048), path
        return im.convert(mode).resize(SIZE, Image.Resampling.LANCZOS)


def height_from_normal(path):
    # 从原 GL 切线空间法线积分出周期高度。图像行号朝下，因此 Y 分量与 X 符号相反。
    # 屏蔽低频漂移，避免 JPEG 法线的微小均值误差造成整面墙的倾斜。
    v = np.asarray(tile(path), dtype='f') / 127.5 - 1.
    nz = np.clip(v[..., 2], .26, 1.)
    gx, gy = -v[..., 0] / nz, v[..., 1] / nz
    h, w = nz.shape
    wx = fft.rfftfreq(w).astype('f')[None, :] * (2 * np.pi)
    wy = fft.fftfreq(h).astype('f')[:, None] * (2 * np.pi)
    dx = 1j * wx
    dy = 1j * wy
    if w % 2 == 0:
        dx[:, -1] = 0
    if h % 2 == 0:
        dy[-1, :] = 0
    energy = wx**2 + wy**2 + (.058)**2
    spec = (dx.conj()*fft.rfft2(gx) + dy.conj()*fft.rfft2(gy)) / energy
    return fft.irfft2(spec, s=(h, w))


def auxiliary(folder):
    # 打包线性数据 R 高度、G 粗糙度、B 局部遮蔽。缺失的 AO 从邻域高差近似。
    path = folder / 'Displacement_2k.jpg'
    if path.exists():
        z = np.asarray(tile(path, 'L'), dtype='f') / 255.
    else:
        z = height_from_normal(folder / 'nor_gl_2k.jpg')
    q0, q1, q2 = np.quantile(z, [.01, .5, .99])
    height = np.clip(.5 + (z - q1) / max(2.45*max(q2-q1, q1-q0), 1.e-6), 0., 1.)
    rough = np.asarray(tile(folder / 'Rough_2k.jpg', 'L'), dtype='f') / 255.
    shade = np.zeros_like(height)
    for scale, weight in [(1., .68), (4., .37), (13., .18)]:
        mean = ndimage.gaussian_filter(height, scale, mode='wrap')
        shade += weight * np.maximum(0., mean-height)
    ao = np.clip(1.-shade, .46, 1.)
    return Image.fromarray(np.rint(np.stack((height, rough, ao), axis=-1)*255).astype('u1'))


def sky():
    # 等距圆柱投影保持不变。把线性 RGBE 的高亮压缩到浏览器可直接显示的 sRGB。
    path = SRC / 'sky/kloofendal_overcast_puresky_2k.hdr'
    with av.open(str(path)) as src:
        frame = next(src.decode(video=0))
        rgb = frame.to_ndarray(format='gbrpf32le')
        assert rgb.shape == (1024, 2048, 3) and np.isfinite(rgb).all()
    luminance = rgb @ np.array([.2126, .7152, .0722], dtype='f')
    peak_y, peak_x = np.unravel_index(luminance.argmax(), luminance.shape)
    print('天空最亮方向（左上原点）', int(peak_x), int(peak_y))
    rgb = np.clip(rgb / (1.05 + luminance[..., None]), 0., 1.)
    srgb = np.where(rgb <= .0031308, 12.92*rgb, 1.055*rgb**(1/2.4)-.055)
    return Image.fromarray(np.rint(srgb*255).astype('u1'))


def pack(key, image):
    io = BytesIO()
    image.save(io, format='JPEG', quality=92 if key.endswith('Aux') else 90, subsampling=0, optimize=True)
    data = io.getvalue()
    with Image.open(BytesIO(data)) as im:
        assert im.size == image.size and im.mode == 'RGB'
        px = np.asarray(im, dtype='f') / 255.
        mean = np.mean(px, axis=(0, 1), dtype=np.float64)
        luma = float(mean @ [.2126, .7152, .0722])
        print(key, len(data), '均值', np.round(mean, 4), '亮度', round(luma, 4))
        if key.endswith('Aux'):
            assert .46 < np.median(px[..., 0]) < .54
            assert px[..., 0].std() > .02 and .6 < mean[2] <= 1.
    return 'data:image/jpeg;base64,' + base64.b64encode(data).decode('ascii')


def main():
    images = {}
    for key, stem in TILES.items():
        folder = SRC / stem
        images[key] = pack(key, tile(folder/'Diffuse_2k.jpg'))
        images[key+'Aux'] = pack(key+'Aux', auxiliary(folder))
    images['sky'] = pack('sky', sky())
    images['ash'] = pack('ash', Image.open(ROOT / 'tmp/web/export/coating.png').convert('RGB'))
    scene=json.loads((ROOT/'tmp/web/export/scene.json').read_text('utf8'))
    for i in range(scene['images']):
        im=Image.open(ROOT/f'tmp/web/export/uv{i}.png').convert('RGB')
        images['uv'+str(i)]=pack('uv'+str(i),im.resize(SIZE,Image.Resampling.LANCZOS))
    credits = json.loads((SRC / 'credits.json').read_text(encoding='utf8'))
    lines = ['// 由 tools/web/web_textures.py 生成。扫描贴图及天空来自 Poly Haven，CC0。']
    for item in credits:
        lines.append('// ' + item['name'] + ' · ' + ', '.join(item['authors']) + ' · ' + item['source'])
    lines.append('window.CN_TEXTURES = ' + json.dumps(images, indent=1) + ';')
    DEST.parent.mkdir(exist_ok=True, parents=True)
    CACHE.mkdir(exist_ok=True, parents=True)
    tmp = CACHE / 'surfaces.js.part'
    tmp.write_text('\n'.join(lines)+'\n', encoding='utf8')
    tmp.replace(DEST)
    print('已打包', DEST.relative_to(ROOT), DEST.stat().st_size)


if __name__ == '__main__':
    main()
