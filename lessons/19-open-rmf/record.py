"""Read the real RMF topics and keep one directory of observations per run."""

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

        def table(filename, columns):
            stream = files.enter_context((self.folder / filename).open(
                'w', encoding='utf-8', buffering=1, newline=''))
            writer = csv.writer(stream)
            writer.writerow(columns.split())
            return writer

        level = yaml.safe_load(graph.read_text())['levels']['L1']
        self.groups = 'CDEW' if is_arena(level) else 'C'
        self.owners = dict.fromkeys(self.groups, '?')
        self.states = table('states.csv', 't_s unix_s robot task phase goal '
                            'x y yaw age_s mock_x mock_y ' +
                            ' '.join('claimant_' + g for g in self.groups))
        self.tasks = table('tasks.csv', 't_s robot task status')
        if is_arena(level):
            self.actions = table('nav2.csv', 't_s robot domain event x y yaw status error')
        self.start = time.monotonic()
        self.heartbeat = None
        self.status = {}
        self.previous = {}
        self.frame = []
        node.create_subscription(MutexGroupStates, '/mutex_group_states', self.mutex, 10)
        node.create_subscription(String, '/task_state_update', self.task, 100)

    def action(self, drive, event, status='', error=''):
        self.actions.writerow([round(time.monotonic()-self.start, 3), drive.name, drive.domain,
                               event, *drive.destination, status, error])

    def mutex(self, msg):
        self.heartbeat = time.monotonic()
        lookup = {a.group: a.claimant for a in msg.assignments}
        for group in self.groups:
            value = lookup.get(group)
            claimant = '-' if value in (None, 2**64 - 1) else str(value)
            if self.owners[group] != claimant:
                self.owners[group] = claimant
                print(f'MUTEX {group} participant={claimant}', flush=True)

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
        elapsed, timestamp = round(time.monotonic()-self.start, 3), round(time.time(), 3)
        frame = []
        for robot in robots:
            drive = robot.drive
            phase = ('GAP' if drive.stale else 'CANCEL' if robot.stopping else
                     'DRIVE' if drive.busy else 'WAIT' if robot.task else 'IDLE')
            actual = getattr(drive, 'actual', None)
            coords = [round(v, 4) for v in (*drive.pose, drive.age)]
            truth = [round(v, 4) for v in actual[:2]] if actual else ['', '']
            state = (robot.task, phase, robot.goal)
            frame.append(dict(name=robot.name, task=robot.task, phase=phase, goal=robot.goal,
                              x=coords[0], y=coords[1], yaw=coords[2], age=coords[3]))
            self.states.writerow([elapsed, timestamp, robot.name, *state, *coords,
                                  *truth, *self.owners.values()])
            if self.previous.get(robot.name) != state:
                self.previous[robot.name] = state
                print(f'{elapsed:7.1f}s {robot.name} {phase:6} '
                      f'{robot.task or "-"} -> {robot.goal or "-"}', flush=True)
        self.frame = frame
