"""分别展示渲染、测光、编码与回读。支持在迁移期间只读查看其他批次的状态。"""
from argparse import ArgumentParser
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
from time import sleep
from urllib.parse import quote

from flight_render import ROOT, JOB, PROJECT, VIDEO, TEST, COUNT, SIZE


PAGE = ROOT.parent / 'output/4K漫游渲染进度.html'
STAGES = ('图像渲染', '亮度测量', '视频编码', '逐帧校验', '发布成片')


def encoding_stage(line, total):
    """兼容早期队列只将编码器的最后一条消息写入 detail 的格式。"""
    m = re.fullmatch(r'(亮度测量|编码|校验) (\d+)/(\d+)', line)
    if m and int(m[3]) == total:
        stage = {'亮度测量': 1, '编码': 2, '校验': 3}[m[1]]
        return stage, min(int(m[2]), total)
    if line.startswith('扩展后 MaxCLL'):
        return 1, total
    if line.startswith('正在逐帧回读'):
        return 3, None
    if line.startswith('正在发布') or line.startswith(VIDEO.name):
        return 4, None
    return None


def progress(data):
    """各阶段的每帧耗时相差很大，只报告当前阶段进度，不凭空折算总百分比。"""
    done, total = data['done'], data['total']
    phase = data['phase']
    stopped = bool(data['finished'])
    complete = stopped and phase == '已完成' and done == total == COUNT
    if complete:
        try:
            info = VIDEO.stat()
            complete = (VIDEO.is_file() and info.st_size > 0
                        and data.get('video_bytes', info.st_size) == info.st_size
                        and data.get('video_modified_ns', info.st_mtime_ns) == info.st_mtime_ns)
            if complete:
                from encode_hdr10 import inspect_release
                inspect_release(VIDEO, COUNT, SIZE)
        except (ImportError, OSError, ValueError, EOFError):
            complete = False
    if complete:
        return 4, total, '已完成', '100%', True
    if 'stage' in data:
        index, count = data['stage'], data['stage_done']
    elif phase == '已完成':
        index, count = 4, None
    elif phase == '编码并核验 HDR10':
        index, count = encoding_stage(data.get('detail', ''), total) or (1, None)
    else:
        index, count = 0, done
    if phase == '已完成':
        state = '未找到匹配的成片'
    elif stopped or phase in ('检查已保存的帧', '等待重试', '载入 4K 场景'):
        state = phase
    else:
        state = STAGES[index]
    if count is None:
        label = '等待确认' if stopped else '进行中'
    elif count == total:
        label = '等待确认' if stopped else '正在收尾'
    else:
        label = f'{min(99.99, 100*count/total):.2f}%'
    return index, count, state, label, False


def link(path):
    return quote(Path(os.path.relpath(path, PAGE.parent)).as_posix(), safe='/')


def picture(path, frame):
    # 保留相对地址。版本随文件变化，浏览器刷新后不会继续沿用旧帧。
    try:
        info = path.stat()
    except FileNotFoundError:
        return ''
    if not info.st_size:
        return ''
    url = link(path)
    return (f'<a href="{url}" target="_blank" rel="noopener">'
            f'<img alt="第 {frame} 帧 SDR 预览" src="{url}?v={info.st_mtime_ns}"></a>')


def stamp(i):
    minutes, seconds = divmod((i-1)//30, 60)
    return f'{minutes:02}:{seconds:02} · 第 {i:04} 帧'


def publish(data, job=JOB, snapshot=False):
    def label(name):
        return escape(str(data.get(name) or ''))

    done, total = data['done'], data['total']
    latest, current = data['latest'], data['frame']
    avg = data['average']
    stopped = data['finished']
    index, count, state, percent, complete = progress(data)
    refresh = '' if stopped or snapshot else '<meta http-equiv="refresh" content="15">'
    notice = '已停止自动刷新。' if stopped else (
        '离线快照，请重新运行进度命令更新。' if snapshot else '每 15 秒自动刷新，请留意最近更新时间。')
    rows = []
    for i, title in enumerate(STAGES):
        if complete or i < index:
            status = '已完成'
        elif i > index:
            status = '等待'
        elif stopped:
            status = '待确认' if data['phase'] == '已完成' else data['phase']
        else:
            status = f'{count:,} / {total:,}' if count is not None else '进行中'
        mode = 'done' if complete or i < index else ('now' if i == index else '')
        rows.append(f'<li class="{mode}"><span>{title}</span><strong>{escape(status)}</strong></li>')
    stage = '成片已通过逐帧检查' if complete else f'步骤 {index+1} / {len(STAGES)} · {STAGES[index]}'
    if stopped and not complete:
        percent = '未发布'
    if not complete and count == total:
        count = None
    bar = '' if count is None else f'<progress value="{count}" max="{total}">{percent}</progress>'
    speed = f'{avg:.1f} 秒 / 帧' if avg else '等待采样'
    eta = label('eta') or ('—' if stopped or done == total else '估算中')
    frame = f'第 {current:04} 帧' if current else '—'
    latest_image = picture(job/'latest.jpg', latest) if latest else ''
    caption = stamp(latest) if latest_image else '等待可用预览'
    gallery = []
    for i in sorted(TEST):
        image = picture(job/f'view_{i:04}.jpg', i)
        if image:
            gallery.append(f'<figure>{image}<figcaption>{stamp(i)}</figcaption></figure>')
    views = ''.join(gallery) or '<p>代表帧完成后将在这里按时间顺序显示。</p>'
    links = []
    comparison=ROOT/'山海修订对照/山脊对照.html'
    if comparison.is_file():
        links.append(f'<a href="{link(comparison)}">远山对照 ↗</a>')
    if complete:
        links.append(f'<a href="{link(VIDEO)}">HDR10 成片 ↗</a>')
    if PROJECT.is_file():
        links.append(f'<a href="{link(PROJECT)}">Blender 工程 ↗</a>')
    links.append(f'<a href="{link(job/"status.json")}">队列记录 ↗</a>')
    timing = (f'<dt>当前帧</dt><dd>{frame}</dd><dt>渲染均速</dt><dd>{speed}</dd>'
              f'<dt>预计出齐图像</dt><dd>{eta}</dd>') if index == 0 else ''
    detail = label('detail')
    if complete:
        detail = f'<a href="{link(VIDEO)}">播放 4K HDR10 成片 ↗</a>'
    elif data['phase'] == '已完成':
        detail = '未能确认成片。请检查 output/video 目录，并用 flight_encode.py --verify 查看原因。'
    elif not stopped and index > 0:
        detail = {1: '正在测量整片的峰值和帧平均亮度，用于写入 HDR10 元数据。',
                  2: '正在合成 HEVC Main 10 视频，发布前还要回读整片。',
                  3: '正在逐帧检查时码与 HDR10 静态元数据。',
                  4: '回读完成，正在将成片写入 output/video 目录。'}[index]

    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Cache-Control" content="no-store, no-cache, must-revalidate">
{refresh}<title>{escape(state)} · {percent} · 潮南漫游</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#10151b;color:#edf2f5;font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}}
main{{max-width:1300px;margin:auto;padding:30px 4vw}}header,footer,nav,.line{{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:9px 18px}}
header,footer,small,p,dt,figcaption{{color:#a2b2c1;font-size:13px}}header{{padding-bottom:17px;border-bottom:1px solid #35404b}}
strong,a{{color:#8de4c8}}a{{text-decoration:none}}a:hover{{color:white}}nav{{justify-content:start}}
h1{{font-size:clamp(24px,3.4vw,42px);letter-spacing:.04em;margin:21px 0 1px}}h2{{margin:28px 0 13px;font-size:17px}}
section{{display:grid;grid-template-columns:1.65fr 1fr;gap:26px;margin-top:23px;align-items:start}}
article{{background:#1a222c;border:1px solid #303e4b;border-radius:13px;padding:22px;min-width:0;overflow-wrap:anywhere}}
figure,dl,dd{{margin:0}}img,.empty{{width:100%;display:block;aspect-ratio:16/9;border-radius:9px;background:#202a34}}
.empty{{display:grid;place-items:center;color:#a2b2c1}}figcaption{{margin-top:7px}}
b{{font-size:clamp(30px,3.2vw,46px);font-weight:550;letter-spacing:-.03em}}
progress{{display:block;width:100%;height:7px;border:0;border-radius:6px;overflow:hidden;background:#374553;accent-color:#8de4c8;margin:5px 0 19px}}
progress::-webkit-progress-bar{{background:#374553}}progress::-webkit-progress-value{{background:#8de4c8}}
ol{{display:grid;list-style:none;margin:16px 0;padding:0;gap:6px}}li{{display:flex;justify-content:space-between;align-items:center;padding:5px 12px;border-left:3px solid #475767;color:#9cacbc}}
li.done{{border-color:#5f9889}}li.now{{border-color:#fac87a;background:#ffffff08;color:#fff}}li:not(.done) strong{{color:inherit;font-weight:500}}
dl{{display:grid;grid-template-columns:auto 1fr;gap:10px 18px}}dd{{text-align:right}}
p{{margin:15px 0 0}}aside{{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:18px}}
footer{{margin-top:25px;border-top:1px solid #35404b;padding-top:15px}}
@media(max-width:800px){{main{{padding:18px 5vw}}section{{grid-template-columns:1fr;gap:17px}}article{{grid-row:1;padding:16px}}aside{{grid-template-columns:1fr 1fr;gap:12px}}figcaption{{font-size:12px}}}}
</style></head><body><main>
<header><strong>潮南热电厂　/　制作进度</strong><nav>{''.join(links)}</nav></header>
<h1>从清晨到入夜 · 山海修订版</h1>
<small>3840 × 2160　 ·　30 fps　 ·　HDR10　 ·　1600 尼特母版　 ·　02:30</small>
<section><figure>{latest_image or '<div class="empty">等待第一张预览图</div>'}
<figcaption class="line"><span>最近完成 · {caption}</span><span>SDR 预览</span></figcaption></figure>
<article><strong>{stage}</strong>
<div class="line"><b>{percent}</b><span>{escape(state)}</span></div>
{bar}<ol>{''.join(rows)}</ol>
<dl>{timing}<dt>最近更新</dt><dd>{label('updated')}</dd></dl>
<p>{detail}</p><p>{notice}</p></article></section>
<h2>代表帧　<small>{len(gallery)} / {len(TEST)}　·　点击查看 SDR 预览</small></h2>
<aside>{views}</aside><footer>断点续作会复用已完成的有效帧。请保留队列目录与原始帧，直到成片通过校验。</footer>
</main></body></html>"""
    # 浏览器短暂占用旧文件时稍后重试，保留上次可用页面。
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    temp = PAGE.with_suffix('.html.part')
    for _ in range(5):
        try:
            temp.write_text(page, encoding='utf-8')
            temp.replace(PAGE)
            return
        except PermissionError:
            sleep(.08)
    print('进度页正被占用，保留此前版本。', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--job', type=Path, default=JOB, help='含 status.json 的任务目录')
    parser.add_argument('--watch', action='store_true', help='每 15 秒检查一次，直到队列结束')
    args = parser.parse_args()
    source = args.job.resolve()
    job = JOB if source == JOB else ROOT.parent / 'tmp/video-status'
    previous = None
    while True:
        state = source / 'status.json'
        if not state.is_file():
            parser.error('未找到队列状态，请先启动渲染队列或用 --job 选择现有任务目录。')
        raw = state.read_bytes()
        data = json.loads(raw)
        if raw != previous:
            if source != JOB:
                # 只读采集另一个批次的状态与少量预览，原批次移动后仍可查看快照。
                job.mkdir(parents=True, exist_ok=True)
                for name in ['latest.jpg', *(f'view_{i:04}.jpg' for i in TEST)]:
                    src, dst = source/name, job/name
                    if src.is_file() and (not dst.exists() or dst.stat().st_mtime_ns != src.stat().st_mtime_ns):
                        shutil.copy2(src, dst)
                (job/'status.json').write_bytes(raw)
            publish(data, job, snapshot=not args.watch and source != JOB)
            _, count, phase, text, complete = progress(data)
            frames = f'{count}/{data["total"]}' if count is not None else ''
            print(data['updated'], phase, text if not data['finished'] or complete else '未发布',
                  frames, PAGE.name, flush=True)
            previous = raw
        if data['finished'] or not args.watch:
            break
        sleep(15)


if __name__ == '__main__':
    main()
