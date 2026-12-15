"""CAD checks and GLB export from the expanded Project 3 URDF; geometry in mm during checks."""
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import trimesh as tm
from scipy.spatial.transform import Rotation
from trimesh.collision import CollisionManager
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('urdf', type=Path, help='URDF with absolute or relative mesh paths')
parser.add_argument('output', type=Path, help='existing output directory')
parser.add_argument('--sightlines', action='store_true', help='check nominal RGB/IR rays to the grasp center')
args=parser.parse_args()
out=args.output
root=ET.parse(args.urdf)
joints={j.find('child').get('link'):j for j in root.findall('joint')}
def vec(s):return np.fromstring(s,sep=' ')
def origin(e):
 t=np.eye(4)
 if e is not None:
  t[:3,:3]=Rotation.from_euler('xyz',vec(e.get('rpy','0 0 0'))).as_matrix()
  t[:3,3]=1000*vec(e.get('xyz','0 0 0'))
 return t
def pose(n):
 if n=='link1':return np.eye(4)
 j=joints[n];return pose(j.find('parent').get('link'))@origin(j.find('origin'))
parts={}
for link in root.findall('link'):
 name=link.get('name')
 if name not in ['link1','link2','link3','link4','link5','gripper_left_link','gripper_right_link','wrist_bracket','camera_link']:continue
 for v in link.findall('visual'):
  f=v.find('geometry/mesh').get('filename')
  assert np.allclose(vec(v.find('geometry/mesh').get('scale')),.001)
  m=tm.load_mesh(args.urdf.parent / f);m.apply_transform(origin(v.find('origin')))
  parts['fasteners' if f.endswith('hardware.stl') else name]=m
def moved(m,T):m=m.copy();m.apply_transform(T);return m
def shift(x):return tm.transformations.translation_matrix(x)
def manager(*ms):
 c=CollisionManager()
 for i,m in enumerate(ms):c.add_object(str(i),m)
 return c
def dist(c,m,T=None):return c.min_distance_single(m,transform=T)
rel=lambda n: np.linalg.inv(pose('link5'))@pose(n)
b=parts['wrist_bracket'];l=parts['link5'];cam=moved(parts['camera_link'],rel('camera_link'));hw=parts['fasteners']
n=rel('camera_link')[:3,0]
assert dist(manager(b),cam)>.001
assert dist(manager(l),b,shift([0,0,.01]))>.009
print('D435 rear pad / case nominal separation mm:',round(dist(manager(b),cam),4))
print('D435 / fixed wrist minimum mm:',round(dist(manager(l),cam),3))
print('Wrist / bracket 0.01 mm lift test:',round(dist(manager(l),b,shift([0,0,.01])),4))
camhousing=manager(b,l,cam,hw)
for name in ['gripper_left_link','gripper_right_link']:
 j=joints[name];lim=j.find('limit');ax=vec(j.find('axis').get('xyz'))
 q=np.linspace(float(lim.get('lower'))*1000,float(lim.get('upper'))*1000,31)
 c=manager(b,cam,hw);ds=[dist(c,parts[name],rel(name)@shift(ax*v)) for v in q]
 bound=min(ds)-max(np.diff(q))/2
 assert bound>0
 print(name,'continuous CAD clearance lower bound mm:',round(bound,2))
if args.sightlines:
    # In link5 coordinates, sweep the two fingers across their common range.
    # The camera housing is omitted because the optical centers lie inside it.
    center = rel('end_effector_link')[:3, 3]
    sensors = ['camera_color_optical_frame', 'camera_infra1_optical_frame', 'camera_infra2_optical_frame']
    optical = np.linalg.inv(rel('camera_depth_optical_frame')) @ np.r_[center, 1]
    print('Grasp center in depth optical frame (mm):', optical[:3].round(2))
    rays = [tm.creation.cylinder(radius=0.25, segment=[rel(s)[:3, 3], center]) for s in sensors]
    fingers = ['gripper_left_link', 'gripper_right_link']
    limits = joints[fingers[0]].find('limit')
    openings = np.linspace(float(limits.get('lower')), float(limits.get('upper')), 31)
    for opening in openings:
        hand = manager(l, b, hw)
        for finger in fingers:
            axis = vec(joints[finger].find('axis').get('xyz'))
            hand.add_object(finger, parts[finger], rel(finger) @ shift(1000 * opening * axis))
        for sensor, ray in zip(sensors, rays):
            if hand.in_collision_single(ray):
                raise ValueError(f'{sensor} blocked at gripper position {opening:.5f} m')
    print(f'Unobstructed grasp-center paths: {len(openings) * len(sensors)}')
# Wrist rotation relative to forearm. Bound between samples by swept radius.
c=manager(parts['link4']);j=joints['link5'];lim=j.find('limit');o=origin(j.find('origin'))
q=np.linspace(float(lim.get('lower')),float(lim.get('upper')),101)
radius=max(np.linalg.norm(m.vertices,axis=1).max() for m in (b,cam,hw))
access=manager(b,cam,hw)
fore=manager(parts['link4'])
def clearance(v):
 T=o@tm.transformations.rotation_matrix(v,vec(j.find('axis').get('xyz')))
 fore.set_transform('0',np.linalg.inv(T))
 return fore.min_distance_other(access)
clear=min(clearance(v) for v in q)
bound=clear-radius*max(np.diff(q))/2
print('joint4 limits rad', q[0],q[-1], 'forearm continuous clearance lower bound mm:', round(bound,2))
assert bound>0
def shaft(start,axis,length):
 return tm.creation.cylinder(radius=3,height=length,segment=np.array([start,start+axis*length]))
# Driver shaft starts 0.1 mm above installed head; M2.5 first, then camera.
for y in [-8,8]:
 tool=shaft(np.array([39,y,45.35]),np.array([0,0,1]),60)
 clearance=dist(manager(b,l),tool);assert clearance>0
 print('M2.5 driver diameter 6, y',y,'clearance mm:',round(clearance,2))
for y in [-22.5,22.5]:
 center=np.array([30,y,74]);tool=shaft(center-9.6*n,-n,60)
 clearance=dist(manager(b,l,cam),tool);assert clearance>0
 print('M3 driver diameter 6, y',y,'clearance mm:',round(clearance,2))
scene=tm.Scene()
for name,m in parts.items():
 p='wrist_bracket' if name=='fasteners' else name
 m=moved(m,pose(p));m.apply_scale(.001)
 m.visual.face_colors={'wrist_bracket':[245,158,52,255],'fasteners':[64,67,73,255],'camera_link':[63,152,202,255]}.get(name,[160,173,181,255])
 scene.add_geometry(m,node_name=name,geom_name=name)
scene.export(out/'project3_arm.glb')
assert len(tm.load(out/'project3_arm.glb').geometry)==len(parts)
