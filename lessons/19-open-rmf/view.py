"""Read-only 2D classroom board. Read the local CSV live or replay a saved run."""

import argparse
import csv
import math
from pathlib import Path
import time
import tkinter as tk

import yaml

COLORS = ['#0a7591', '#c34c28', '#8263bb', '#238461']
INK = '#122f43'
MUTED = '#49687d'


def draw_graph(canvas, graph):
    points = graph['vertices']
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
    scale = min(530/max(0.1, max(xs)-min(xs)), 330/max(0.1, max(ys)-min(ys)))

    def screen(x, y):
        return 336+(x-cx)*scale, 312-(y-cy)*scale

    seen = set()
    for a, b, opts in graph['lanes']:
        if (b, a) in seen:
            continue
        seen.add((a, b))
        ends = [*screen(*points[a][:2]), *screen(*points[b][:2])]
        canvas.create_line(*ends, width=22, fill='#fde8b6' if opts.get('mutex')
                           else '#e4edf1', capstyle=tk.ROUND)
        canvas.create_line(*ends, width=2, fill='#8eabba', dash=(4, 5))
    for x, y, opts in points:
        u, v = screen(x, y)
        canvas.create_oval(u-6, v-6, u+6, v+6, fill='white', outline=MUTED, width=2)
        canvas.create_text(u, v+(37 if y < cy else -37), text=opts['name'],
                           fill=MUTED, font=('Sans', 11, 'bold'))
    return screen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, metavar='RUN')
    parser.add_argument('--speed', type=float, default=1.0)
    args = parser.parse_args()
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
    board.create_text(26, 34, anchor='w', text='19    /    WAFFLE    +    OPEN-RMF',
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
                label(710, 34, 'C    /    participant   ' + current['claimant_C'], '#ffda83', 13)
                for i, (name, row) in enumerate(sorted(latest.items())):
                    color = COLORS[i]
                    x, y = screen(float(row['x']), float(row['y']))
                    angle = float(row['yaw'])
                    board.create_oval(x-19, y-19, x+19, y+19, fill=color,
                                      outline='white', width=2, tags='live')
                    board.create_line(x, y, x+16*math.cos(angle), y-16*math.sin(angle),
                                      fill='white', width=3, arrow=tk.LAST, tags='live')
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
