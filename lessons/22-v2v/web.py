"""노트북 내부에서 상태를 조회하고 실습용 송신 조건만 조절합니다."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from queue import Full
from threading import Thread
import time

from protocol import MODES
from session import ROBOTS

HOSTS = ('localhost:3022', '127.0.0.1:3022')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, status, data):
        page = isinstance(data, bytes)
        body = data if page else json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', ('text/html' if page else 'application/json') + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') not in HOSTS:
            return self.send_data(403, {})
        if self.path == '/':
            return self.send_data(200, Path(__file__).with_name('index.html').read_bytes())
        if self.path == '/state':
            fresh = time.monotonic() - self.server.updated < 2
            return self.send_data(200 if fresh else 503, self.server.snapshot if fresh else {})
        return self.send_data(404, {})

    def do_POST(self):
        host = self.headers.get('Host')
        if (host not in HOSTS or self.headers.get('Origin') != 'http://' + host
                or self.headers.get('X-Lesson') != '22'):
            return self.send_data(403, {})
        if self.path != '/mode':
            return self.send_data(404, {})
        try:
            n = int(self.headers.get('Content-Length', '-1'))
            if not 0 < n <= 512:
                raise ValueError()
            data = json.loads(self.rfile.read(n))
            robot, mode = data['robot'], data['mode']
            delay, duration = data.get('delay', 800), data.get('duration', 4000)
            if (robot not in ROBOTS or mode not in MODES or type(delay) is not int
                    or not 0 <= delay <= 2000 or type(duration) is not int or not 1000 <= duration <= 15000):
                raise ValueError()
            self.server.controls.put_nowait((robot, mode, delay, duration))
        except (ValueError, TypeError, KeyError):
            return self.send_data(400, {})
        except Full:
            return self.send_data(429, {})
        self.send_data(202, {'robot': robot, 'mode': mode})


def dashboard(files, controls):
    http = ThreadingHTTPServer(('127.0.0.1', 3022), Handler)
    http.controls, http.updated, http.snapshot = controls, 0, {}
    files.callback(http.server_close)
    Thread(target=http.serve_forever, daemon=True).start()
    files.callback(http.shutdown)
    return http
