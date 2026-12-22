"""兼容原命令。未指定 HTTPS 证书时与常规入口相同，不再自行创建根证书。"""
import sys
from web_serve import run

if __name__ == '__main__':
    if len(sys.argv) == 1:
        print('未指定证书，使用普通 HTTP。需要 HTTPS 时用 --help 查看参数。')
    run()
