#!/usr/bin/env python3
"""Convert the specific SO100 CAD MJCF to a visualization URDF (no hardware authorization)."""
import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET

SPEED_DEG_S = dict(base=55, shoulder=45, elbow=45, wrist=55, gripper=30) # provisional simulation values
EFFORT = dict(base=2, shoulder=2, elbow=2, wrist=2, gripper=.3) # MJCF simulation actuator limits, not ratings

def numbers(value): return [float(x) for x in value.split()]
def fmt(values): return ' '.join(f'{v:.15g}' for v in values)
def normalized(v):
    n=math.sqrt(sum(x*x for x in v)); return [x/n for x in v]
def axis_rpy(axis, angle):
    x,y,z=normalized(axis); c,s=math.cos(angle),math.sin(angle); t=1-c
    # R = Rz(yaw) Ry(pitch) Rx(roll)
    r00=c+x*x*t; r10=y*x*t+z*s; r20=z*x*t-y*s
    r21=z*y*t+x*s; r22=c+z*z*t
    if abs(r20) >= 1-1e-12: raise ValueError('Euler singularity: handle explicitly')
    return [math.atan2(r21,r22), math.asin(-r20), math.atan2(r10,r00)]

def convert(source, output, local_assets=False, collision_meshes=False):
    model=ET.parse(source).getroot()
    if model.find('compiler').get('angle')!='degree': raise ValueError('Expected CAD model with degree angles')
    assets={m.get('name'):m for m in model.findall('./asset/mesh')}
    joints={j.get('name'):j for j in model.findall('.//body/joint')}
    refs={name:math.radians(float(j.get('ref','0'))) for name,j in joints.items()}
    mimics={}
    for eq in model.findall('./equality/joint'):
        a,b=eq.get('joint1'),eq.get('joint2'); c,k,*rest=numbers(eq.get('polycoef'))
        if any(rest) or b not in SPEED_DEG_S: raise ValueError('Nonlinear/unsupported coupling')
        mimics[a]=(b,k,refs[a]+c-k*refs[b])
    robot=ET.Element('robot',name='so100_horizontal_gripper')
    robot.append(ET.Comment('Visualization model. All limits and collision meshes are provisional; NOT approved for hardware control.'))
    def add_visuals(node,link):
        for g in node.findall('geom'):
            if g.get('mesh') is None: continue # floor
            if any(k in g.attrib for k in ('quat','axisangle','euler','xyaxes','zaxis')): raise ValueError('Unexpected geom rotation')
            m=assets[g.get('mesh')]; path=source.parent / m.get('file')
            if not path.is_file(): raise FileNotFoundError(path)
            if any(k in m.attrib for k in ('refpos','refquat')): raise ValueError('Unexpected mesh reference transform')
            uri=path.resolve().as_uri() if local_assets else 'package://so100_description/'+m.get('file')
            for tag in ('visual','collision') if collision_meshes else ('visual',):
                shape=ET.SubElement(link,tag,name=g.get('name'))
                ET.SubElement(shape,'origin',xyz=g.get('pos','0 0 0'),rpy='0 0 0')
                geom=ET.SubElement(shape,'geometry')
                ET.SubElement(geom,'mesh',filename=uri,scale=m.get('scale','1 1 1'))
                if tag=='visual':
                    mat=ET.SubElement(shape,'material',name=g.get('name')+'_material')
                    ET.SubElement(mat,'color',rgba=g.get('rgba','0.12 0.34 0.75 1'))
    def add_body(body,parent):
        if any(k in body.attrib for k in ('quat','axisangle','euler','xyaxes','zaxis')): raise ValueError('Unexpected body rotation')
        jointlist=body.findall('joint')
        if len(jointlist)!=1: raise ValueError('Expected exactly one joint per moving body')
        j=jointlist[0]; name=j.get('name'); child=body.get('name')
        if j.get('type','hinge')!='hinge' or any(numbers(j.get('pos','0 0 0'))): raise ValueError('Unexpected joint type or off-origin axis')
        link=ET.SubElement(robot,'link',name=child)
        inertia=body.find('inertial')
        if inertia is not None:
            inert=ET.SubElement(link,'inertial'); ET.SubElement(inert,'origin',xyz=inertia.get('pos'),rpy='0 0 0')
            ET.SubElement(inert,'mass',value=inertia.get('mass'))
            ET.SubElement(inert,'inertia',dict(zip(('ixx','iyy','izz','ixy','ixz','iyz'),inertia.get('fullinertia').split())))
        add_visuals(body,link)
        axis=normalized(numbers(j.get('axis')))
        uj=ET.SubElement(robot,'joint',name=name,type='revolute')
        ET.SubElement(uj,'parent',link=parent); ET.SubElement(uj,'child',link=child)
        # MJCF pose is at q=ref; URDF origin is at q=0.
        ET.SubElement(uj,'origin',xyz=body.get('pos','0 0 0'),rpy=fmt(axis_rpy(axis,-refs[name])))
        ET.SubElement(uj,'axis',xyz=fmt(axis))
        if name in mimics:
            target,k,offset=mimics[name]
            lo,hi=sorted(k*math.radians(x)+offset for x in numbers(joints[target].get('range')))
            speed=abs(k)*math.radians(SPEED_DEG_S[target]); effort=EFFORT[target]
            ET.SubElement(uj,'mimic',joint=target,multiplier=f'{k:.15g}',offset=f'{offset:.15g}')
        else:
            lo,hi=map(math.radians,numbers(j.get('range'))); speed=math.radians(SPEED_DEG_S[name]); effort=EFFORT[name]
        ET.SubElement(uj,'limit',lower=f'{lo:.15g}',upper=f'{hi:.15g}',velocity=f'{speed:.15g}',effort=f'{effort:.15g}')
        for b in body.findall('body'): add_body(b,child)
    world=model.find('worldbody'); root=ET.SubElement(robot,'link',name='base_link'); add_visuals(world,root)
    for body in world.findall('body'): add_body(body,'base_link')
    ET.indent(robot,space='  '); output.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(robot).write(output,encoding='utf-8',xml_declaration=True)
    print(f'{output}: {len(robot.findall("link"))} links, {len(robot.findall("joint"))} joints, {len(robot.findall(".//visual"))} visuals, {len(robot.findall(".//collision"))} collision candidates')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('simulation/models/so100_cad.xml'))
    parser.add_argument('--output',type=Path,default=Path('robot_description/so100.local.urdf'))
    parser.add_argument('--local-assets',action='store_true',help='Use absolute local file URIs for Foxglove Desktop')
    parser.add_argument('--collision-meshes',action='store_true',help='Duplicate dense visual meshes as unqualified collision candidates; offline study only')
    a=parser.parse_args(); convert(a.source.resolve(),a.output.resolve(),a.local_assets,a.collision_meshes)
