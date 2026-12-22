"""将 A 版 900 张 16 位 RGB PNG 压制为 720p30 成片，--archive 单独制作 10 位存档。"""
import argparse
import struct
from fractions import Fraction
from pathlib import Path
from tempfile import NamedTemporaryFile

import av
from av.video.reformatter import Interpolation, VideoReformatter


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp/tour/encoder_master"
SOURCE = ROOT / "tmp/tour/lane_8spp/frames"
SIZE = (1280, 720)
FPS, COUNT = 30, 900
TICK = Fraction(1, FPS)
FILTER = Interpolation.LANCZOS | Interpolation.ACCURATE_RND | Interpolation.FULL_CHR_H_INP


def sequence(folder, count):
    names = [f"{i:04d}.png" for i in range(1, count + 1)]
    actual = {p.name for p in folder.iterdir()
              if p.is_file() and p.suffix.lower() == ".png" and p.stem.isdecimal()}
    missing = set(names) - actual
    if missing:
        raise ValueError(f"缺 {len(missing)} 帧，首个缺帧为 {min(missing)}")
    extra = actual.difference(names)
    if extra:
        raise ValueError(f"发现多余的编号帧 {min(extra)}")
    return [folder / name for name in names]


def read_png(path, decoder, size=SIZE):
    data = path.read_bytes()
    if (not data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") or
            not data.endswith(b"\0\0\0\0IEND\xaeB\x60\x82") or len(data) < 45):
        raise ValueError(f"{path.name} 不是完整的 PNG")
    if struct.unpack_from(">IIBB", data, 16) != (*size, 16, 2):
        raise ValueError(f"{path.name} 必须是 {size[0]}×{size[1]} 的 16 位 RGB PNG")
    # FFmpeg 的 PNG 解码器也能处理帧间差分。每张独立静帧必须标为关键帧。
    packet = av.Packet(data)
    packet.is_keyframe = True
    try:
        frames = decoder.decode(packet)
    except av.FFmpegError as error:
        raise ValueError(f"{path.name} 解码失败，{error}") from error
    if len(frames) != 1 or frames[0].is_corrupt:
        raise ValueError(f"{path.name} 未解出完整的单帧图像")
    f = frames[0]
    if (f.width, f.height) != size or f.format.name not in ("rgb48be", "rgb48le"):
        raise ValueError(f"{path.name} 解码格式异常，收到 {f.width}×{f.height} {f.format.name}")
    return f


def check_faststart(path):
    # 按 MP4 顶层盒子长度跳读，避免在压缩视频内容里误匹配 moov 字样。
    with path.open("rb") as fp:
        while header := fp.read(8):
            if len(header) != 8:
                break
            size, key = struct.unpack(">I4s", header)
            if key == b"moov":
                return
            if key == b"mdat":
                break
            if size == 1:
                size = int.from_bytes(fp.read(8), "big") - 8
            if size < 8:
                break
            fp.seek(size - 8, 1)
    raise ValueError("播放索引没有置于视频数据之前")


def verify(path, count, archive):
    check_faststart(path)
    total = count * TICK
    expected = ("hevc", "yuv444p10le", "hvc1") if archive else ("h264", "yuv420p", "avc1")
    with av.open(str(path)) as video:
        if len(video.streams) != 1 or len(video.streams.video) != 1:
            raise ValueError("只允许一个视频轨道")
        stream = video.streams.video[0]
        c = stream.codec_context
        if (c.name, c.pix_fmt, c.codec_tag) != expected:
            raise ValueError(f"编码格式异常，收到 {c.name} {c.pix_fmt} {c.codec_tag}")
        if (c.colorspace, c.color_primaries, c.color_trc, c.color_range) != (1, 1, 1, 1):
            raise ValueError("BT.709 色彩或有限范围标记错误")
        if stream.average_rate != FPS or stream.frames != count:
            raise ValueError(f"轨道标记异常，收到 {stream.frames} 帧，{stream.average_rate} fps")
        if stream.duration is None or stream.duration * stream.time_base != total:
            raise ValueError("视频轨道时长不符")
        if video.duration is None or abs(video.duration - total * av.time_base) > 1:
            raise ValueError("MP4 容器时长不符")
        seen = 0
        for f in video.decode(stream):
            if f.is_corrupt or (f.width, f.height) != SIZE or f.format.name != expected[1]:
                raise ValueError(f"回读第 {seen + 1} 帧时图像或尺寸异常")
            if f.pts is None or f.pts * f.time_base != seen * TICK:
                raise ValueError(f"回读第 {seen + 1} 帧时显示时间不连续")
            if f.duration and f.duration * f.time_base != TICK:
                raise ValueError(f"回读第 {seen + 1} 帧时单帧时长异常")
            seen += 1
        if seen != count:
            raise ValueError(f"只解出 {seen} 帧，应为 {count} 帧")


def encode(folder, target, *, archive=False, count=COUNT):
    paths = sequence(folder, count)
    decoder = av.CodecContext.create("png", "r")
    decoder.thread_count = 1
    decoder.options = {"err_detect": "crccheck+explode"}
    converter = VideoReformatter()
    encoder = "libx265" if archive else "libx264"
    fmt = "yuv444p10le" if archive else "yuv420p"
    options = {"crf": "8" if archive else "12", "preset": "slow"}
    if archive:
        options["x265-params"] = "log-level=error"
    WORK.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=WORK, delete=False, suffix=".mp4") as tmp:
        pending = Path(tmp.name)
    try:
        mux = {"movflags": "+faststart", "movie_timescale": "30000"}
        with av.open(str(pending), "w", options=mux) as video:
            stream = video.add_stream(encoder, rate=FPS)
            stream.width, stream.height = SIZE
            stream.pix_fmt = fmt
            stream.options = options
            c = stream.codec_context
            c.time_base = TICK
            c.colorspace = c.color_primaries = c.color_trc = c.color_range = 1
            if archive:
                c.codec_tag = "hvc1"
            for i, path in enumerate(paths):
                # AgX 已烘焙到成图。直接从 RGB48 转到交付位深，避免中间 RGB8 量化。
                rgb = read_png(path, decoder)
                f = converter.reformat(
                    rgb, format=fmt, interpolation=FILTER,
                    src_color_range="JPEG", dst_color_range="MPEG",
                    dst_colorspace="ITU709", dst_color_primaries=1, dst_color_trc=1)
                f.pts, f.time_base = i, TICK
                video.mux(stream.encode(f))
                if (i + 1) % 90 == 0:
                    print(f"{encoder} 已送入 {i + 1}/{count} 帧", flush=True)
            video.mux(stream.encode(None))
        print("编码结束，正在逐帧回读检查", flush=True)
        verify(pending, count, archive)
        # 只在容器关闭且时码和图像全部通过验证后，才用同盘重命名发布成片。
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)
    print(f"{target.name}  {fmt}  {count} 帧  {FPS} fps  {count / FPS:.6f} 秒")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true",
                        help="只生成 HEVC 10 位 4:4:4 CRF 8 存档，保留 H.264 兼容版")
    args = parser.parse_args()
    suffix = "_10bit" if args.archive else ""
    try:
        encode(SOURCE, ROOT / f"潮南漫游_A_720p30{suffix}.mp4", archive=args.archive)
    except (OSError, ValueError, av.FFmpegError) as error:
        parser.exit(1, f"编码失败，{error}\n")
