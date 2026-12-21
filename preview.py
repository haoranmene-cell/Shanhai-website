"""Local acceptance service for the full Shanhai website."""
from contextlib import ExitStack
from ipaddress import IPv4Address, IPv4Network, ip_address
import json
import os
import re
import secrets
import sys
import subprocess
from threading import Thread
from pathlib import Path
from socketserver import ThreadingMixIn
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server, WSGIRequestHandler, WSGIServer

BASE = Path(__file__).resolve().parent
SITE = BASE / 'site'
PREVIEW = BASE / '.local-preview'
PRODUCTS = ('intro', 'ow-aow', 'ocean', 'land', 'private', 'island-stay')
TYPES = {'.html':'text/html; charset=utf-8', '.css':'text/css; charset=utf-8',
         '.js':'text/javascript; charset=utf-8', '.jpg':'image/jpeg', '.png':'image/png', '.webp':'image/webp', '.woff2':'font/woff2'}
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
       "img-src 'self' blob: data:; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'")
class Threaded(ThreadingMixIn, WSGIServer):
    daemon_threads = True

class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass

def static_files():
    files = {path:SITE/'index.html' for path in ('/', '/trips', '/gallery', '/about', '/book')}
    files.update({f'/trips/{product}':SITE/'index.html' for product in PRODUCTS})
    files['/phone'] = SITE/'phone.html'
    for name in ('base.css', 'style.css', 'copy.js', 'shared.js', 'website.js', 'products.js', 'phone.css'):
        files['/'+name] = SITE/name
    for item in (SITE/'media').rglob('*'):
        if item.suffix in {'.jpg','.png','.webp','.woff2'}:
            files['/' + item.relative_to(SITE).as_posix()] = item
    for page in ("home", "details", "gallery", "booking"):
        for size in ("desktop", "tablet", "mobile"):
            name = f"{page}-{size}.jpg"
            files[f"/screenshots/{name}"] = BASE / "screenshots" / name
    return files

def wifi_network():
    """Select the Mac's active Wi-Fi IPv4 address without binding other interfaces."""
    try:
        hardware = subprocess.check_output(
            ["/usr/sbin/networksetup", "-listallhardwareports"], text=True)
        match = re.search(r"Hardware Port: (?:Wi-Fi|AirPort)\s+Device: (en[0-9]+)", hardware)
        if not match:
            raise ValueError("找不到 Wi-Fi 网络接口")
        config = subprocess.check_output(["/sbin/ifconfig", match[1]], text=True)
        match = re.search(r"\binet ([0-9.]+) netmask (0x[0-9a-fA-F]+)", config)
        if not match or "status: active" not in config:
            raise ValueError("Wi-Fi 没有活动的 IPv4 地址")
        address = IPv4Address(match[1])
        mask = IPv4Address(int(match[2], 16))
        lan = IPv4Network((str(address), str(mask)), strict=False)
        private = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        if not any(lan.subnet_of(IPv4Network(block)) for block in private):
            raise ValueError("Wi-Fi 子网不属于本机预览支持的私有 IPv4 范围")
        return address, lan
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        raise SystemExit(f"无法开启局域网预览。{error}") from error


def run(testing=False, lan=False):
    os.umask(0o077)
    port = 4214 if testing else 4213
    host = f'127.0.0.1:{port}'
    origin = 'http://'+host
    wifi, subnet = wifi_network() if lan else (None, None)
    lan_host = f"{wifi}:{port}" if wifi else None
    lan_origin = "http://" + lan_host if lan_host else None
    tmp = TemporaryDirectory(prefix='sh-qa-') if testing else None
    folder = Path(tmp.name) if tmp else PREVIEW
    database, login = folder/'preview.sqlite3', folder/'local-login.json'
    if any(f.is_symlink() for f in (folder,database,login)) or database.exists()!=login.exists():
        raise SystemExit('验收库和验收账号文件必须成对保存，请检查独立目录。')
    os.environ.update(SHANHAI_DB=str(database),SHANHAI_FRONTEND=str(SITE/'index.html'),
                      SHANHAI_ORIGIN=origin,SHANHAI_ADMIN_ORIGIN=origin,SHANHAI_PRODUCTION='0')
    from app import server
    if server.DB != database.resolve() or server.ORIGIN != origin or server.PRODUCTION:
        raise SystemExit('验收环境未隔离，请检查启动方式。')
    server.PREVIEW_MODE = True
    server.COOKIE_PREFIX = f'sh_v3_{port}_'
    # Optional local media. Never included in a static route or source archive.
    qr = BASE.parent / '02-Codex候选版V2.1/SHANHAI-business/private/25450.png'
    server.PREVIEW_QR = qr if qr.is_file() and not qr.is_symlink() else None
    routes = static_files()
    def app(env,start):
        path=env.get('PATH_INFO','')
        def missing():
            start('404 Not Found',[('Content-Length','0')])
            return [b'']
        external = env.get('HTTP_HOST')
        remote = env.get('REMOTE_ADDR')
        on_lan = external == lan_host and subnet is not None
        if on_lan:
            try:
                if ip_address(remote) not in subnet:
                    return missing()
            except ValueError:
                return missing()
            if env['REQUEST_METHOD'] == 'POST':
                # Check the browser's actual origin before normalizing for the shared app.
                if env.get('HTTP_ORIGIN') != lan_origin:
                    start('403 Forbidden', [('Content-Type', 'application/json'),
                          ('Cache-Control', 'no-store')])
                    return [b'{"error":"Origin refused"}']
                env = dict(env, HTTP_ORIGIN=origin)
            if path == '/api/inquiry-settings' and env['REQUEST_METHOD'] == 'GET':
                low, high = server.date_range()
                data = json.dumps({'min': low, 'max': high, 'wechat': False}).encode()
                start('200 OK', [('Content-Type', 'application/json'),
                      ('Cache-Control', 'no-store'), ('Content-Length', str(len(data)))])
                return [data]
            if path == '/api/private/wechat':
                return missing()
        elif external != host or remote != '127.0.0.1':
            return missing()
        if path == "/api/contact-options" and env["REQUEST_METHOD"] == "GET":
            raw = os.environ.get("SHANHAI_WHATSAPP", "").strip()
            number = raw.removeprefix("+")
            data = json.dumps({"whatsapp": f"https://wa.me/{number}" if re.fullmatch(r"[1-9][0-9]{7,14}", number) else None}).encode()
            start("200 OK", [("Content-Type", "application/json"), ("Cache-Control", "no-store"),
                             ("X-Content-Type-Options", "nosniff")])
            return [data]
        if path in routes:
            f=routes[path]
            if env['REQUEST_METHOD'] not in ('GET','HEAD') or not f.is_file() or f.is_symlink():
                return missing()
            data=f.read_bytes()
            start('200 OK',[('Content-Type',TYPES[f.suffix]),('Content-Length',str(len(data))),
                ('Cache-Control','private, max-age=3600' if f.suffix in ('.jpg','.png','.webp','.woff2') else 'no-store'),
                ('Content-Security-Policy',CSP),('X-Content-Type-Options','nosniff'),
                ('Referrer-Policy','no-referrer'),('X-Robots-Tag','noindex, nofollow')])
            return [data if env['REQUEST_METHOD']=='GET' else b'']
        return server.app(env,start)
    def loopback_app(env, start):
        # Treat listener and Host as separate checks.
        if env.get("HTTP_HOST") != host:
            start("404 Not Found", [("Content-Length", "0")])
            return [b""]
        return app(env, start)

    def wifi_app(env, start):
        if env.get("HTTP_HOST") != lan_host:
            start("404 Not Found", [("Content-Length", "0")])
            return [b""]
        return app(env, start)

    with ExitStack() as stack:
        http = stack.enter_context(make_server("127.0.0.1", port, loopback_app,
                                               server_class=Threaded, handler_class=Quiet))
        wifi_http = stack.enter_context(make_server(str(wifi), port, wifi_app,
                                                    server_class=Threaded, handler_class=Quiet)) if wifi else None
        folder.mkdir(mode=0o700,exist_ok=True)
        accounts = {"v3-" + role: role for role in sorted(server.ROLES)}
        if not database.exists():
            creds = {name: secrets.token_urlsafe(24) for name in accounts}
            with server.db() as conn:
                for name, role in accounts.items():
                    conn.execute("INSERT INTO users VALUES(?,?,?)",
                                 (name, role, server.password(creds[name])))
            with login.open("x") as stream:
                json.dump(creds, stream)
        else:
            # Repair only V3 fixture roles created by the original preview launcher.
            with server.db() as conn:
                for name, role in accounts.items():
                    change = conn.execute("UPDATE users SET role=? WHERE username=? AND role=?",
                                          (role, name, name[7:]))
                    if change.rowcount:
                        conn.execute("DELETE FROM sessions WHERE user=?", (name,))
        if testing:
            print(folder,flush=True)
        else:
            print(f'山海之极 · 仅限本机验收 {origin}/  使用虚构资料，Ctrl+C 停止。',flush=True)
        if wifi_http:
            worker = Thread(target=wifi_http.serve_forever, name="shanhai-wifi", daemon=True)
            worker.start()
            print(f"Wi-Fi {subnet} · 官网 {lan_origin}/ · CRM {lan_origin}/admin", flush=True)
        try: http.serve_forever()
        except KeyboardInterrupt: pass
        finally:
            if wifi_http:
                wifi_http.shutdown()
                worker.join()
            if tmp: tmp.cleanup()

if __name__=='__main__':
    if sys.argv[1:] not in ([], ['--qa'], ['--lan']):
        raise SystemExit('python3 -B preview.py [--qa | --lan]')
    run(testing='--qa' in sys.argv, lan='--lan' in sys.argv)

