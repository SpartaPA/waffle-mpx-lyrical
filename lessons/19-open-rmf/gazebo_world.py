"""Build the fixed L1 teaching arena from the lesson graph and repository meshes."""

import math
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont
import yaml

ROOT = Path(__file__).resolve().parent
MESHES = ROOT.parents[1] / 'turtlebot3_manipulation_description/meshes'
COLORS = ['#008fa4', '#ed6336', '#8254c4', '#1a9b62']


# 19강의 바닥 그림을 만듭니다. 20강 경기장 바닥과 벽은 아래 venue20()에서 만듭니다.
def floor_plan(graph, path):
    # 9 x 6 metres, with +Y pointing up the printed plan.
    canvas = Image.new('RGB', (2700, 1800), '#d6dfe3')
    ink = ImageDraw.Draw(canvas)

    def point(x, y):
        return round(1350+300*x), round(900-300*y)

    def label(x, y, text, size, color):
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', size)
        ink.text(point(x, y), text, fill=color, font=font, anchor='mm')

    for i in range(1, 18):
        ink.line((150*i, 0, 150*i, 1800), '#becbd0', 2)
    for i in range(1, 12):
        ink.line((0, 150*i, 2700, 150*i), '#becbd0', 2)
    vertices = graph['vertices']
    for a, b, meta in graph['lanes']:
        if a >= b:
            continue
        trace = [point(*vertices[i][:2]) for i in (a, b)]
        ink.line(trace, '#ffcb4c' if meta else '#f3f7f8', 168)
        ink.line(trace, '#bc780a' if meta else '#829aa8', 7)
    for i, (x, y, meta) in enumerate(vertices):
        u, v = point(x, y)
        if i < 8:
            color = COLORS[i % 4]
            ink.rounded_rectangle((u-111, v-111, u+111, v+111), 24,
                                  color if i < 4 else 'white', color, 14)
            if i >= 4:
                label(x, y, str(i-3), 98, color)
            label(x, y+math.copysign(0.57, y), meta['name'].upper(), 59, '#142d40')
        else:
            ink.ellipse((u-83, v-83, u+83, v+83), '#ffe5a2', '#ad7206', 8)
            label(x, y, meta['name'].upper(), 38, '#624310')
    ink.rectangle((1160, 824, 1540, 976), '#ffcb4c')
    label(0, 0, 'C', 122, '#443212')
    for sign in (-1, 1):
        label(2.82*sign, 0, 'L1   /   ' + ('WEST' if sign < 0 else 'EAST'), 45, '#667f8e')
    # OGRE's box top uses +Y as the texture's horizontal axis.
    canvas.transpose(Image.Transpose.ROTATE_90).save(path)


# **attrs는 여러 키워드 인자를 사전으로 모읍니다. 이 함수로 SDF 안의 XML 요소를 만듭니다.
def element(parent, key, value=None, **attrs):
    child = ET.SubElement(parent, key, **attrs)
    if value is not None:
        child.text = str(value)
    return child


def pose(item, xyz, rpy=(0, 0, 0)):
    element(item, 'pose', ' '.join(map(str, (*xyz, *rpy))))


# visual은 화면에 보이는 형상, collision은 물리 충돌을 계산할 형상입니다.
def shape(link, name, xyz, kind, spec, color=None, rpy=(0, 0, 0)):
    item = element(link, 'visual' if color else 'collision', name=name)
    pose(item, xyz, rpy)
    geometry = element(element(item, 'geometry'), kind)
    for prop, value in spec.items():
        element(geometry, prop, value)
    if color:
        rgb = ' '.join(f'{v/255:.4f}' for v in bytes.fromhex(color[1:])) + ' 1'
        material = element(item, 'material')
        element(material, 'ambient', rgb)
        element(material, 'diffuse', rgb)
        element(material, 'specular', '0.12 0.12 0.12 1')
    return item


def box(link, name, xyz, size, color, solid=False):
    spec = {'size': ' '.join(map(str, size))}
    if solid:
        shape(link, name, xyz, 'box', spec)
    return shape(link, name, xyz, 'box', spec, color)


def mesh(link, file, xyz, color, pitch=0):
    uri = (MESHES / (file + '.stl')).resolve(strict=True).as_uri()
    shape(link, Path(file).name, xyz, 'mesh',
          {'uri': uri, 'scale': '0.001 0.001 0.001'}, color, (0, pitch, 0))


def inertia(link, mass, moments, center=(0, 0, 0)):
    inertial = element(link, 'inertial')
    pose(inertial, center)
    element(inertial, 'mass', mass)
    tensor = element(inertial, 'inertia')
    for key, value in zip(('ixx', 'iyy', 'izz'), moments):
        element(tensor, key, value)


# 기체 번호와 출발점 좌표로 모델을 하나 만듭니다. 바퀴와 구동 플러그인은 기체마다 따로 붙습니다.
def waffle(world, number, xy):
    name = f'waffle{number}'
    accent = COLORS[number-1]
    model = element(world, 'model', name=name)
    pose(model, (*xy, 0.002), (0, 0, 0 if number % 2 else math.pi))
    base = element(model, 'link', name='base')
    inertia(base, 2.5, (0.038, 0.04, 0.032), (-0.064, 0, 0.095))
    mesh(base, 'turtlebot3_waffle_pi/base', (-0.064, 0, 0.01), '#343e4a')
    shape(base, 'body', (-0.064, 0, 0.072), 'box', {'size': '0.266 0.266 0.108'})
    box(base, 'bumper', (-0.064, 0, 0.098), (0.282, 0.289, 0.021), accent)
    box(base, 'scanner', (-0.024, 0, 0.132), (0.04, 0.055, 0.034), '#172633')
    mesh(base, 'mount/D435_body', (0.1061547, 0, 0.075), '#bbc7d2')
    mesh(base, 'mount/D435_A1_PLA', (0.1061547, 0, 0.075), accent)

    # Rigid OpenMANIPULATOR-X in the SRDF home pose. Only the wheels articulate.
    mesh(base, 'open_manipulator_x/link1', (-0.092, 0, 0.101), '#555e69')
    mesh(base, 'open_manipulator_x/link2', (-0.08, 0, 0.137), accent)
    x, z = -0.08, 0.1775
    for part, pitch, dx, dz in [('link3', -1.0, 0.024, 0.128), ('link4', -0.3, 0.124, 0)]:
        mesh(base, 'open_manipulator_x/' + part, (x, 0, z), accent, pitch)
        x, z = x + dx*math.cos(pitch) + dz*math.sin(pitch), z - dx*math.sin(pitch) + dz*math.cos(pitch)
    mesh(base, 'open_manipulator_x/link5', (x, 0, z), '#536575')
    for side, sign in [('left', 1), ('right', -1)]:
        mesh(base, f'open_manipulator_x/gripper_{side}_palm',
             (x+0.0817, 0.021*sign, z), '#333d48')
        caster = shape(base, f'caster_{side}', (-0.177, sign*0.064, 0.012),
                       'sphere', {'radius': 0.012})
        contact = element(element(element(caster, 'surface'), 'friction'), 'ode')
        element(contact, 'mu', 0.001)
        element(contact, 'mu2', 0.001)
        # sign으로 좌우 바퀴를 차체 중심에서 반대쪽에 배치합니다. 두 중심 사이 거리는 0.288 m입니다.
        wheel = element(model, 'link', name=side)
        pose(wheel, (0, sign*0.144, 0.033))
        inertia(wheel, 0.029, (1.12e-5, 2.07e-5, 1.12e-5))
        mesh(wheel, f'turtlebot3_waffle_pi/{side}_tire', (0, 0, 0), '#17202a')
        shape(wheel, 'tire', (0, 0, 0), 'cylinder', {'radius': 0.033, 'length': 0.018},
              rpy=(math.pi/2, 0, 0))
        joint = element(model, 'joint', name=side+'_joint', type='revolute')
        element(joint, 'parent', 'base')
        element(joint, 'child', side)
        element(element(joint, 'axis'), 'xyz', '0 1 0')

    # 차동 구동 플러그인은 각 모델의 속도 명령을 두 바퀴의 회전으로 바꿉니다.
    drive = element(model, 'plugin', filename='gz-sim-diff-drive-system',
                    name='gz::sim::systems::DiffDrive')
    for key, value in dict(left_joint='left_joint', right_joint='right_joint',
                           wheel_separation=0.288, wheel_radius=0.033,
                           topic=f'/model/{name}/cmd_vel', odom_publish_frequency=20).items():
        element(drive, key, value)


def arena(world, texture):
    model = element(world, 'model', name='training_floor')
    element(model, 'static', 'true')
    room = element(model, 'link', name='arena')
    floor = box(room, 'floor', (0, 0, -0.06), (9, 6, 0.12), '#ffffff', True)
    metal = element(element(floor.find('material'), 'pbr'), 'metal')
    element(metal, 'albedo_map', texture.as_uri())
    element(metal, 'roughness', 0.95)
    element(metal, 'metalness', 0)
    for side in (-1, 1):
        box(room, f'edge_{side}', (0, side*2.97, 0.055), (9, 0.06, 0.11), '#34485b', True)
        box(room, f'wall_{side}', (side*4.46, 0, 0.19), (0.08, 6, 0.38), '#34485b', True)
        # Two real barriers leave a single one-metre opening at y=0.
        box(room, f'divider_{side}', (0, side*1.72, 0.14), (0.92, 2.44, 0.28), '#33495b', True)
        for n in range(5):
            y = side*(0.76+0.48*n)
            box(room, f'tray_{side}_{n}', (0, y, 0.30), (0.86, 0.435, 0.055), '#587087')
            for k in (-1, 1):
                box(room, f'parcel_{side}_{n}_{k}', (k*0.205, y, 0.452),
                    (0.37, 0.38, 0.25), '#cf995e' if n % 2 else '#d9b179')
                box(room, f'tape_{side}_{n}_{k}', (k*0.205, y, 0.58),
                    (0.065, 0.38, 0.007), '#f5d79f')
        box(room, f'yellow_{side}', (0, 0.50*side, 0.15), (0.96, 0.04, 0.30), '#f6aa22', True)
        for n in range(3):
            y = (n-1)*1.9
            x = side*4.13
            box(room, f'rack_{side}_{n}', (x, y, 0.23), (0.57, 1.62, 0.46), '#506577', True)
            for k in (-1, 0, 1):
                box(room, f'tote_{side}_{n}_{k}', (x, y+0.52*k, 0.60),
                    (0.51, 0.455, 0.28), '#177e8c' if k else '#e7894c')
                box(room, f'tag_{side}_{n}_{k}', (x, y+0.52*k, 0.745),
                    (0.24, 0.09, 0.01), '#e6eced')


# 20강은 경로를 바닥에 그리고 지도에서 읽은 벽을 물리 장애물로 추가합니다.
def venue20(world, graph, texture):
    from arena_map import validate_arena, wall_boxes
    validate_arena(graph)
    # Pillow draws a new metric plan for the floor. The supplied map stays unchanged.
    canvas = Image.new('RGB', (2400, 2100), '#dce5eb')
    ink = ImageDraw.Draw(canvas)
    def xy(x, y):
        return round(1200 + (x-2.069)*500), round(1050 - (y-1.5305)*500)
    def label(u, v, text, size, color):
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', size)
        ink.text((u, v), text, font=font, fill=color, anchor='mm')

    for i in range(-1, 10):
        ink.line([xy(i/2, -1), xy(i/2, 4)], fill='#c6d1da', width=3)
        ink.line([xy(-1, i/2), xy(5, i/2)], fill='#c6d1da', width=3)
    # 좌표를 바닥 그림의 픽셀로 변환합니다. 그림의 차선 폭을 바꿔도 RMF의 경로나 점유 폭은 바뀌지 않습니다.
    pts = [xy(x, y) for x, y, _ in graph['vertices']]
    for a, b, opts in graph['lanes']:
        ink.line([pts[a], pts[b]], '#ffda85' if opts else '#f7fafc', 110)
    for a, b, opts in graph['lanes']:
        u, v = pts[a]
        x, y = pts[b]
        ink.line([(u, v), (x, y)], '#80919d', 5)
        if min(a, b) < 8:
            continue
        angle = math.atan2(y-v, x-u)
        dx, dy = math.cos(angle), math.sin(angle)
        mx, my = (u+x)/2, (v+y)/2
        ink.polygon([(mx+dx*r-dy*l, my+dy*r+dx*l) for r, l in
                     [(25, 0), (-16, -23), (-16, 23)]], '#263f50')
    for i, (u, v) in enumerate(pts[:8]):
        color = COLORS[i%4]
        ink.rounded_rectangle((u-91, v-91, u+91, v+91), 24,
                              color if i<4 else 'white', color, 11)
        label(u, v, ('H' if i<4 else 'G') + str(i%4+1), 67, 'white' if i<4 else color)
    for x, y, text in [(2.065, 3.055, 'C'), (2.073, -.007, 'D'),
                       (3.158, 1.53, 'E'), (.98, 1.53, 'W')]:
        u, v = xy(x, y)
        ink.ellipse((u-57, v-57, u+57, v+57), '#f9be53')
        label(u, v, text, 70, '#593510')
    canvas.transpose(Image.Transpose.ROTATE_90).save(texture)
    model = element(world, 'model', name='arena_1216_final')
    element(model, 'static', 'true')
    room = element(model, 'link', name='arena')
    floor = box(room, 'floor', (2.069, 1.5305, -.05), (4.8, 4.2, .1), '#ffffff', True)
    metal = element(element(floor.find('material'), 'pbr'), 'metal')
    element(metal, 'albedo_map', texture.as_uri())
    element(metal, 'roughness', 0.96)
    element(metal, 'metalness', 0)
    # 벽의 양 끝 좌표에서 중심과 가로·세로 길이를 구합니다. 마지막 True는 충돌 형상도 함께 만듭니다.
    for i, (a, b, c, d) in enumerate(wall_boxes()):
        box(room, f'wall_{i}', ((a+c)/2, (b+d)/2, .105),
            (c-a, d-b, .21), '#344b62', True)


# demo.py와 export_world.py가 공통으로 호출합니다. arena20=True일 때 경기장 파일을 선택합니다.
def build_world(directory, count, arena20=False):
    from arena_map import GRAPH20
    path = GRAPH20 if arena20 else ROOT / 'config/graph.yaml'
    graph = yaml.safe_load(path.read_text())['levels']['L1']
    texture = directory / 'floor.png'
    sdf = ET.Element('sdf', version='1.10')
    world = element(sdf, 'world', name='lesson19')
    physics = element(world, 'physics', name='classroom', type='ignored')
    element(physics, 'max_step_size', 0.002)
    element(physics, 'real_time_factor', 1.0)
    for lib, system in [('physics', 'Physics'), ('user-commands', 'UserCommands'),
                        ('scene-broadcaster', 'SceneBroadcaster')]:
        element(world, 'plugin', filename=f'gz-sim-{lib}-system', name='gz::sim::systems::'+system)
    scene = element(world, 'scene')
    element(scene, 'ambient', '0.63 0.65 0.69 1')
    element(scene, 'background', '0.16 0.22 0.29 1')
    element(scene, 'grid', 'false')
    light = element(world, 'light', name='sun', type='directional')
    pose(light, (0, 0, 8))
    element(light, 'diffuse', '0.88 0.86 0.8 1')
    element(light, 'direction', '-0.4 0.38 -1')
    element(light, 'cast_shadows', 'true')
    if arena20:
        venue20(world, graph, texture)
    else:
        floor_plan(graph, texture)
        arena(world, texture)
    # 그래프의 처음 네 정점이 home1~4입니다. 인덱스 i는 0부터, 기체 번호는 1부터 시작합니다.
    for i in range(count):
        waffle(world, i+1, graph['vertices'][i][:2])
    path = directory / ('arena_1216_final.sdf' if arena20 else 'lesson19.sdf')
    ET.indent(sdf)
    ET.ElementTree(sdf).write(path, encoding='unicode')
    return path
