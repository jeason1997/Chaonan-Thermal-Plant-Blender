"""将逐帧漫游图像直接编码成等帧率 H.264 预览，核验通过后再替换成片。"""
import argparse
from fractions import Fraction
from pathlib import Path
from tempfile import NamedTemporaryFile

import av
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def verify(path, fps, count):
    # 用有理数核对轨道时长和每一帧的显示时刻，包括编码器延迟输出的尾帧。
    total = Fraction(count, 1) / fps
    with av.open(str(path)) as video:
        stream = video.streams.video[0]
        if stream.average_rate != fps or stream.frames != count:
            raise ValueError(f"轨道异常，读到 {stream.frames} 帧，帧率 {stream.average_rate}")
        if stream.duration is None or stream.duration * stream.time_base != total:
            raise ValueError(f"视频轨道时长应为 {float(total):.6f} 秒")
        if video.duration is None or abs(video.duration - total * av.time_base) > 1:
            raise ValueError("容器时长与视频轨道不一致")
        seen = 0
        for frame in video.decode(stream):
            if frame.pts is None or frame.pts * frame.time_base != seen / fps:
                raise ValueError(f"第 {seen + 1} 帧显示时间异常")
            seen += 1
        if seen != count:
            raise ValueError(f"实际只解码到 {seen} 帧，应为 {count} 帧")


def encode(folder, target, fps=24, count=720, tail=None, split=0):
    fps = Fraction(fps)
    if fps <= 0 or count <= 0:
        raise ValueError("帧率与总帧数必须为正数")
    names = [f"{i:04d}.png" for i in range(1, count + 1)]
    actual = {p.name for p in folder.iterdir()
              if p.suffix.lower() == ".png" and p.stem.isdecimal() and p.is_file()}
    source=[(tail if tail and k>=split else folder)/name for k,name in enumerate(names)]
    for name,path in zip(names,source):
        if not path.is_file():
            raise ValueError(f"缺少连续帧 {name}")
    extras = actual.difference(names)
    if extras:
        raise ValueError(f"序列含额外编号帧 {min(extras)}，请核对 --count")
    with Image.open(source[0]) as first:
        w, h = first.size
    if w % 2 or h % 2:
        raise ValueError(f"yuv420p 要求宽高均为偶数，收到 {w}×{h}")

    # 同目录临时文件可避免编码中断时覆盖先前已验证的成片。
    with NamedTemporaryFile(dir=target.parent, suffix=".mp4", delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        options = {"movflags": "+faststart", "movie_timescale": str(fps.numerator)}
        with av.open(str(pending), "w", options=options) as video:
            stream = video.add_stream("libx264", rate=fps)
            stream.width, stream.height, stream.pix_fmt = w, h, "yuv420p"
            stream.options = {"crf": "17"}
            codec = stream.codec_context
            codec.time_base = 1 / fps
            # 与下方 RGB 到 YUV 的 BT.709 转换对应，使用视频范围。
            codec.colorspace = codec.color_primaries = codec.color_trc = 1
            codec.color_range = 1
            for i, name in enumerate(names):
                with Image.open(source[i]) as image:
                    if image.format != "PNG" or image.size != (w, h) or image.n_frames != 1:
                        raise ValueError(f"{name} 应为 {w}×{h} 的单帧 PNG")
                    frame = av.VideoFrame.from_image(image).reformat(
                        format="yuv420p", dst_colorspace="ITU709")
                frame.pts, frame.time_base = i, 1 / fps
                video.mux(stream.encode(frame))
            video.mux(stream.encode(None))
        verify(pending, fps, count)
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)
    print(f"{target.name}  {w}×{h}  {count} 帧  {fps} fps  {float(count / fps):.6f} 秒")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fps", type=Fraction, default=24, help="帧率，默认 24")
    parser.add_argument("--count", type=int, default=720, help="连续帧总数，默认 720")
    parser.add_argument("--preview", action="store_true", help="打包 12 帧每秒的实体视图预演")
    from tour_path import ROUTES, JOIN
    parser.add_argument('--route',choices=list(ROUTES),default='west')
    parser.add_argument('--opening',action='store_true',help='从第十五秒起读取原航拍预演')
    args = parser.parse_args()
    try:
        if args.preview:
            original=ROOT / "tmp/tour/solid"
            folder=original if args.route=='west' else original.with_name('solid_'+args.route)
            encode(folder, ROOT / f"潮南漫游_{ROUTES[args.route]}.mp4", 12, 360,
                   original if args.opening else None, JOIN*12)
        else:
            encode(ROOT / "tmp/tour/frames", ROOT / "潮南漫游.mp4", args.fps, args.count)
    except (OSError, ValueError, av.FFmpegError) as error:
        parser.exit(1, f"编码失败：{error}\n")
