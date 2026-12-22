"""将 Rec.2100 PQ 16 位 RGB 帧制成带静态元数据的 HEVC Main 10 漫游成片。"""
import argparse
import struct
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from tempfile import NamedTemporaryFile

import av
import numpy as np

from encode_master import ROOT, COUNT, FPS, SIZE, TICK, read_png, sequence, check_faststart


FRAMES = ROOT / "tmp/tour/hdr10/frames"
WORK = ROOT / "tmp/tour/encoder_hdr10"
TARGET = ROOT / "潮南漫游_A_720p30_HDR10.mp4"
# 虚拟母版 P3 D65，黑位 0.005、峰值 1600 cd/m²。码流使用 BT.2020 容器。
MASTER = "G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(16000000,50)"
SIGNAL = (9, 9, 16, 1)  # BT.2020 NCL、BT.2020 原色、ST 2084、有限范围

# ST 2084 绝对光度转换。查表保留完整 16 位精度，不能在 PQ 码值上直接乘增益。
M1, M2 = 2610 / 16384, 2523 / 32
C1, C2, C3 = 3424 / 4096, 2413 / 128, 2392 / 128


def pq(nits):
    x = (nits / 10000) ** M1
    return 65535 * ((C1 + C2*x) / (1 + C3*x)) ** M2


def luminance_table():
    p = (np.arange(65536, dtype=np.float64) / 65535) ** (1 / M2)
    return 10000 * (np.maximum(0, p-C1) / (C2-C3*p)) ** (1 / M1)


LIGHT = luminance_table()
TARGET_LIGHT = np.minimum(1600, LIGHT + 600 * np.clip((LIGHT-400)/600, 0, 1)**3)
FIRST_BRIGHT = LIGHT.searchsorted(400, side="right")


def check_original(path):
    # 项目导出的静帧含 1600 尼特母版标记。拦截它们，避免二次延展。
    with path.open("rb") as fp:
        fp.seek(8)
        while len(header := fp.read(8)) == 8:
            length, tag = struct.unpack(">I4s", header)
            if tag in (b"IDAT", b"IEND"):
                return
            if tag == b"mDCV" and length == 24:
                if fp.read(24)[16:20] == struct.pack(">I", 16000000):
                    raise ValueError(f"{path.name} 已标记 1600 尼特，请使用 Blender 原始 PQ PNG")
                return
            fp.seek(length + 4, 1)


def read_frames(paths, size=SIZE):
    decoder = av.CodecContext.create("png", "r")
    decoder.thread_count = 1
    decoder.options = {"err_detect": "crccheck+explode"}
    for path in paths:
        check_original(path)
        f = read_png(path, decoder, size)
        if (f.color_primaries, f.color_trc, f.colorspace, f.color_range) != (9, 16, 0, 2):
            raise ValueError(f"{path.name} 缺少 Rec.2100 PQ 满幅 RGB 标记，请核对源帧")
        p = f.planes[0]
        dtype = ">u2" if f.format.name == "rgb48be" else "<u2"
        rgb = np.ndarray((f.height, f.width, 3), dtype, buffer=p,
                         strides=(p.line_size, 6, 2)).astype(np.uint16)
        peak = np.maximum(np.maximum(rgb[:,:,0], rgb[:,:,1]), rgb[:,:,2])
        yield rgb, peak


def measure(paths, size=SIZE):
    # 正比例缩放保留最大通道，PQ 单调。因此先查扩展后的 MaxRGB，
    # 再对全片取单像素最大值和各帧空间平均值的最大值。
    cll = fall = 0.0
    print(f"亮度测量 0/{len(paths)}", flush=True)
    for i, (_, peak) in enumerate(read_frames(paths, size), 1):
        light = TARGET_LIGHT[peak]
        cll = max(cll, light.max())
        fall = max(fall, light.mean())
        if i % 45 == 0 or i == len(paths):
            print(f"亮度测量 {i}/{len(paths)}", flush=True)
    values = (round(cll), round(fall))
    print(f"扩展后 MaxCLL {cll:.3f}、MaxFALL {fall:.3f} 尼特，写入 {values}", flush=True)
    return values


def extend(rgb, peak):
    # 仅对超过 400 尼特的像素计算线性光增益，暗部和中间调逐码保留。
    out = rgb.astype(np.float32)
    mask = peak >= FIRST_BRIGHT
    if mask.any():
        high = peak[mask]
        gain = TARGET_LIGHT[high] / LIGHT[high]
        out[mask] = pq(LIGHT[rgb[mask]] * gain[:, None])
    return out


def chroma(delta):
    # HEVC 色度位置 0。垂直两行取均值，水平方向以偶数列为中心低通后抽样。
    rows = (delta[0::2] + delta[1::2]) * .5
    a, b = rows[:, ::2], rows[:, 1::2]
    out = .5*a + .25*b
    out[:, 1:] += .25*b[:, :-1]
    out[:, 0] += .25*a[:, 0]
    return out


def convert(rgb, peak, index, size=SIZE):
    # 输入已经是 BT.2020 原色的 PQ 信号，直接作非恒定亮度矩阵，不再套色调映射。
    red, green, blue = np.moveaxis(extend(rgb, peak), 2, 0)
    y = .2627*red + .6780*green + .0593*blue
    f = av.VideoFrame(*size, "yuv420p10le")
    def write(plane, values):
        area = np.ndarray((plane.height, plane.width), "<u2", buffer=plane,
                          strides=(plane.line_size, 2))
        area[:] = np.rint(values)
    u = np.rint(chroma(blue-y)*(448/(65535*(1-.0593))))
    v = np.rint(chroma(red-y)*(448/(65535*(1-.2627))))
    # 低于高光上限的区域保持不变。明点和邻近颜色共用 4:2:0 色度时，
    # 仅在过亮的块内收敛色度，避免彩色边缘把反算的 RGB 峰值推过上限。
    codes = np.rint(64 + y*(876/65535))
    block_y = np.maximum(np.maximum(codes[0::2,0::2],codes[0::2,1::2]),np.maximum(codes[1::2,0::2],codes[1::2,1::2]))
    cp = (876/896)*np.maximum(np.maximum(1.4746*v,1.8814*u),-.16455313*u-.57135313*v)
    k = np.clip((738.-block_y)/np.maximum(cp,.01),0.,1.)
    u = np.rint(u*k)
    v = np.rint(v*k)
    np.minimum(codes,754.,out=codes)
    write(f.planes[0], codes)
    write(f.planes[1], 512+u)
    write(f.planes[2], 512+v)
    f.colorspace, f.color_primaries, f.color_trc, f.color_range = SIGNAL
    f.pts, f.time_base = index, TICK
    return f


def check_metadata(frame, light):
    # 从解码后的 FFmpeg 帧侧数据读取两种 SEI。母版结构按 RGB、白点、最小和最大亮度排列。
    data = {d.type.name: bytes(d) for d in frame.side_data.values()
            if d.type.name in ("MASTERING_DISPLAY_METADATA", "CONTENT_LIGHT_LEVEL")}
    m = data.get("MASTERING_DISPLAY_METADATA", b"")
    if len(m) < 88 or struct.unpack_from("=2i", m, 80) != (1, 1):
        raise ValueError("缺少有效的母版色度和亮度数据")
    measured = tuple(Fraction(*struct.unpack_from("=2i", m, i)) for i in range(0, 80, 8))
    expected = tuple(Fraction(n, 50000) for n in
                     (34000,16000,13250,34500,7500,3000,15635,16450))
    if measured != expected + (Fraction(1, 200), 1600):
        raise ValueError("母版色度或亮度与 P3 D65 1600 尼特不符")
    # 独立复核现有成片时，先读取首帧的亮度值，再校验各帧的一致性。
    if light is None:
        raw = data.get("CONTENT_LIGHT_LEVEL", b"")
        if len(raw) != 8:
            raise ValueError("缺少有效的内容亮度数据")
        light = struct.unpack("=2I", raw)
        if not 0 <= light[1] <= light[0] <= 1600 or not light[0]:
            raise ValueError("内容亮度数据超出母版标记范围")
    if data.get("CONTENT_LIGHT_LEVEL") != struct.pack("=2I", *light):
        raise ValueError("缺少内容亮度数据或 MaxCLL、MaxFALL 不一致")
    return light


@contextmanager
def checked_stream(path, count, size):
    check_faststart(path)
    total = count * TICK
    with av.open(str(path)) as video:
        if len(video.streams) != 1 or len(video.streams.video) != 1:
            raise ValueError("应当只有一条视频轨道")
        stream = video.streams.video[0]
        c = stream.codec_context
        if (c.width, c.height) != size:
            raise ValueError(f"视频尺寸应为 {size[0]}×{size[1]}，收到 {c.width}×{c.height}")
        if (c.name, c.profile, c.codec_tag, c.pix_fmt) != ("hevc","Main 10","hvc1","yuv420p10le"):
            raise ValueError("不是 hvc1 Main 10 4:2:0 视频")
        if (c.colorspace,c.color_primaries,c.color_trc,c.color_range) != SIGNAL:
            raise ValueError("视频色彩标记错误")
        if (stream.frames != count or stream.average_rate != FPS or stream.duration is None
                or stream.duration*stream.time_base != total or video.duration is None
                or abs(video.duration-total*av.time_base) > 1):
            raise ValueError("帧数、帧率或时长不符")
        yield video, stream


def inspect_release(path, count, size):
    """重建进度页时快速辨别错误文件。发布前仍会逐帧校验。"""
    with checked_stream(path, count, size) as (video, stream):
        frame = next(video.decode(stream), None)
        if frame is None or frame.is_corrupt:
            raise ValueError("无法解码成片首帧")
        return check_metadata(frame, None)


def verify(path, count, light=None, size=SIZE):
    print(f"校验 0/{count}", flush=True)
    with checked_stream(path, count, size) as (video, stream):
        seen = 0
        for f in video.decode(stream):
            if (f.is_corrupt or (f.width,f.height) != size or f.format.name != "yuv420p10le"
                    or (f.colorspace,f.color_primaries,f.color_trc,f.color_range) != SIGNAL):
                raise ValueError(f"回读第 {seen+1} 帧时发现画面规格异常")
            if (f.pts is None or f.pts*f.time_base != seen*TICK
                    or (f.duration and f.duration*f.time_base != TICK)):
                raise ValueError(f"第 {seen+1} 帧时码或长度异常")
            light = check_metadata(f, light)
            seen += 1
            if seen % 180 == 0 or seen == count:
                print(f"校验 {seen}/{count}", flush=True)
        if seen != count:
            raise ValueError(f"实际解码 {seen} 帧，应为 {count} 帧")
    return light


def encode(paths, target, *, hold=1, size=SIZE):
    """输入原始 PQ PNG，以指定的原生宽高编码。每张原图只转换一次，再按 hold 定帧。"""
    if not isinstance(hold, int) or hold < 1:
        raise ValueError("每张图至少显示一帧")
    if len(size) != 2 or not all(isinstance(n, int) and n > 0 and n % 2 == 0 for n in size):
        raise ValueError("4:2:0 视频宽高必须为正偶数")
    size = tuple(size)
    count = len(paths) * hold
    target.parent.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    def snapshot():
        return [(s.st_size, s.st_mtime_ns) for s in (path.stat() for path in paths)]
    initial = snapshot()
    light = measure(paths, size)
    print(f"编码 0/{count}", flush=True)
    params = ("log-level=error:qpmax=12:sao=0:cbqpoffs=-3:crqpoffs=-3:hdr10=1:hdr10-opt=1:range=limited:chromaloc=0:"
              "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:"
              f"master-display={MASTER}:max-cll={light[0]},{light[1]}")
    with NamedTemporaryFile(dir=WORK, delete=False, suffix=".mp4") as tmp:
        pending = Path(tmp.name)
    try:
        opts = {"movflags": "+faststart+write_colr", "movie_timescale": "30000"}
        with av.open(str(pending), "w", options=opts) as video:
            s = video.add_stream("libx265", rate=FPS)
            s.width, s.height = size
            s.pix_fmt = "yuv420p10le"
            s.options = {"x265-params": params, "preset":"medium", "crf":"10", "profile":"main10"}
            c = s.codec_context
            c.codec_tag, c.time_base = "hvc1", TICK
            c.colorspace,c.color_primaries,c.color_trc,c.color_range = SIGNAL
            for i, (rgb, peak) in enumerate(read_frames(paths, size)):
                frame = convert(rgb, peak, i*hold, size)
                for offset in range(hold):
                    frame.pts = i*hold + offset
                    video.mux(s.encode(frame))
                    sent = i*hold + offset + 1
                    if sent % 30 == 0 or sent == count:
                        print(f"编码 {sent}/{count}", flush=True)
            video.mux(s.encode(None))
        print("正在逐帧回读检查 HDR10 和时码", flush=True)
        verify(pending, count, light, size)
        if snapshot() != initial:
            raise ValueError("编码期间原图发生变化，取消发布")
        print("正在发布校验通过的成片", flush=True)
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)
    print(f"{target.name}  {count} 帧  {FPS} fps  {float(count*TICK):.6f} 秒")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-count", type=int, help="只测试前若干帧，写入测试目录")
    n = parser.parse_args().test_count
    try:
        if n is None:
            encode(sequence(FRAMES, COUNT), TARGET)
        else:
            if not 1 <= n <= COUNT:
                parser.error(f"测试帧数必须在 1 至 {COUNT} 之间")
            encode([FRAMES / f"{i:04d}.png" for i in range(1, n+1)], WORK / f"检查_{n}帧.mp4")
    except (OSError, ValueError, av.FFmpegError) as e:
        parser.exit(1, f"编码失败，{e}\n")
