"""Contact dynamics of the two jaws along the R5 floor-pick paths (SI units)."""
import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
import trimesh
from scipy.optimize import root
from scipy.spatial.transform import Rotation

PITCH = {"can": 0.45, "bottle": 0.45, "carton": 0.22}
HOME = np.array([0.295, 0.215])
# Collision geometry and empty masses from the course build_usd.py.
ITEMS = {"can": (0.065, 0.011), "bottle": (0.160, 0.015), "carton": (0.076, 0.010)}
PROFILE = [(30, 0), (32.5, 6), (32.5, 140), (22, 160), (14, 175), (14, 192),
           (15, 192), (15, 210)]


def arm_ik(r, z, pitch):
    def residual(q):
        a, b = q
        return [0.024*np.cos(a)+0.128*np.sin(a)+0.124*np.cos(a+b)+0.126*np.cos(pitch)-r,
                0.1775-0.024*np.sin(a)+0.128*np.cos(a)-0.124*np.sin(a+b)-0.126*np.sin(pitch)-z]
    q = root(residual, [0.6, 0])
    assert np.linalg.norm(residual(q.x)) < 1e-8
    return [np.pi/2, *q.x, pitch-sum(q.x)]


def contact_model(item, meshes, *, xml=False):
    model = ET.Element('mujoco')
    ET.SubElement(model, 'compiler', angle='radian')
    ET.SubElement(model, 'option', timestep='0.002', integrator='implicitfast', iterations='80', cone='elliptic')
    defaults=ET.SubElement(model,'default')
    ET.SubElement(defaults,'geom',solref='.006 1',solimp='.94 .99 .0005')
    assets = ET.SubElement(model, 'asset')
    world = ET.SubElement(model, 'worldbody')
    ET.SubElement(world, 'geom', name='floor', type='plane', size='1 1 .02')
    carrier = ET.SubElement(world, 'body', name='carriage', pos='.295 0 .215')
    ET.SubElement(carrier,'inertial',pos='0 0 0',mass='1',diaginertia='.01 .01 .01')
    for name,axis in [('radial','1 0 0'),('vertical','0 0 1')]:
        ET.SubElement(carrier,'joint',name=name,type='slide',axis=axis,damping='140')
    offset=-Rotation.from_euler('y',PITCH[item]).apply([.126,0,0])
    wrist=ET.SubElement(carrier,'body',name='wrist',pos=' '.join(map(str,offset)),euler=f'0 {PITCH[item]} 0')
    actuators = ET.SubElement(model, 'actuator')
    for name in ['radial','vertical']:
        ET.SubElement(actuators,'position',joint=name,kp='20000')
    for side, sign in [('left',1), ('right',-1)]:
        body = ET.SubElement(wrist,'body',name=side,pos=f"0.0817 {sign*.021} 0")
        ET.SubElement(body,'joint',name=side,type='slide',axis=f'0 {sign} 0',range='-.010 .019',damping='1')
        ET.SubElement(body,'inertial',pos='0.02 0 0',mass='.04',diaginertia='.00002 .00002 .00002')
        m = trimesh.load_mesh(meshes/f'gripper_{side}_palm.stl')
        for i,(lo,hi) in enumerate([(-24,8),(8,20),(20,36),(36,50),(50,66)]):
            section=m.slice_plane([lo,0,0],[1,0,0]).slice_plane([hi,0,0],[-1,0,0]).convex_hull
            name=f'{side}{i}'
            ET.SubElement(assets,'mesh',name=name,vertex=' '.join(map(str,section.vertices.flatten()/1000)))
            ET.SubElement(body,'geom',type='mesh',mesh=name,friction='.5 .002 .0001',condim='4')
        ET.SubElement(actuators,'position',joint=side,kp='500',forcerange='-1 1')
    body=ET.SubElement(world,'body',name='item',pos='0.300 0 .0001')
    ET.SubElement(body,'freejoint')
    mass=ITEMS[item][1]
    if item == 'can':
        ET.SubElement(body,'geom',type='cylinder',pos='0 0 .067',size='.0265 .067',mass=str(mass))
    elif item == 'carton':
        ET.SubElement(body,'geom',type='box',pos='0 0 .0475',size='.0275 .0275 .0475',mass=str(mass))
    else:
        # Convex frusta preserve the shoulder and narrow neck of the USD.
        volumes=[]
        for (r1,z1),(r2,z2) in zip(PROFILE, PROFILE[1:]):
            if z1==z2: continue
            theta=2*np.pi*np.arange(48)/48
            v=np.concatenate([np.column_stack((r*np.cos(theta),r*np.sin(theta),np.full(48,z))) for r,z in [(r1,z1),(r2,z2)]])/1000
            name=f'ring{z1}'
            ET.SubElement(assets,'mesh',name=name,vertex=' '.join(map(str,v.flatten())))
            volumes.append((name,trimesh.convex.convex_hull(v).volume))
        for name,vol in volumes:
            ET.SubElement(body,'geom',type='mesh',mesh=name,mass=str(mass*vol/sum(v for _,v in volumes)))
    for g in body.findall('geom'):
        g.set('friction',('.6' if item=='carton' else '.5')+' .002 .0001')
    if xml:
        return model
    return mj.MjModel.from_xml_string(ET.tostring(model,encoding='unicode'))


def run(item, meshes, out):
    m=contact_model(item,meshes); d=mj.MjData(m)
    z=ITEMS[item][0]; grip=np.array([.300,z])
    stages=[('ready',HOME,.4),('pre',grip+[0,.055],1.0),('approach',grip,1.2),
            ('close',grip,.65),('lift',grip+[0,.050],1.0),('return',HOME,2.8),('hold',HOME,1.0)]
    start=HOME;records=[];d.qpos[2:4]=.019
    for phase,end,seconds in stages:
        count=round(seconds/m.opt.timestep)
        for i in range(count):
            u=(i+1)/count;u=u*u*(3-2*u)
            r,h=start+(end-start)*u
            d.ctrl[:2]=[r-HOME[0],h-HOME[1]]
            d.ctrl[2:]=.019 if phase in ['ready','pre','approach'] else -.010
            mj.mj_step(m,d)
            touch=set()
            for c in d.contact:
                names=[mj.mj_id2name(m,mj.mjtObj.mjOBJ_BODY,m.geom_bodyid[g]) for g in c.geom]
                if 'item' in names: touch.update(names)
            pos=d.body('item').xpos.copy()
            records.append([phase,d.time,*arm_ik(*(HOME+d.qpos[:2]),PITCH[item]),*d.qpos[2:4],*pos,*d.body('item').xquat,
                                int('left' in touch),int('right' in touch),int('world' in touch)])
        start=end
    with (out/f'{item}.csv').open('w') as f:
        writer=csv.writer(f);writer.writerow('phase time q1 q2 q3 q4 left right item_x item_y item_z qw qx qy qz contact_left contact_right floor'.split());writer.writerows(records)
    held=[a for a in records if a[0] in ['return','hold']]
    result=all(a[-3:]==[1,1,0] for a in held) and max(np.linalg.norm(np.array(a[8:11])-held[-1][8:11]) for a in held if a[0]=='hold')<.003
    print(item,'PASS' if result else 'FAIL', 'final xyz',np.round(records[-1][8:11],4),'final contacts',records[-1][-3:], 'min carried base height',min(a[10] for a in held),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('meshes',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    assert all([run(item,args.meshes,args.output) for item in ITEMS])
