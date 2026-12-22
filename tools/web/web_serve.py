"""漫游静态服务。默认提供本机和局域网 HTTP，显式指定证书时才使用 HTTPS。"""
import argparse
from contextlib import ExitStack
import ctypes
from datetime import datetime, timedelta, timezone
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import ssl
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'web'
CACHE = ROOT / 'tmp' / 'web'
SAVED_IP = CACHE / 'lan-ip.txt'
PRIVATE = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))
PAGES = frozenset(('index.html', 'safe.html', 'style.css', 'touch.css', 'app.js', 'compat.js',
                   'display.js', 'scene.webmanifest', 'icon.png',
                   'decoder.js', 'gpu.js', 'optics.js', 'shaders.js', 'stream.js', 'touch.js', 'world.js'))
ASSET = re.compile(r'assets/(?:catalog|environment|forest|mobile|surfaces|tower|version|sector-[0-9]+)\.js')
TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.js': 'text/javascript; charset=utf-8', '.webmanifest': 'application/manifest+json',
         '.png': 'image/png'}


def private(ip):
    return any(ip in network for network in PRIVATE)


def choose_ip(value):
    if value is not None:
        ip = ipaddress.IPv4Address(value)
        if private(ip) or ip.is_loopback:
            return ip
        raise ValueError('--bind 仅允许本机私网或回环 IPv4，不能绑定所有网卡')
    # Windows 直接读取系统 IPv4 地址表，不查询 DNS，也不连接外部地址。
    if os.name != 'nt':
        raise ValueError('请用 --bind 明确指定本机私网 IPv4 或 127.0.0.1')
    table = ctypes.windll.iphlpapi.GetIpAddrTable
    length = ctypes.c_ulong()
    if table(None, ctypes.byref(length), False) != 122:
        raise ValueError('无法读取网卡地址，请使用 --bind 指定本机私网 IPv4')
    data = ctypes.create_string_buffer(length.value)
    error = table(data, ctypes.byref(length), False)
    if error:
        raise ctypes.WinError(error)
    # MIB_IPADDRTABLE 首项为记录数，随后每个 MIB_IPADDRROW 占 24 字节。
    count = int.from_bytes(data[:4], 'little')
    ips = set()
    for i in range(4, 4 + 24*count, 24):
        ip = ipaddress.IPv4Address(data[i:i+4])
        flags = int.from_bytes(data[i+22:i+24], 'little')
        if private(ip) and not flags & 0x48:  # 跳过已断开和正在删除的地址
            ips.add(ip)
    local = ipaddress.IPv4Address('127.0.0.1')
    if not ips:
        return local
    if SAVED_IP.is_file() and SAVED_IP.resolve() == SAVED_IP:
        try:
            recent = ipaddress.IPv4Address(SAVED_IP.read_text('ascii').strip())
            if recent in ips:
                return recent
        except (OSError, ValueError):
            pass
    if not sys.stdin.isatty():
        raise ValueError('请用 --bind 选择本机地址：' + '、'.join(map(str, sorted(ips | {local}))))
    options = [local, *sorted(ips)]
    print('0  仅这台电脑。要分享给同一局域网的设备，请选择电脑的 IP。')
    for i, addr in enumerate(options[1:], 1):
        print(i, addr)
    choice = input('输入序号，回车仅在本机浏览  ').strip() or '0'
    if not choice.isdecimal() or not 0 <= int(choice) < len(options):
        raise ValueError('无效序号，服务未启动。')
    return options[int(choice)]


def domain(value):
    # 域名只用于 Host 校验和显示。服务始终只绑定显式选择的本机地址。
    host = value.lower().rstrip('.')
    labels = host.split('.')
    if (len(host) > 253 or len(labels) < 2 or labels[-1].isdecimal()
            or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', s) for s in labels)):
        raise argparse.ArgumentTypeError('请填写证书对应的完整域名，不含协议、端口和路径')
    return host


def user_file(value):
    rel = Path(value)
    if rel.anchor or '..' in rel.parts:
        raise ValueError('证书和密钥须使用项目内的相对路径')
    path = (ROOT / rel).resolve(strict=True)
    if not path.is_relative_to(ROOT) or path.is_relative_to(WEB) or not path.is_file():
        raise ValueError('证书和密钥须用项目内、web 目录外的相对文件路径')
    return path


def prepare(path):
    if path.resolve() != path or not path.is_relative_to(CACHE):
        raise ValueError('证书缓存位置不能使用链接或目录联接')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def make_pair(folder, ip, now):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

    def name(label):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, label)])

    def template(subject, issuer, key, ca):
        return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
                .serial_number(x509.random_serial_number()).public_key(key.public_key())
                .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=7))
                .add_extension(x509.BasicConstraints(ca, 0 if ca else None), critical=True)
                .add_extension(x509.KeyUsage(digital_signature=not ca, content_commitment=False,
                                            key_encipherment=False, data_encipherment=False,
                                            key_agreement=False, key_cert_sign=ca, crl_sign=ca,
                                            encipher_only=False, decipher_only=False), critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(
                    signer.public_key()), critical=False))

    # 一次性签名密钥只在此函数存活，不导出、不持久化。每个地址仅签发一张站点证书。
    signer = ec.generate_private_key(ec.SECP256R1())
    key = ec.generate_private_key(ec.SECP256R1())
    issuer = name(f'CN Walk Local {ip} {now:%Y%m%d-%H%M%S}')
    root = (template(issuer, issuer, signer, True)
            .add_extension(x509.NameConstraints([x509.IPAddress(ipaddress.ip_network(f'{ip}/32'))],
                                                None), critical=True)
            .sign(signer, hashes.SHA256()))
    leaf = (template(name(str(ip)), issuer, key, False)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip)]), critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(signer, hashes.SHA256()))
    del signer
    # 仅在新建的私有目录内独占创建文件。Windows 使用 Python 3.13 的 0700 目录权限。
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(folder / 'server.key', flags, 0o600), 'wb') as fp:
        fp.write(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    (folder / 'server.pem').write_bytes(leaf.public_bytes(ser.Encoding.PEM))
    (folder / 'root.cer').write_bytes(root.public_bytes(ser.Encoding.DER))
    return root


def local_pair(base, ip):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.x509.oid import ExtendedKeyUsageOID

    now = datetime.now(timezone.utc)
    prefix = f'ip-{ip}-'
    # 不更换仍有效的本地根。过期时另建一组，便于按指纹移除旧的手机描述文件。
    for folder in sorted(base.glob(prefix + '*'), reverse=True):
        paths = [folder / n for n in ('root.cer', 'server.pem', 'server.key')]
        if not all(p.is_file() and p.resolve() == p for p in paths):
            continue
        root = x509.load_der_x509_certificate(paths[0].read_bytes())
        leaf = x509.load_pem_x509_certificate(paths[1].read_bytes())
        if not all(c.not_valid_before_utc <= now < c.not_valid_after_utc for c in (root, leaf)):
            continue
        root.verify_directly_issued_by(root)
        leaf.verify_directly_issued_by(root)
        if (leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
                != x509.SubjectAlternativeName([x509.IPAddress(ip)])
                or list(leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value)
                != [ExtendedKeyUsageOID.SERVER_AUTH]):
            raise ValueError('保存的站点证书与本机地址或用途不匹配')
        break
    else:
        folder = Path(tempfile.mkdtemp(dir=base, prefix=prefix))
        root = make_pair(folder, ip, now)
    fp = root.fingerprint(hashes.SHA256()).hex(':').upper()
    return folder / 'server.pem', folder / 'server.key', folder / 'root.cer', fp, root.not_valid_after_utc


def tls(cert, key):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(cert), str(key))
    return context


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def send_error(self, code, *args, **kwargs):
        self.close_connection = True
        self.send_response_only(code)
        self.send_header('Content-Length', '0')
        self.send_header('Connection', 'close')
        self.end_headers()

    def do_GET(self):
        self.serve(True)

    def do_HEAD(self):
        self.serve(False)

    def serve(self, body):
        hosts = self.headers.get_all('Host', [])
        if len(hosts) != 1 or hosts[0].lower() not in self.server.hosts:
            return self.send_error(400)
        # 只接受固定的 ASCII 路径。查询参数用于版本号，不参与文件解析。
        url = self.path.partition('?')[0]
        file = 'index.html' if url == '/' else url[1:]
        if not url.startswith('/') or (file not in PAGES and not ASSET.fullmatch(file)):
            return self.send_error(404)
        path = WEB / file
        try:
            if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_nlink != 1:
                return self.send_error(404)
            fp = path.open('rb')
        except OSError:
            return self.send_error(404)
        with fp:
            stat = os.fstat(fp.fileno())
            tag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
            cached = self.headers.get('If-None-Match') == tag
            self.send_response_only(304 if cached else 200)
            self.send_header('ETag', tag)
            self.send_header('Cache-Control', 'private, no-cache')
            if not cached:
                self.send_header('Content-Type', TYPES[path.suffix])
                self.send_header('Content-Length', str(stat.st_size))
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('X-Frame-Options', 'DENY')
                self.send_header('Referrer-Policy', 'no-referrer')
            self.end_headers()
            if body and not cached:
                shutil.copyfileobj(fp, self.wfile, 128 * 1024)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self, addr, context=None, host=None):
        self.context = context
        super().__init__(addr, Handler)
        ip, port = self.server_address
        names = {host or ip}
        if not context and ip == '127.0.0.1':
            names.add('localhost')
        self.hosts = {f'{name}:{port}' for name in names}

    def process_request_thread(self, request, client_address):
        # 在线程里握手，避免单个未完成握手的连接阻塞页面其余分块。
        try:
            peer = ipaddress.IPv4Address(client_address[0])
            if not (private(peer) or peer.is_loopback):
                return
            request.settimeout(20)
            if self.context is None:
                self.finish_request(request, client_address)
                return
            with self.context.wrap_socket(request, server_side=True) as conn:
                self.finish_request(conn, client_address)
        except OSError:
            pass
        finally:
            request.close()


def check():
    # 不使用真实证书，临时根仅装入这个客户端的内存上下文。
    ip = ipaddress.IPv4Address('127.0.0.1')
    with tempfile.TemporaryDirectory(dir=prepare(CACHE), prefix='https-check-') as temp:
        folder = Path(temp)
        cert, key, ca, fingerprint, _ = local_pair(folder, ip)
        if local_pair(folder, ip)[3] != fingerprint:
            raise RuntimeError('证书复用自检失败')
        client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        client.load_verify_locations(cadata=ca.read_bytes())
        with Server((str(ip), 0), tls(cert, key)) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            conn = http.client.HTTPSConnection(*server.server_address, context=client, timeout=5)
            try:
                for verb, url, code in [('GET', '/', 200), ('HEAD', '/safe.html', 200),
                                        ('HEAD', '/display.js?v=4', 200), ('GET', '/scene.webmanifest', 200),
                                        ('HEAD', '/icon.png', 200),
                                        ('GET', '/assets/version.js?v=1', 200), ('HEAD', '/assets/mobile.js', 200),
                                        ('GET', '/assets/', 404), ('GET', '/../tools/web/web_https.py', 404),
                                        ('GET', '/%2e%2e/tmp/web/https/server.key', 404),
                                        ('GET', '/' + key.relative_to(ROOT).as_posix(), 404),
                                        ('GET', '/' + ca.relative_to(ROOT).as_posix(), 404),
                                        ('GET', '/assets/read.log', 404), ('GET', '/index.html:other', 404)]:
                    conn.request(verb, url)
                    response = conn.getresponse()
                    content = response.read()
                    if response.status != code or bool(content) != (code == 200 and verb == 'GET'):
                        raise RuntimeError(f'{verb} {url} 返回异常 {response.status}')
                    if code == 200:
                        ext = Path(url.partition('?')[0]).suffix or '.html'
                        if response.getheader('Content-Type') != TYPES[ext]:
                            raise RuntimeError(f'{url} 的文件类型与页面不匹配')
            finally:
                conn.close()
                server.shutdown()
                thread.join()
    print('回环 TLS、证书复用、静态页面及拒绝访问检查通过。临时证书已移除。')


def start_auxiliary(server, stack):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    stack.callback(thread.join)
    stack.callback(server.shutdown)


def remember(ip):
    try:
        prepare(CACHE)
        if SAVED_IP.resolve() != SAVED_IP:
            return
        if SAVED_IP.exists() and SAVED_IP.read_text('ascii').strip() == str(ip):
            return
        with tempfile.NamedTemporaryFile(dir=CACHE, delete=False, mode='w', encoding='ascii') as f:
            f.write(str(ip))
        Path(f.name).replace(SAVED_IP)
    except (ValueError, OSError):
        print('本次地址未保存，不影响浏览。')


def check_http():
    with ExitStack() as stack:
        server = stack.enter_context(Server(('127.0.0.1', 0)))
        start_auxiliary(server, stack)
        ip, port = server.server_address
        for host, path, expected in [('localhost', '/', 200), (ip, '/display.js', 200),
                                     (ip, '/assets/catalog.js', 200), (ip, '/assets/mobile.js', 200),
                                     (ip, '/tmp/web/lan-ip.txt', 404), (ip, '/server.key', 404),
                                     ('other.example', '/', 400)]:
            conn = http.client.HTTPConnection(ip, port, timeout=5)
            try:
                conn.request('HEAD', path, headers={'Host': f'{host}:{port}'})
                response = conn.getresponse()
                response.read()
                if response.status != expected:
                    raise RuntimeError(f'{host} {path} 状态码错误 {response.status}')
            finally:
                conn.close()
    print('本机 HTTP、localhost、手机资源、访问范围检查通过。')


def main():
    cli = argparse.ArgumentParser(description='网页漫游，默认 HTTP，不安装证书或更改系统设置')
    cli.add_argument('--bind', help='本机私网 IPv4，或 127.0.0.1')
    cli.add_argument('--port', type=int, help='默认 HTTP 8080，HTTPS 8443')
    cli.add_argument('--host', type=domain, help='现有证书对应的局域网访问域名')
    cli.add_argument('--cert', help='现有 PEM 证书链的项目相对路径，需同时指定 --key')
    cli.add_argument('--key', help='现有 PEM 私钥的项目相对路径')
    cli.add_argument('--local-ca', action='store_true', help='显式使用本地测试证书，需要客户端单独信任')
    cli.add_argument('--check', action='store_true', help='只在回环地址执行 HTTP 和临时 HTTPS 自检')
    args = cli.parse_args()
    if args.check:
        if len(sys.argv) != 2:
            cli.error('--check 须单独使用')
        check_http()
        return check()
    if bool(args.cert) != bool(args.key):
        cli.error('--cert 和 --key 须成对提供')
    if args.host and not args.cert:
        cli.error('--host 需与现有 --cert 和 --key 一起使用')
    if args.local_ca and args.cert:
        cli.error('不能同时指定 --local-ca 和现有证书')
    secure = bool(args.cert or args.local_ca)
    if not secure and args.port == 8443:
        cli.error('8443 留给 HTTPS。普通浏览请省略 --port，使用默认的 8080。')
    if args.port is None:
        args.port = 8443 if secure else 8080
    if not 1024 <= args.port <= 65535:
        cli.error('请选择 1024 至 65535 的端口')
    ip = choose_ip(args.bind)
    context = None
    if args.cert:
        cert, key = user_file(args.cert), user_file(args.key)
        context = tls(cert, key)
    elif args.local_ca:
        cert, key, ca, fingerprint, expiry = local_pair(prepare(CACHE / 'https'), ip)
        context = tls(cert, key)
    with ExitStack() as stack:
        server = stack.enter_context(Server((str(ip), args.port), context, args.host))
        if not secure and not ip.is_loopback:
            desktop = stack.enter_context(Server(('127.0.0.1', args.port)))
            start_auxiliary(desktop, stack)
        if not secure:
            print(f'本机浏览  http://{ip if ip.is_loopback else "127.0.0.1"}:{args.port}/  自动检测 WebGPU 和 HDR')
            if not ip.is_loopback:
                print(f'手机浏览  http://{ip}:{args.port}/  直接打开，WebGL 2 · SDR')
        else:
            print(f'网页漫游  https://{args.host or ip}:{args.port}/')
        if not ip.is_loopback:
            print('同一局域网内能连接此端口的设备可查看场景。')
            if not secure:
                remember(ip)
        if args.local_ca:
            print('根证书公钥文件', ca.relative_to(ROOT))
            print('SHA-256 指纹', fingerprint)
            print('本地证书到期时间', expiry.astimezone().isoformat(timespec='seconds'))
            print('只通过可信途径将 root.cer 传给自己的 iPhone。绝不传输 server.key 或整个文件夹。')
            print('安装前在描述文件详情中逐字核对 SHA-256 指纹，无法核对或不一致请停止。')
            print('确认后可在“设置 → 通用 → VPN 与设备管理”安装，在“通用 → 关于本机 → 证书信任设置”中')
            print('仅对刚核实的根开启完全信任。结束使用后关闭信任并在“VPN 与设备管理”移除该描述文件。')
            print('更换 IP 或证书过期后需重新核对，不要保留旧的信任。', flush=True)
        print('按 Ctrl+C 停止。', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('漫游服务已停止。')


def run():
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        raise SystemExit(str(error)) from None


if __name__ == '__main__':
    run()
