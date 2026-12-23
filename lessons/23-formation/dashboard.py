"""읽기 전용 상태판. 주행 요청은 터미널 C에서만 실행합니다."""
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image

from arena_map import MAP
import formation as lab


def serve(folder):
    png = io.BytesIO()
    Image.open(MAP.with_suffix(".pgm")).save(png, "PNG")
    page = Path(__file__).with_name("index.html").read_bytes()

    class Dashboard(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get("Host") not in ("localhost:3023", "127.0.0.1:3023"):
                return self.send_error(403)
            if self.path == "/":
                return self.output(page, "text/html; charset=utf-8")
            if self.path == "/map.png":
                return self.output(png.getvalue(), "image/png")
            if self.path != "/state":
                return self.send_error(404)
            try:
                view = lab.snapshot(folder)
                self.output(json.dumps(view, allow_nan=False).encode(), "application/json")
            except (ValueError, OSError, KeyError):
                self.send_error(503)

        def output(self, data, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    with ThreadingHTTPServer(("127.0.0.1", 3023), Dashboard) as http:
        print("READY FORMATION   http://localhost:3023/   LOG", folder, flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            print("상태판 종료")
