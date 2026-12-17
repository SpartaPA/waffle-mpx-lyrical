"""Loopback-only Korean controls for the two simulation modes."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import subprocess
import sys
from threading import Lock, Thread
import time

from rclpy.qos import DurabilityPolicy, QoSProfile
from rmf_traffic_msgs.msg import Participants
import yaml

from arena_map import is_arena, wall_boxes

ROOT = Path(__file__).resolve().parent
HOSTS = ('localhost:3019', '127.0.0.1:3019')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, mime='application/json'):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') not in HOSTS:
            return self.reply(403, {})
        if self.path == '/':
            return self.reply(200, (ROOT / 'web/classroom.html').read_bytes(), 'text/html')
        if self.path == '/state':
            return self.reply(200, self.server.room.snapshot)
        self.reply(404, {})

    def do_POST(self):
        host = self.headers.get('Host')
        if (host not in HOSTS or self.headers.get('Origin') != 'http://' + host
                or self.headers.get('X-Lesson') != '19'):
            return self.reply(403, {})
        room = self.server.room
        if self.path not in ('/cross', '/home', '/workload'):
            return self.reply(404, {})
        if not room.lock.acquire(blocking=False):
            return self.reply(409, {'message': '이전 요청을 처리하고 있습니다.'})
        try:
            state = room.snapshot
            if (not state or time.monotonic() - room.updated > 2
                    or time.monotonic() < room.next_request or state['busy']):
                return self.reply(409, {'message': '진행 중인 작업과 연결 상태를 확인하세요.'})
            cmd = self.path[1:]
            if (cmd == 'home') == state['home']:
                return self.reply(409, {'message': '출발점 위치를 확인하세요.'})
            args = [] if cmd == 'workload' else [str(len(state['robots']))]
            room.next_request = time.monotonic() + 8
            process = subprocess.run([sys.executable, str(ROOT / 'task.py'), cmd, *args],
                                     capture_output=True, text=True, timeout=55)
            if process.returncode:
                print(process.stdout, process.stderr, flush=True)
                return self.reply(502, {'message': '일부 요청을 확인하지 못했습니다. 작업 목록을 확인하세요.'})
            self.reply(200, {'message': 'Open-RMF에 작업을 접수했습니다.'})
        except subprocess.TimeoutExpired:
            self.reply(504, {'message': '응답이 늦습니다. 다시 보내기 전에 작업 목록을 확인하세요.'})
        finally:
            room.lock.release()


class Classroom:
    def __init__(self, node, args, log):
        if args.mode not in ('mock', 'gazebo'):
            raise ValueError('Simulation only')
        self.log = log
        self.mode = args.mode
        self.graph = yaml.safe_load(args.graph.read_text())['levels']['L1']
        if is_arena(self.graph):
            self.graph['walls'] = list(wall_boxes())
        self.names = {}
        self.snapshot = {}
        self.next_request = self.updated = 0
        self.lock = Lock()
        node.create_subscription(Participants, '/rmf_traffic/participants', self.participants,
                                 QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.http = ThreadingHTTPServer(('127.0.0.1', 3019), Handler)
        self.http.room = self
        Thread(target=self.http.serve_forever, daemon=True).start()
        print('한국어 실습 화면   http://localhost:3019/', flush=True)

    def participants(self, msg):
        self.names = {str(p.id): p.description.name for p in msg.participants
                      if p.description.owner == 'waffle'}

    def update(self):
        robots = self.log.frame
        tasks = [(name, status) for name, status in self.log.status.values()]
        busy = any(r['phase'] != 'IDLE' for r in robots)
        busy |= any(status in ('queued', 'standby', 'underway', 'paused') for _, status in tasks)
        home = all(math.dist((r['x'], r['y']), v[:2]) < 0.1
                   for r, v in zip(robots, self.graph['vertices']))
        owners = {g: self.names.get(v, v) for g, v in self.log.owners.items()}
        self.snapshot = dict(
            robots=robots, graph=self.graph, mode=self.mode, home=home,
            busy=busy or self.lock.locked() or time.monotonic() < self.next_request,
            owner=owners['C'], owners=owners, time=time.time(),
            completed=sum(status == 'completed' for _, status in tasks), total=len(tasks))
        self.updated = time.monotonic()

    def close(self):
        self.http.shutdown()
        self.http.server_close()
