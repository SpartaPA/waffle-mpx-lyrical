"""Replay measured R5 contact trials against the expanded URDF visual meshes in mm."""
import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import trimesh as tm
from scipy.spatial.transform import Rotation as R
from trimesh.collision import CollisionManager
from grasp_trials import PROFILE


def xyz(text):
    return np.fromstring(text, sep=' ')


def transform(pos, rot=None):
    T=np.eye(4);T[:3,3]=pos
    if rot is not None: T[:3,:3]=rot.as_matrix()
    return T


def origin(e):
    if e is None: return np.eye(4)
    return transform(1000*xyz(e.get('xyz','0 0 0')),R.from_euler('xyz',xyz(e.get('rpy','0 0 0'))))


def verify(urdf, out):
    root=ET.parse(urdf);tree={}
    for j in root.findall('joint'):
        tree[j.find('child').get('link')]=j
    geom={}
    for link in root.findall('link'):
        name=link.get('name');pieces=[]
        for visual in link.findall('visual'):
            g=visual.find('geometry');mesh=g.find('mesh')
            if mesh is not None:
                m=tm.load_mesh(urdf.parent/mesh.get('filename'))
                m.apply_scale(1000*xyz(mesh.get('scale','1 1 1')))
            elif g.find('box') is not None: m=tm.creation.box(1000*xyz(g.find('box').get('size')))
            else: continue
            m.apply_transform(origin(visual.find('origin')));pieces.append(m)
        if pieces: geom[name]=tm.util.concatenate(pieces)
    def item_shape(k):
        if k=='bottle':
            return tm.creation.revolve([(0,0),*PROFILE,(0,210)],sections=48)
        m=tm.creation.cylinder(26.5,134,sections=64) if k=='can' else tm.creation.box([55,55,95])
        m.apply_translation([0,0,-m.bounds[0,2]]);return m
    floor=tm.creation.box([2000,2000,10]);floor.apply_translation([0,0,-5])
    fixed=['base_link','wheel_left_link','wheel_right_link','pi_camera_link','link1']
    moving=['link2','link3','link4','link5','wrist_bracket','camera_link','gripper_left_link','gripper_right_link']
    fingers=set(moving[-2:])
    skip={frozenset([tree[n].find('parent').get('link'),n]) for n in moving}
    skip.update(map(frozenset,[('wrist_bracket','camera_link'),('link5','camera_link'),('link2','link4')]))
    origins={k:origin(j.find('origin')) for k,j in tree.items()}
    world_from_trial=transform([-80,0,0],R.from_euler('z',np.pi/2))
    for item in ['can','bottle','carton']:
        cm=CollisionManager()
        for n in fixed+moving: cm.add_object(n,geom[n])
        cm.add_object('item',item_shape(item));cm.add_object('floor',floor)
        rows=list(csv.DictReader((out/f'{item}.csv').open()))
        bad=set()
        for row in rows:
            T={'base_footprint':np.eye(4)}
            def pose(n):
                if n in T:return T[n]
                j=tree[n];M=origins[n];a=j.find('axis')
                if n in moving[:4]:
                    v=float(row['q'+str(moving.index(n)+1)]);lim=j.find('limit')
                    if not float(lim.get('lower'))<=v<=float(lim.get('upper')):bad.add(('limit',n))
                    M=M@transform([0,0,0],R.from_rotvec(xyz(a.get('xyz'))*v))
                elif n in fingers:
                    v=float(row['left' if n==moving[-2] else 'right'])
                    M=M@transform(1000*xyz(a.get('xyz'))*v)
                T[n]=pose(j.find('parent').get('link'))@M
                return T[n]
            for n in fixed+moving:cm.set_transform(n,pose(n))
            pos=[float(row['item_'+k])*1000 for k in 'xyz']
            rot=R.from_quat([float(row[k]) for k in ['qx','qy','qz','qw']])
            cm.set_transform('item',world_from_trial@transform(pos,rot))
            _,pairs=cm.in_collision_internal(return_names=True)
            for a,b in pairs:
                pair={a,b}
                if pair<=set(fixed+['floor']):continue
                if frozenset(pair) in skip:continue
                if 'item' in pair and ('floor' in pair or (pair&fingers and row['phase'] in ['close','lift','settle','return','hold'])):continue
                bad.add((row['phase'],a,b))
        print(item,len(rows),'samples','unexpected pairs/limits',sorted(bad),flush=True)
        if bad: return False
    return True


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('urdf',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args();raise SystemExit(not verify(args.urdf,args.out))
