"""在待发布的站点上验证首屏、分区和输入模式，生成 README 使用的网页截图。"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'output/site'


class Site(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        if str(args[1]) != '200':
            print(fmt % args)


def preview():
    if not (SITE / 'assets/version.js').is_file():
        raise RuntimeError('请先生成 output/site')
    work = ROOT / 'tmp/pages-preview'
    work.mkdir(parents=True, exist_ok=True)
    images = ROOT / 'output/previews'
    images.mkdir(parents=True, exist_ok=True)
    for key in ('TMP', 'TEMP', 'TMPDIR', 'XDG_CACHE_HOME'):
        os.environ[key] = str(work)
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Site, directory=SITE)) as server, sync_playwright() as p:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = p.chromium.launch(channel='chrome', headless=True, args=[
                '--disable-background-networking', '--disable-default-apps', '--disable-sync',
                '--disable-gpu-shader-disk-cache', '--no-first-run', '--disable-breakpad',
                '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
            # 持续集成机没有独立显卡，测试手机触控与兼容渲染。在线默认使用自动检测。
            page = browser.new_page(**{**p.devices['iPhone 13 Pro landscape'],
                                       'viewport': {'width': 960, 'height': 520}, 'device_scale_factor': 1})
            page.set_default_timeout(160000)
            page.on('pageerror', lambda err: print('网页异常', err))
            page.goto(f'http://127.0.0.1:{server.server_port}/?compat=1')
            page.wait_for_function('window.webError || (window.viewer?.ready && viewer.stream.stat.finished)')
            error = page.evaluate('window.webError')
            if error:
                raise RuntimeError(error)
            state = page.evaluate('viewer.stream.stat')
            if state['errors'] or state['loaded'] < state['base'] or state['peak'] > state['limit']:
                raise RuntimeError(f'分区检查失败 {state}')
            if not page.is_visible('#touchStick') or page.is_visible('#streaming'):
                raise RuntimeError('触摸界面或静默加载检查失败')
            print('浏览器自检通过', state)
            # 隐藏界面只影响截图。正式页面不会执行这些操作。
            page.evaluate("document.querySelector('#hide').click()")
            page.add_style_tag(content='#reveal{display:none!important}')
            for hour, name in [(7.1, 'morning'), (18.8, 'blue')]:
                page.evaluate('h=>viewer.setTime(h)', hour)
                page.wait_for_function('viewer.count>0')
                page.wait_for_timeout(400)
                page.screenshot(path=str(images / (name + '.jpg')), quality=89)
            browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    preview()
