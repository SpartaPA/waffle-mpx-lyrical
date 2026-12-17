"""Publish a schematic of the active L1 graph for the official RMF dashboard."""

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from rclpy.qos import DurabilityPolicy, QoSProfile
from rmf_building_map_msgs.msg import (
    AffineImage, BuildingMap, Graph, GraphEdge, GraphNode, Level,
)
import yaml

from arena_map import is_arena, wall_boxes


# Open-RMF Web에 보일 경기장 배경입니다. 지도 좌표를 픽셀로 바꿔 차선과 벽을 표시합니다.
def arena_drawing(level):
    image = Image.new('RGB', (1200, 900), '#f6f9fb')
    canvas = ImageDraw.Draw(image)
    font = ImageFont.truetype('DejaVuSans-Bold.ttf', 21)
    left, top, scale = -.931, 3.7805, .005
    def pt(x, y):
        return round((x-left)/scale), round((top-y)/scale)
    points = [pt(x, y) for x, y, _ in level['vertices']]
    for x0, y0, x1, y1 in wall_boxes():
        canvas.rectangle([pt(x0, y1), pt(x1, y0)], '#394f64')
    for a, b, opts in level['lanes']:
        canvas.line((points[a], points[b]), fill='#ffd990' if opts else '#dce7ee', width=32)
    for i, (x, y) in enumerate(points):
        if i < 8:
            canvas.ellipse((x-19,y-19,x+19,y+19), fill='white', outline='#177e87', width=4)
            canvas.text((x, y-48 if i<4 else y+42), level['vertices'][i][2]['name'],
                        font=font, anchor='mm', fill='#143f55')
    for x, y, name in [(2.07,3.05,'C'),(2.07,-.007,'D'),(3.158,1.53,'E'),(.98,1.53,'W')]:
        canvas.text(pt(x,y), name, font=font, anchor='mm', fill='#79410c')
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return AffineImage(name='arena_1216_final', x_offset=left, y_offset=top, scale=scale,
                       encoding='png', data=buffer.getvalue())


# 기본 19강은 정점 전체가 들어가도록 그래프의 가로·세로 범위로 축척을 정합니다.
def drawing(graph):
    # RMF's AffineImage offset denotes the top left corner, in metres.
    xs = [v.x for v in graph.vertices]
    ys = [v.y for v in graph.vertices]
    span = max(max(xs)-min(xs), 1.5*(max(ys)-min(ys)), 1)
    scale = span / 900
    left, top = (max(xs)+min(xs))/2 - 600*scale, (max(ys)+min(ys))/2 + 400*scale
    image = Image.new('RGB', (1200, 800), '#f6f9fb')
    canvas = ImageDraw.Draw(image)
    font = ImageFont.truetype('DejaVuSans-Bold.ttf', 24)
    points = [(round((x-left)/scale), round((top-y)/scale)) for x, y in zip(xs, ys)]
    for edge in graph.edges:
        a, b = edge.v1_idx, edge.v2_idx
        color = '#f6d28e' if {a, b} == {8, 9} else '#d6e5ed'
        canvas.line([points[a], points[b]], width=54, fill=color)
        canvas.line([points[a], points[b]], width=3, fill='#65889c')
    for i, (x, y) in enumerate(points):
        canvas.ellipse((x-22, y-22, x+22, y+22), fill='white', outline='#216982', width=5)
        text = graph.vertices[i].name or ('west' if i == 8 else 'east')
        canvas.text((x, y+(74 if y >= 400 else -74)), text, font=font,
                    fill='#143f55', anchor='mm')
    x1, y1 = points[8]
    x2, y2 = points[9]
    canvas.text(((x1+x2)/2, (y1+y2)/2-45), 'MUTEX  C', font=font,
                fill='#86550c', anchor='mm')
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return AffineImage(name='lesson19', x_offset=left, y_offset=top, scale=scale,
                       encoding='png', data=buffer.getvalue())


# 웹용 그래프와 이미지를 한 층(L1)으로 묶어 관제 도메인의 /map으로 보냅니다.
def publish_map(node, path):
    level = yaml.safe_load(path.read_text())['levels']['L1']
    graph = Graph(name='waffle')
    for idx, (x, y, opts) in enumerate(level['vertices']):
        # Only the eight parking positions should appear in the Patrol place picker.
        name = opts['name'] if idx < 8 else ''
        graph.vertices.append(GraphNode(x=float(x), y=float(y), name=name))
    # 방향이 반대인 짝이 있으면 양방향 간선 하나로 표시합니다. 일방통행은 원래 방향을 유지합니다.
    edges = {(a, b) for a, b, _ in level['lanes']}
    for a, b, _ in level['lanes']:
        both = (b, a) in edges
        if not both or a < b:
            kind = GraphEdge.EDGE_TYPE_BIDIRECTIONAL if both else GraphEdge.EDGE_TYPE_UNIDIRECTIONAL
            graph.edges.append(GraphEdge(v1_idx=a, v2_idx=b, edge_type=kind))
    image = arena_drawing(level) if is_arena(level) else drawing(graph)
    floor = Level(name='L1', images=[image], nav_graphs=[graph])
    # 늦게 연결한 구독자도 마지막 지도를 받을 수 있게 설정합니다. 여기의 BuildingMap과 기체별 Nav2 격자 지도를 구분하세요.
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    publisher = node.create_publisher(BuildingMap, '/map', qos)
    publisher.publish(BuildingMap(name='Waffle19', levels=[floor]))
