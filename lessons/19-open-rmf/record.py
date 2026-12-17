"""Read the real RMF topics and keep one directory of observations per run."""

# 한 번 실행할 때마다 새 LOG 폴더가 생깁니다. 실제 담당자는 tasks.csv, 주행과 대기는 states.csv를 확인하세요.

import csv
from datetime import datetime
import json
from pathlib import Path
import shutil
import time

from rmf_fleet_msgs.msg import MutexGroupStates
from std_msgs.msg import String
import yaml

from arena_map import is_arena


class Recorder:
    def __init__(self, node, graph, mode, files):
        self.folder = (Path(__file__).parent / 'runs'
                       / f'{datetime.now():%Y%m%d-%H%M%S-%f}-{mode}')
        self.folder.mkdir(parents=True)
        shutil.copyfile(graph, self.folder / 'graph.yaml')
        print(f'LOG {self.folder}', flush=True)

        # 첫 줄에 열 이름을 기록합니다. buffering=1은 텍스트를 한 줄 단위로 버퍼링합니다.
        def table(filename, columns):
            stream = files.enter_context((self.folder / filename).open(
                'w', encoding='utf-8', buffering=1, newline=''))
            writer = csv.writer(stream)
            writer.writerow(columns.split())
            return writer

        level = yaml.safe_load(graph.read_text())['levels']['L1']
        # 19강은 C 한 곳, 경기장은 C, D, E, W 네 곳의 사용 권한을 추적합니다.
        self.groups = 'CDEW' if is_arena(level) else 'C'
        self.owners = dict.fromkeys(self.groups, '?')
        self.states = table('states.csv', 't_s unix_s robot task phase goal '
                            'x y yaw age_s mock_x mock_y ' +
                            ' '.join('claimant_' + g for g in self.groups))
        self.tasks = table('tasks.csv', 't_s robot task status')
        if is_arena(level):
            # 한 작업이 여러 구간으로 나뉘므로 nav2.csv의 전송 횟수는 작업 수보다 많을 수 있습니다.
            self.actions = table('nav2.csv', 't_s robot domain event x y yaw status error')
        self.start = time.monotonic()
        self.heartbeat = None
        self.status = {}
        self.previous = {}
        self.frame = []
        node.create_subscription(MutexGroupStates, '/mutex_group_states', self.mutex, 10)
        node.create_subscription(String, '/task_state_update', self.task, 100)

    def action(self, drive, event, status='', error=''):
        # *drive.destination은 (x, y, yaw)를 세 개의 열로 펼칩니다.
        self.actions.writerow([round(time.monotonic()-self.start, 3), drive.name, drive.domain,
                               event, *drive.destination, status, error])

    def mutex(self, msg):
        self.heartbeat = time.monotonic()
        # 그룹 이름 → 교통 참가자 ID를 매핑합니다. 이 ID를 waffle 뒤의 호기 번호로 읽지 마세요.
        lookup = {a.group: a.claimant for a in msg.assignments}
        for group in self.groups:
            value = lookup.get(group)
            claimant = '-' if value in (None, 2**64 - 1) else str(value)
            if self.owners[group] != claimant:
                self.owners[group] = claimant
                print(f'MUTEX {group} participant={claimant}', flush=True)

    # 작업 응답에서 플릿과 담당 기체를 읽습니다. 작업 ID별로 담당자나 상태가 바뀔 때만 행을 추가합니다.
    def task(self, msg):
        data = json.loads(msg.data)['data']
        owner = data.get('assigned_to') or {}
        if owner.get('group') != 'waffle':
            return
        name, task, status = owner['name'], data['booking']['id'], data['status']
        if self.status.get(task) != (name, status):
            self.status[task] = (name, status)
            self.tasks.writerow([round(time.monotonic()-self.start, 3), name, task, status])
            print(f'TASK {name} {task} {status}', flush=True)

    def sample(self, robots):
        # t_s는 이 실행의 경과 시간, unix_s는 절대 시각입니다. 한 번에 기록한 기체들은 같은 t_s를 공유합니다.
        elapsed, timestamp = round(time.monotonic()-self.start, 3), round(time.time(), 3)
        frame = []
        for robot in robots:
            drive = robot.drive
            # 조건식을 왼쪽부터 평가합니다. WAIT는 작업이 있으나 구동기가 바쁘지 않은 상태입니다.
            # 이 값만으로 공용 통로 때문이라고 단정할 수 없습니다. DRIVE도 실제 속도가 0일 수 있어 위치 변화를 함께 보세요.
            phase = ('GAP' if drive.stale else 'CANCEL' if robot.stopping else
                     'DRIVE' if drive.busy else 'WAIT' if robot.task else 'IDLE')
            actual = getattr(drive, 'actual', None)
            coords = [round(v, 4) for v in (*drive.pose, drive.age)]
            truth = [round(v, 4) for v in actual[:2]] if actual else ['', '']
            state = (robot.task, phase, robot.goal)
            frame.append(dict(name=robot.name, task=robot.task, phase=phase, goal=robot.goal,
                              x=coords[0], y=coords[1], yaw=coords[2], age=coords[3]))
            # 열 순서를 위의 헤더와 맞춥니다. 별표로 튜플과 딕셔너리 값들을 각각 여러 열로 펼칩니다.
            self.states.writerow([elapsed, timestamp, robot.name, *state, *coords,
                                  *truth, *self.owners.values()])
            if self.previous.get(robot.name) != state:
                self.previous[robot.name] = state
                print(f'{elapsed:7.1f}s {robot.name} {phase:6} '
                      f'{robot.task or "-"} -> {robot.goal or "-"}', flush=True)
        self.frame = frame
