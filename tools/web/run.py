"""用同一个项目解释器启动网页任务，保留拖放文件与带空格的参数。"""
from pathlib import Path
import runpy
import sys

if __name__ == '__main__':
    folder = Path(__file__).resolve().parent
    command = sys.argv.pop(1)
    if command not in ('web_sync', 'web_serve'):
        raise SystemExit('未知网页任务')
    sys.path.insert(0, str(folder))
    if command == 'web_serve' and not (folder.parents[1] / 'web/assets/version.js').is_file():
        raise SystemExit('尚未生成网页资源。请先运行项目根目录下的一键生成.cmd。')
    runpy.run_path(str(folder / (command + '.py')), run_name='__main__')
