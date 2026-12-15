"""Publish a schematic of the active L1 graph for the official RMF dashboard."""

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from rclpy.qos import DurabilityPolicy, QoSProfile
from rmf_building_map_msgs.msg import (
    AffineImage, BuildingMap, Graph, GraphEdge, GraphNode, Level,
)
import yaml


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


def publish_map(node, path):
    level = yaml.safe_load(path.read_text())['levels']['L1']
    graph = Graph(name='waffle')
    for x, y, opts in level['vertices']:
        # Only the eight parking positions should appear in the Patrol place picker.
        name = '' if opts.get('mutex') else opts['name']
        graph.vertices.append(GraphNode(x=float(x), y=float(y), name=name))
    for a, b, _ in level['lanes']:
        if a < b:  # The lesson graph contains both directions of every edge.
            graph.edges.append(GraphEdge(v1_idx=a, v2_idx=b,
                                         edge_type=GraphEdge.EDGE_TYPE_BIDIRECTIONAL))
    floor = Level(name='L1', images=[drawing(graph)], nav_graphs=[graph])
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    publisher = node.create_publisher(BuildingMap, '/map', qos)
    publisher.publish(BuildingMap(name='Waffle19', levels=[floor]))
