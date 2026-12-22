"""Gazebo 전용 V2V 실습. 주행 명령을 발행하지 않는 ROS 2 상태 공유 노드 네 개."""
import argparse
from contextlib import ExitStack
import csv
from datetime import datetime
import json
from math import atan2, dist, isfinite
import os
from pathlib import Path
from queue import Empty, Queue
import signal
from threading import Thread
import time
from uuid import uuid4

import yaml
from nav_msgs.msg import Odometry
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import String

from session import current, HERE, ROBOTS, mission
from protocol import LAB, Radio, Link, load_policy
from web import dashboard

from arena_map import wall_boxes


def ms():
    # 네 기체를 같은 노트북에서 실행하므로 공통 단조 시계를 사용합니다.
    return time.monotonic_ns() // 1_000_000


def executor(files, domain):
    ctx = Context()
    ctx.init(args=[], domain_id=domain)
    files.callback(ctx.try_shutdown)
    engine = SingleThreadedExecutor(context=ctx)
    return engine


def node_for(files, engine, name):
    node = Node(name, context=engine.context)
    files.callback(node.destroy_node)
    engine.add_node(node)
    return node


def watch_odom(files, name, domain, positions):
    # /odom은 81~84에서 각각 읽습니다. 경로 제어와 통신 실험이 서로 독립적입니다.
    def update(msg):
        body = msg.pose.pose
        x, y = body.position.x, body.position.y
        yaw = 2 * atan2(body.orientation.z, body.orientation.w)
        if msg.header.frame_id == 'odom' and all(map(isfinite, (x, y, yaw))):
            positions[name] = dict(x=round(x, 4), y=round(y, 4), yaw=round(yaw, 4), at=ms())

    engine = executor(files, domain)
    node = node_for(files, engine, name + '_v2v_odom')
    node.create_subscription(Odometry, '/odom', update, 1)
    thread = Thread(target=engine.spin, daemon=True)
    thread.start()
    files.callback(thread.join, 3)
    files.callback(engine.shutdown)
    return node


def topic(robot):
    return f'/lesson22/{robot}/state'


class Exchange:
    def __init__(self, files, folder, policy, auto):
        self.folder = folder
        self.domain = int(os.environ['ROS_DOMAIN_ID'])
        self.session = uuid4().hex
        self.solve, self.score = load_policy(policy)
        self.source = policy.parent.name + '/' + policy.name
        # 중복 실행이면 새 기록 폴더를 만들기 전에 알립니다.
        self.controls = Queue(maxsize=10)
        try:
            self.http = dashboard(files, self.controls)
        except OSError as exc:
            raise RuntimeError('3022 포트를 열 수 없습니다. 기존 B를 확인하세요.') from exc
        self.out = HERE / 'runs' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.out.mkdir(parents=True)
        (self.out / 'session.json').write_text(json.dumps(dict(
            run=folder.name, session=self.session, policy=self.source, score=self.score,
            domain=self.domain, robots=ROBOTS), indent=2))
        print('V2V LOG', self.out, flush=True)
        print('수신 함수', self.source, '기본 시험', self.score)

        def table(name, columns):
            handle = files.enter_context((self.out / name).open('x', buffering=1))
            writer = csv.writer(handle)
            writer.writerow(columns.split())
            return writer.writerow

        self.packet = table('packets.csv', 't_ms sender receiver seq mode frame delay_ms decision x y phase')
        self.event = table('events.csv', 't_ms sender receiver event age_ms error_m')
        self.sample_row = table('samples.csv', 't_ms sender receiver status x y last_x last_y age_ms error_m')
        self.base = ms()
        self.radio = {n: Radio() for n in ROBOTS}
        self.peers = {dest: {src: Link() for src in ROBOTS if src != dest} for dest in ROBOTS}
        self.status = {}
        self.modes = {}
        self.armed = auto
        self.initial = {}
        self.live = {}
        self.ready = False
        self.inputs = {n: watch_odom(files, n, d, self.live) for n, d in ROBOTS.items()}
        self.engine = executor(files, self.domain)
        files.callback(self.engine.shutdown)
        self.pub = {}
        for dest in ROBOTS:
            # 각 ROS 노드는 자기 상태만 발행하고 다른 세 기체의 토픽을 구독합니다.
            node = node_for(files, self.engine, dest + '_v2v')
            self.pub[dest] = node.create_publisher(String, topic(dest), 20)
            for src in self.peers[dest]:
                # 기본 인수로 이름을 고정해야 네 노드가 마지막 이름만 참조하지 않습니다.
                node.create_subscription(String, topic(src),
                                         lambda msg, d=dest, s=src: self.receive(d, s, msg), 20)
        self.recent = []
        self.next_frame = 0
        self.next_check = 0
        self.last_ready = self.base
        level = yaml.safe_load((self.folder / 'graph.yaml').read_text())['levels']['L1']
        self.graph = dict(walls=list(wall_boxes()), vertices=level['vertices'], lanes=level['lanes'])
        print('상태 공유 화면   http://localhost:3022/')

    def receive(self, dest, src, msg):
        # 다른 회차의 늦은 메시지는 현재 세션의 순번 기록과 섞지 않습니다.
        try:
            p = json.loads(msg.data)
            if p['session'] != self.session or p['robot'] != src:
                return
        except (ValueError, KeyError, TypeError):
            return
        now = ms()
        link = self.peers[dest][src]
        decision = link.receive(p, now, self.solve)
        self.packet([now-self.base, src, dest, p['seq'], p['mode'], p['frame'], link.delay,
                     decision, p['x'], p['y'], p['phase']])

    def log(self, now, src, dest, event, age='', error=''):
        row = [now-self.base, src, dest, event, age, error]
        self.event(row)
        self.recent = [row] + self.recent[:11]
        print(f'{row[0]/1000:6.1f}s {src} → {dest}  {event}')

    def command(self, now):
        try:
            name, mode, delay, duration = self.controls.get_nowait()
        except Empty:
            return
        self.armed = False
        self.radio[name].set_mode(mode, now, delay, duration)
        self.log(now, name, '*', 'set_' + mode)

    def sample(self, now):
        # RMF 작업 단계는 같은 회차의 기록에서 읽고, 위치는 별도 ROS 구독에서 얻습니다.
        groups = mission.frame(self.folder)
        poses = {}
        for n, row in groups.items():
            live = self.live.get(n)
            if not live or now-live['at'] > 400:
                continue
            pose = dict(live, phase=row['phase'], goal=row['goal'], task=row['task'])
            poses[n] = pose
            if self.armed and self.ready and n == 'waffle1':
                xy = (pose['x'], pose['y'])
                if row['phase'] == 'DRIVE' and dist(self.initial.setdefault(n, xy), xy) > .04:
                    self.radio[n].set_mode('auto', now)
                    self.armed = False
                    self.log(now, n, '*', 'set_auto')
            radio = self.radio[n]
            radio.advance(now)
            if self.modes.get(n) != radio.mode:
                self.log(now, n, '*', radio.mode)
                self.modes[n] = radio.mode
            radio.schedule(now, pose, self.session, n)
            if radio.mode == 'loss':
                self.packet([now-self.base, n, '*', radio.seq, 'loss', 'map', '', 'drop',
                             pose['x'], pose['y'], pose['phase']])
        links = {}
        for dest, peers in self.peers.items():
            links[dest] = {}
            for src, link in peers.items():
                state = link.snapshot(now, poses.get(src))
                links[dest][src] = state
                # 지연/끊김 중에도 원본과 마지막 위치를 기록합니다. 정상 구간은 1초 간격입니다.
                if src in poses and (state['status'] != 'LIVE' or now >= self.next_check):
                    last = state['last'] or {}
                    self.sample_row([now-self.base, src, dest, state['status'],
                                     poses[src]['x'], poses[src]['y'], last.get('x'), last.get('y'),
                                     state['age'], state['error']])
                if self.status.get((dest, src)) != state['status']:
                    self.log(now, src, dest, state['status'], state['age'], state['error'])
                    self.status[dest, src] = state['status']
        # READY 표시는 12경로에서 한 번 이상 실제 수신하고 4대의 원본 위치가 모두 갱신될 때만 켭니다.
        ready = len(poses) == 4 and all(link.rx is not None for p in self.peers.values() for link in p.values())
        if ready and not self.ready:
            print('READY V2V  4대 / 12개 수신 경로')
        self.ready = ready
        if ready:
            self.last_ready = now
        if now-self.last_ready > 15000:
            raise RuntimeError('네 대의 /odom 또는 V2V 수신을 확인하세요.')
        if now >= self.next_check:
            self.next_check = now+1000
            if time.time() - float(groups['waffle1']['unix_s']) > 2:
                raise RuntimeError('A의 상태 갱신이 멈췄습니다.')
            if ready and any(node.count_publishers('/odom') != 1 for node in self.inputs.values()):
                raise RuntimeError('도메인별 /odom 발행자가 정확히 한 개여야 합니다.')
        channels = {n: dict(mode=r.mode, seq=r.seq, sent=r.sent, lost=r.lost,
                            left=r.remaining(now)) for n, r in self.radio.items()}
        self.http.snapshot = dict(ready=self.ready, domain=self.domain, run=self.folder.name,
                                  score=self.score, source=self.source, elapsed=now-self.base,
                                  robots=poses, links=links, events=self.recent, armed=self.armed,
                                  graph=self.graph, channels=channels)
        self.http.updated = time.monotonic()

    def run(self):
        while True:
            self.engine.spin_once(timeout_sec=.008)
            now = ms()
            self.command(now)
            if now >= self.next_frame:
                self.next_frame = now+100
                self.sample(now)
            for name, radio in self.radio.items():
                for pkt in radio.due(now):
                    self.pub[name].publish(String(data=json.dumps(pkt)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--starter', action='store_const', const=LAB/'starter/22.py', dest='policy')
    source.add_argument('--file', type=Path, dest='policy', help='직접 만든 solve 파일 경로')
    parser.add_argument('--manual', action='store_true', help='자동 실험을 끄고 수동으로 시작')
    args = parser.parse_args()
    folder = current()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        with ExitStack() as files:
            exchange = Exchange(files, folder, args.policy or LAB/'work/22.py', not args.manual)
            exchange.run()
    except KeyboardInterrupt:
        print('V2V 종료. 주행 중인 A는 별도입니다.')
    except (KeyError, SyntaxError, TypeError) as exc:
        raise SystemExit(f'work/22.py의 solve 함수와 반환 형식을 확인하세요. {exc}')
    except (RuntimeError, OSError, ValueError) as exc:
        raise SystemExit(f'V2V 중단  {exc}')


if __name__ == '__main__':
    main()
