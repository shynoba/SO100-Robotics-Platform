#!/usr/bin/env python3
"""Independent numerical check of local-body and full-tree FK; no collision/dynamics checks."""
import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from visual_joint_states import expanded, ACTIVE

def vec(s): return np.array([float(i) for i in s.split()])
def transform(p,R):
    T=np.eye(4); T[:3,:3]=R; T[:3,3]=p; return T

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path('simulation/models/so100_cad.xml'))
    p.add_argument('--urdf',type=Path,default=Path('robot_description/so100.urdf'))
    args=p.parse_args(); mj=ET.parse(args.source).getroot(); ur=ET.parse(args.urdf).getroot()
    joints={j.get('name'):j for j in mj.findall('.//body/joint')}
    ranges=np.deg2rad([vec(joints[n].get('range')) for n in ACTIVE])
    refs={n:math.radians(float(j.get('ref','0'))) for n,j in joints.items()}
    ujs=ur.findall('joint'); assert len(ujs)==10
    assert len(ur.findall('link'))==11
    assert len(ur.findall('.//visual'))==32
    assets={m.get('name'):m.get('file') for m in mj.findall('./asset/mesh')}
    assert len(assets)==32
    for f in assets.values(): assert (args.source.parent/f).is_file(), f
    all_visuals=[v.find('geometry/mesh').get('filename') for v in ur.findall('.//visual')]
    assert {Path(f).name for f in all_visuals}=={Path(f).name for f in assets.values()}
    rng=np.random.default_rng(42)
    poses=[np.array([refs[n] for n in ACTIVE]),np.zeros(5)] + [rng.uniform(ranges[:,0],ranges[:,1]) for _ in range(500)]
    max_p=max_r=0.
    for q in poses:
        qm=dict(zip(ACTIVE,q))
        # Compute MJCF passive values from its equality constraints independently.
        for eq in mj.findall('./equality/joint'):
            a,b=eq.get('joint1'),eq.get('joint2'); qm[a]=refs[a]+np.polynomial.polynomial.polyval(qm[b]-refs[b],vec(eq.get('polycoef')))
        names,values=expanded(ACTIVE,q); qp=dict(zip(names,values)); assert all(abs(qm[n]-qp[n])<1e-12 for n in qm)
        source={'base_link':np.eye(4)}; target={'base_link':np.eye(4)}
        def walk(b,parent):
            j=b.find('joint'); n=j.get('name'); axis=vec(j.get('axis')); axis/=np.linalg.norm(axis)
            source[b.get('name')]=source[parent]@transform(vec(b.get('pos')),Rotation.from_rotvec(axis*(qm[n]-refs[n])).as_matrix())
            for c in b.findall('body'): walk(c,b.get('name'))
        for b in mj.findall('./worldbody/body'): walk(b,'base_link')
        for j in ujs:
            n=j.get('name'); origin=j.find('origin'); mimic=j.find('mimic'); angle=qp[n]
            if mimic is not None:
                v=qp[mimic.get('joint')]*float(mimic.get('multiplier'))+float(mimic.get('offset'))
                assert abs(v-angle)<1e-12
            R=Rotation.from_euler('xyz',vec(origin.get('rpy'))).as_matrix()
            axis=vec(j.find('axis').get('xyz')); axis/=np.linalg.norm(axis)
            target[j.find('child').get('link')]=target[j.find('parent').get('link')]@transform(vec(origin.get('xyz')),R@Rotation.from_rotvec(axis*angle).as_matrix())
        for n in source:
            max_p=max(max_p,float(np.linalg.norm(source[n][:3,3]-target[n][:3,3])))
            max_r=max(max_r,float(Rotation.from_matrix(source[n][:3,:3].T@target[n][:3,:3]).magnitude()))
    assert max_p<1e-10 and max_r<1e-10
    print(f'PASS: {len(poses)} poses x {len(source)} links; maximum position error {max_p:.3e} m, orientation error {max_r:.3e} rad')
    print('PASS: 32 mesh references, 10 joint names, 5 passive couplings. No physical or collision validation.')
if __name__=='__main__': main()
