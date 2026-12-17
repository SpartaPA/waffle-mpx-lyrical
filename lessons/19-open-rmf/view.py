"""Read-only 2D classroom board. Read the local CSV live or replay a saved run."""

import argparse
import csv
import math
from pathlib import Path
import time
import tkinter as tk

import yaml

from arena_map import is_arena, wall_boxes

COLORS = ['#0a7591', '#c34c28', '#8263bb', '#238461']
INK = '#122f43'
MUTED = '#49687d'


# 저장된 graph.yaml로 화면을 그립니다. 현재 설정을 수정해도 과거 기록의 좌표계는 유지됩니다.
def draw_graph(canvas, graph):
    points = graph['vertices']
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
    scale = min(530/max(0.1, max(xs)-min(xs)), 330/max(0.1, max(ys)-min(ys)))

    def screen(x, y):
        return 336+(x-cx)*scale, 312-(y-cy)*scale

    arena = is_arena(graph)
    if arena:
        scale = 111
        cx, cy = 2.069, 1.5305
        for x0, y0, x1, y1 in wall_boxes():
            canvas.create_rectangle(*screen(x0, y0), *screen(x1, y1), fill=INK, outline='')
    seen = set()
    for a, b, opts in graph['lanes']:
        if (b, a) in seen:
            continue
        seen.add((a, b))
        ends = [*screen(*points[a][:2]), *screen(*points[b][:2])]
        canvas.create_line(*ends, width=22, fill='#fde8b6' if opts.get('mutex')
                           else '#e4edf1', capstyle=tk.ROUND)
        canvas.create_line(*ends, width=2, fill='#8eabba', dash=(4, 5))
        if arena and min(a, b) >= 8:
            x, y, u, v = ends
            canvas.create_line(x, y, (x+u)/2, (y+v)/2, arrow=tk.LAST, width=2, fill=MUTED)
    if arena:
        for i, (x, y, opts) in enumerate(points[:8]):
            u, v = screen(x, y)
            canvas.create_rectangle(u-17, v-17, u+17, v+17, outline=COLORS[i%4], width=2)
            dx = [-36, 36, -36, 36, -36, -36, 36, 36][i]
            canvas.create_text(u+dx, v-26 if i < 4 else v, text=('H' if i<4 else 'G')+str(i%4+1),
                               fill=INK, font=('Sans', 11, 'bold'))
        for x,y,name in [(2.07,3.05,'C'),(2.07,-.007,'D'),(.98,1.53,'W'),(3.158,1.53,'E')]:
            canvas.create_text(*screen(x,y), text=name, fill='#925700', font=('Sans', 12, 'bold'))
        return screen
    for x, y, opts in points:
        u, v = screen(x, y)
        canvas.create_oval(u-6, v-6, u+6, v+6, fill='white', outline=MUTED, width=2)
        canvas.create_text(u, v+(37 if y < cy else -37), text=opts['name'],
                           fill=MUTED, font=('Sans', 11, 'bold'))
    return screen


# python3 view.py --replay example --speed 2로 예제를 두 배속으로 재생합니다. 재생 속도가 기체 속도를 바꾸지는 않습니다.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, metavar='RUN')
    parser.add_argument('--speed', type=float, default=1.0)
    args = parser.parse_args()
    # --replay가 없으면 runs에서 가장 최근 states.csv를 찾아 실시간으로 읽습니다.
    folder = args.replay or max((Path(__file__).parent / 'runs').glob('*/states.csv'),
                                default=Path('missing')).parent
    if not (folder / 'states.csv').exists() or args.speed <= 0:
        parser.error('Start fleet.py or specify --replay RUN and a positive speed')
    graph = yaml.safe_load((folder / 'graph.yaml').read_text())['levels']['L1']
    root = tk.Tk()
    root.title('Waffle MPX  /  Open-RMF  /  ' + folder.name)
    board = tk.Canvas(root, width=1000, height=600, bg='#f7fafb', highlightthickness=0)
    board.pack()
    board.create_rectangle(0, 0, 1000, 68, fill=INK, width=0)
    board.create_text(26, 34, anchor='w', text=('20' if is_arena(graph) else '19') + '    /    WAFFLE    +    OPEN-RMF',
                      font=('Sans', 16, 'bold'), fill='white')
    board.create_rectangle(680, 68, 1000, 600, fill='#e9f0f5', width=0)
    screen = draw_graph(board, graph)
    board.create_text(28, 568, anchor='w', text='Solid = last report     /     Dashed = mock position during GAP',
                      font=('Sans', 11), fill=MUTED)

    with (folder / 'states.csv').open(encoding='utf-8') as stream:
        rows = csv.DictReader(stream)
        latest = {}
        pending = next(rows, None)
        origin = float(pending['t_s']) if pending else 0
        start = last_change = time.monotonic()

        def label(x, y, text, color=INK, size=11):
            board.create_text(x, y, text=text, fill=color, anchor='w',
                              font=('Sans', size, 'bold'), tags='live')

        def refresh():
            nonlocal pending, last_change
            now = time.monotonic()
            # 기록 시작 시각에 실제 경과 시간 × 배속을 더해 현재 화면에 보일 행을 정합니다.
            limit = origin+(now-start)*args.speed if args.replay else math.inf
            while True:
                if pending is None:
                    pending = next(rows, None)
                if pending is None or float(pending['t_s']) > limit:
                    break
                latest[pending['robot']] = pending
                last_change = now
                pending = None
            if latest:
                current = max(latest.values(), key=lambda r: float(r['t_s']))
                board.delete('live')
                mode = ('REPLAY' if pending else 'END') if args.replay else (
                    'LIVE' if now-last_change < 2 else 'NO DATA')
                label(519, 34, f"{mode}    {float(current['t_s']):6.1f} s", '#a0e8ea', 13)
                owners = '   '.join(g + ' ' + current['claimant_' + g] for g in 'CEDW'
                                    if 'claimant_' + g in current)
                label(690, 34, 'ID    ' + owners, '#ffda83', 11)
                for i, (name, row) in enumerate(sorted(latest.items())):
                    color = COLORS[i]
                    x, y = screen(float(row['x']), float(row['y']))
                    angle = float(row['yaw'])
                    board.create_oval(x-19, y-19, x+19, y+19, fill=color,
                                      outline='white', width=2, tags='live')
                    board.create_line(x, y, x+16*math.cos(angle), y-16*math.sin(angle),
                                      fill='white', width=3, arrow=tk.LAST, tags='live')
                    # GAP 중 mock 좌표가 있으면 마지막 보고 위치와 모의 기체 위치를 각각 표시합니다.
                    if row['phase'] == 'GAP' and row['mock_x']:
                        u, v = screen(float(row['mock_x']), float(row['mock_y']))
                        board.create_oval(u-19, v-19, u+19, v+19, outline=color,
                                          dash=(4, 3), width=3, tags='live')
                    top = 108 + 126*i
                    label(708, top, name, color, 15)
                    label(878, top, row['phase'], color, 12)
                    label(708, top+32, f"to  {row['goal'] or '-'}     age  {float(row['age_s']):.1f} s", MUTED)
                    label(708, top+60, 'task  ' + (row['task'][-12:] or '-'), MUTED)
            root.after(100, refresh)

        refresh()
        root.mainloop()


if __name__ == '__main__':
    main()
