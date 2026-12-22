"""单幅 Blender PQ RGB16 静帧导出。用法见 python -B src/save_proof_hdr.py -h。"""
import argparse
import hashlib
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile
import zlib

import av
import numpy as np

from encode_hdr10 import LIGHT, extend
from export_hdr_png import chunk


SIGNATURE = b"\x89PNG\r\n\x1a\n"
CICP = bytes([9, 16, 0, 1])  # BT.2020、ST 2084、RGB、全范围
MDCV = struct.pack(">8H2I", 34000, 16000, 13250, 34500, 7500, 3000,
                   15635, 16450, 16000000, 50)  # P3 D65，1600 至 0.005 尼特


def read_rgb(path):
    # 不沿用视频序列的尺寸限制。直接引用解码平面，保留原始字节序和行距。
    with path.open("rb") as fp:
        header = fp.read(33)
        fp.seek(-12, 2)
        if (len(header) != 33 or header[:16] != SIGNATURE + b"\0\0\0\rIHDR"
                or header[24:26] != bytes([16, 2]) or fp.read() != chunk(b"IEND", b"")):
            raise ValueError(f"{path.name} 不是完整的 RGB16 PNG")
        width, height = struct.unpack_from(">II", header, 16)
        fp.seek(0)
        with av.open(fp, format="png_pipe", options={"err_detect": "crccheck+explode"}) as png:
            frames = png.decode(video=0)
            frame = next(frames, None)
            if (frame is None or frame.is_corrupt or next(frames, None) is not None
                    or (frame.width, frame.height) != (width, height)
                    or frame.format.name not in ("rgb48be", "rgb48le")
                    or (frame.color_primaries, frame.color_trc, frame.colorspace,
                        frame.color_range) != (9, 16, 0, 2)):
                raise ValueError(f"{path.name} 必须为单幅 Rec.2100 PQ 全范围 RGB16 PNG")
            plane = frame.planes[0]
            dtype = ">u2" if frame.format.name == "rgb48be" else "<u2"
            return np.ndarray((height, width, 3), dtype, buffer=plane,
                              strides=(plane.line_size, 6, 2))


def write_png(rgb, fp):
    h, w = rgb.shape[:2]
    prefix = (SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0))
              + chunk(b"cICP", CICP) + chunk(b"mDCV", MDCV))
    fp.write(prefix)
    fp.write(chunk(b"cLLI", bytes(8)))
    digest = hashlib.sha256()
    encoder = zlib.compressobj(level=4)
    highest = total = 0.
    # 分带处理，避免同时创建多张 4K 浮点图。亮度按最终 16 位码值统计。
    rows = np.zeros((64, 1 + 6*w), np.uint8)
    for y in range(0, h, len(rows)):
        block = rgb[y:y+len(rows)].astype(np.uint16, copy=False)
        out = np.rint(extend(block, block.max(axis=2))).astype(">u2")
        digest.update(out)
        nits = LIGHT[out.max(axis=2)]
        highest = max(highest, nits.max())
        total += nits.sum()
        # 每行首字节为 0，即 PNG 无滤波。所有 IDAT 共用同一无损压缩流。
        part = rows[:len(out)]
        part[:, 1:] = out.view(np.uint8).reshape(len(out), -1)
        data = encoder.compress(part)
        if data:
            fp.write(chunk(b"IDAT", data))
    fp.write(chunk(b"IDAT", encoder.flush()))
    fp.write(chunk(b"IEND", b""))
    levels = round(highest * 10000), round(total * 10000 / (w*h))
    light = chunk(b"cLLI", struct.pack(">2I", *levels))
    fp.seek(len(prefix))
    fp.write(light)
    return prefix + light, digest.digest(), levels


def save(source, target):
    if source.resolve() == target.resolve() or target.suffix.lower() != ".png":
        raise ValueError("目标必须是与源文件不同的 PNG 路径")
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, suffix=".png", delete=False) as fp:
        temp = Path(fp.name)
    try:
        with temp.open("wb") as fp:
            header, expected, levels = write_png(read_rgb(source), fp)
        # 独立回读头部和所有无填充 RGB16 行，核验完成后才替换目标。
        with temp.open("rb") as fp:
            if fp.read(len(header)) != header:
                raise ValueError("HDR 元数据回读不符")
        back = read_rgb(temp)
        digest = hashlib.sha256()
        for row in back:
            digest.update(row.astype(">u2", copy=False))
        if digest.digest() != expected:
            raise ValueError("RGB16 像素回读不符")
        temp.replace(target)
        print(f"{target}  {back.shape[1]}×{back.shape[0]} RGB16 PQ，"
              f"MaxCLL {levels[0]/10000:.4f}，MaxFALL {levels[1]/10000:.4f} 尼特，回读通过")
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="将 PQ 静帧高光延展至 1600 尼特并无损封装")
    parser.add_argument("source", type=Path, metavar="源.png")
    parser.add_argument("target", type=Path, metavar="目标.png")
    args = parser.parse_args()
    save(args.source, args.target)
