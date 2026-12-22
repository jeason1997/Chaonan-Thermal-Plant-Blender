"""读取全部经校验的 4K 原始 PQ 帧，逐张编码并回读 HDR10 时码。"""
from argparse import ArgumentParser
from pathlib import Path
from flight_render import JOB,FRAMES,VIDEO,COUNT,TEST,SIZE,FPS
from encode_master import sequence
from encode_hdr10 import encode, verify

def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='只编码代表帧，写入独立的检查目录')
    mode.add_argument('--verify', type=Path, nargs='?', const=VIDEO, metavar='文件',
                      help='只读核验已发布的 150 秒 MP4，可指定其他位置的成片')
    args = parser.parse_args()
    if args.verify is not None:
        path = args.verify
        if not path.is_file():
            parser.error(f'尚未找到成片 {path.name}。请先查看 4K 漫游渲染进度。')
        before = path.stat()
        cll, fall = verify(path, COUNT, size=SIZE)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('核验期间成片发生变化，请重试')
        print(f'{path.name}  {after.st_size:,} 字节，{COUNT} 帧全部通过回读')
        print(f'{SIZE[0]} × {SIZE[1]}，{FPS} fps，{COUNT / FPS:g} 秒，HEVC Main 10 / hvc1')
        print(f'BT.2020 PQ，1600 尼特母版，MaxCLL {cll}，MaxFALL {fall}，无音频')
        return
    test=args.check
    paths=[FRAMES/f'{i:04}.png' for i in sorted(TEST)] if test else sequence(FRAMES,COUNT)
    target=JOB/'hdr_check.mp4' if test else VIDEO
    encode(paths,target,size=SIZE,hold=1)

if __name__=='__main__':
    main()
