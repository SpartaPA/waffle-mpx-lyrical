"""Tutor validation: dock alongside the seeded object, close by friction and return."""
import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation
from grasp_trials import ITEMS, PITCH, arm_ik, contact_model

NAMES={'can_slim':'can','pet_bottle':'bottle','paper_pack':'carton'}
DIMS={'can':.134,'bottle':.210,'carton':.095}
HEADER='phase time q1 q2 q3 q4 left right item_x item_y item_z qw qx qy qz contact_left contact_right floor'.split()


def robot_model(item, urdf, position, quat):
    root=ET.parse(urdf)
    meshroot=urdf.parent/'meshes/open_manipulator_x'
    scene=contact_model(item,meshroot,xml=True)
    scene.find('option').set('timestep','.001')
    world=scene.find('worldbody')
    old=world.find("body[@name='carriage']")
    jaws=list(old.find("body[@name='wrist']").findall('body'))
    world.remove(old)
    acts=scene.find('actuator')
    for a in list(acts)[:2]:acts.remove(a)
    parent=ET.SubElement(world,'body',name='arm_base',pos='0 .012 .101',euler='0 0 -1.57079632679')
    limits=[]
    for i in range(1,5):
        j=root.find(f"joint[@name='joint{i}']")
        child=j.find('child').get('link')
        parent=ET.SubElement(parent,'body',name=child,pos=j.find('origin').get('xyz'))
        lim=j.find('limit')
        limits.append([float(lim.get('lower')),float(lim.get('upper'))])
        ET.SubElement(parent,'joint',name=f'j{i}',axis=j.find('axis').get('xyz'),range=' '.join(map(str,limits[-1])),damping='.10',armature='.005')
        link=root.find(f"link[@name='{child}']")
        I=link.find('inertial')
        ET.SubElement(parent,'inertial',pos=I.find('origin').get('xyz'),mass=I.find('mass').get('value'),
                      fullinertia=' '.join(I.find('inertia').get(k) for k in ['ixx','iyy','izz','ixy','ixz','iyz']))
        ET.SubElement(acts,'motor',joint=f'j{i}',ctrlrange='-1 1')
    # Fixed accessory masses. The camera casing uses a box inertia approximation.
    for child in ['wrist_bracket','camera_bottom_screw_frame','camera_link']:
        joint=next(j for j in root.findall('joint') if j.find('child').get('link')==child)
        o=joint.find('origin')
        if o is None: o={}
        parent=ET.SubElement(parent,'body',name=child,pos=o.get('xyz','0 0 0'),euler=o.get('rpy','0 0 0'))
        I=root.find(f"link[@name='{child}']/inertial")
        if I is not None:
            if child=='camera_link':
                ET.SubElement(parent,'inertial',mass=I.find('mass').get('value'),pos='0 0 0',diaginertia='.000055 .000008 .000055')
            else:
                ET.SubElement(parent,'inertial',mass=I.find('mass').get('value'),pos=I.find('origin').get('xyz'),
                              fullinertia=' '.join(I.find('inertia').get(k) for k in ['ixx','iyy','izz','ixy','ixz','iyz']))
    wrist=world.find(".//body[@name='link5']")
    for jaw in jaws:
        jaw.find('inertial').attrib.update(mass='.001',pos='0 0 0',diaginertia='.000001 .000001 .000001')
        wrist.append(jaw)
    # Place robot before the free item to keep joint addresses deterministic.
    obj=world.find("body[@name='item']");world.remove(obj);world.append(obj)
    obj.set('pos',' '.join(map(str,position)));obj.set('quat',' '.join(map(str,quat)))
    ET.SubElement(wrist,'site',name='tcp',pos='.126 0 0')
    return mj.MjModel.from_xml_string(ET.tostring(scene,encoding='unicode')), np.array(limits)


def run(record,urdf,out):
    name=NAMES[record['item']];lying=record['pose']=='lying'
    angle=np.deg2rad(record['yaw_deg'])
    # Dock with radial approach along the object's heading; the JSON pose stays fixed.
    cap_grasp = lying and name == 'bottle'
    heading = angle + (np.pi if cap_grasp else 0.)
    grip_r = .288 if lying else .300
    # The lying bottle is grasped at the 30 mm cap, 198 mm along its length.
    along = {'can':.067, 'carton':.0475, 'bottle':.198}[name] if lying else 0.
    grip_z = ({'can':.037, 'carton':.047, 'bottle':.041}[name] if lying
              else {'can':.065, 'bottle':.160, 'carton':.075}[name])
    pitch = .72 if lying else (.35 if name=='carton' else PITCH[name])
    xy = np.array([grip_r-along*np.cos(angle-heading), -along*np.sin(angle-heading)])
    world_origin = np.array([record['x_m'],record['y_m']])-Rotation.from_euler('z',heading).apply([*xy,0])[:2]
    rotation = Rotation.from_euler('z',angle-heading)*Rotation.from_euler('y',record['pitch_deg'],degrees=True)
    m,limits = robot_model(name,urdf,[*xy,record['z_m']],rotation.as_quat()[[3,0,1,2]])
    d=mj.MjData(m)
    home=np.array([.300,.256,.20] if cap_grasp else [.295,.215,PITCH[name]])
    grip=np.array([grip_r,grip_z,pitch])
    lift=np.array([.300,.238,.26]) if cap_grasp else grip+[0,.050,0]
    stages=[('ready',home,.4),('pre',grip+[0,.055,0],1.4),('approach',grip,1.4),
            ('close',grip,.8),('lift',lift,3.0 if cap_grasp else 1.3)]
    if cap_grasp:
        stages.append(('settle',lift,1.0))
    stages.extend([('return',home,3.6 if cap_grasp else 2.8),('hold',home,1.0)])
    # Interpolate joint targets between IK waypoints to stay in the joint-limit box.
    previous=np.array(arm_ik(*home));d.qpos[:4]=previous;d.qpos[4:6]=.019
    mj.mj_forward(m,d);start_tcp=d.site('tcp').xpos.copy()
    log=[];phase_ends={}; collisions=set(); close_section=[]
    for phase,end,sec in stages:
        target=np.array(arm_ik(*end));count=round(sec/m.opt.timestep)
        if np.any(target<limits[:,0]) or np.any(target>limits[:,1]):collisions.add('target limit '+phase)
        for i in range(count):
            u=(i+1)/count;q=previous+(target-previous)*u*u*(3-2*u)
            dq=(target-previous)*6*u*(1-u)/sec
            d.ctrl[2:]=np.clip(85*(q-d.qpos[:4])+2.5*(dq-d.qvel[:4])+d.qfrc_bias[:4],-1,1)
            d.ctrl[:2]=.019 if phase in ['ready','pre','approach'] else -.010
            mj.mj_step(m,d)
            contacts=set()
            for c in d.contact:
                pair={mj.mj_id2name(m,mj.mjtObj.mjOBJ_BODY,m.geom_bodyid[g]) for g in c.geom}
                if 'item' in pair:
                    contacts.update(pair)
                    if phase=='close' and i==count-1 and pair&{'left','right'}:
                        local=d.body('item').xmat.reshape(3,3).T@(c.pos-d.body('item').xpos)
                        close_section.append(round(float(local[2])*1000,2))
                if 'world' in pair and pair&{'left','right'}:collisions.add('finger-floor '+phase)
            log.append([phase,d.time,*d.qpos[:6],*d.body('item').xpos,*d.body('item').xquat,
                        int('left' in contacts),int('right' in contacts),int('world' in contacts)])
        previous=target;phase_ends[phase]=d.site('tcp').xpos.copy()
    with (out/f'{name}.csv').open('w') as f:
        w=csv.writer(f);w.writerow(HEADER);w.writerows(log)
    held=[r for r in log if r[0] in ['return','hold']]
    drift=max(np.linalg.norm(np.array(r[8:11])-held[-1][8:11]) for r in held if r[0]=='hold')
    tcp_error=np.linalg.norm(phase_ends['hold']-start_tcp)
    ok=not collisions and all(r[-3:]==[1,1,0] for r in held) and drift<.003 and tcp_error<.003 and any(r[-1] for r in log if r[0]=='ready')
    info=dict(item=name,pose=record['pose'],passed=bool(ok),seed_record=record,trial_origin_world_xy=world_origin.tolist(),
              trial_heading_rad=heading,joint_limits_or_floor=sorted(collisions),grip_contact_axial_mm=close_section,return_error_mm=round(tcp_error*1000,2),
              hold_drift_mm=round(drift*1000,2),final_contacts=log[-1][-3:],steps=len(log),
              carried_steps=sum(r[-3:]==[1,1,0] for r in held),return_and_hold_steps=len(held))
    print(name,record['pose'],info['passed'],info['return_error_mm'],info['hold_drift_mm'],info['final_contacts'],info['joint_limits_or_floor'],info['carried_steps'],flush=True)
    return info


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('round',type=Path);p.add_argument('urdf',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);round_data=json.loads(a.round.read_text())
    results=[run(r,a.urdf,a.out) for r in round_data['items']]
    (a.out/'results.json').write_text(json.dumps(results,indent=2))
    raise SystemExit(not all(r['passed'] for r in results))
