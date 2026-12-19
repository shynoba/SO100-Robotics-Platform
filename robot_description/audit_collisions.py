#!/usr/bin/env python3
"""Offline triangle-surface intersection audit. Diagnostic only; never authorizes motion."""
import argparse
import itertools
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
import vtk
from visual_joint_states import expanded,ACTIVE

def vec(s): return np.array([float(i) for i in s.split()])
def matrix(R,p):
    m=np.eye(4); m[:3,:3]=R; m[:3,3]=p; return m
def vtkmatrix(m):
    v=vtk.vtkMatrix4x4()
    for i,j in itertools.product(range(4),repeat=2): v.SetElement(i,j,float(m[i,j]))
    return v

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--urdf',type=Path,default=Path('robot_description/so100.urdf'))
    p.add_argument('--meshes',type=Path,default=Path('simulation/models/cad_meshes'))
    p.add_argument('--pose',type=float,nargs=5,default=[0,-40,55,-15,18],metavar=('BASE','SHOULDER','ELBOW','WRIST','GRIPPER'),help='degrees, visualization convention')
    p.add_argument('--pair',nargs=2,metavar=('LINK_A','LINK_B'),help='Check only one pair of links')
    a=p.parse_args(); ur=ET.parse(a.urdf).getroot()
    q=dict(zip(*expanded(ACTIVE,np.deg2rad(a.pose))))
    transforms={'base_link':np.eye(4)}; adjacent=set(); meshes={}; bounds={}
    for j in ur.findall('joint'):
        origin=j.find('origin'); name=j.get('name'); parent=j.find('parent').get('link'); child=j.find('child').get('link')
        lim=j.find('limit')
        if q[name]<float(lim.get('lower'))-1e-10 or q[name]>float(lim.get('upper'))+1e-10: print(f'OUTSIDE PROVISIONAL LIMITS: {name}')
        axis=vec(j.find('axis').get('xyz')); axis/=np.linalg.norm(axis)
        R=Rotation.from_euler('xyz',vec(origin.get('rpy'))).as_matrix()@Rotation.from_rotvec(axis*q[name]).as_matrix()
        transforms[child]=transforms[parent]@matrix(R,vec(origin.get('xyz')))
        adjacent.add(frozenset((parent,child)))
    for link in ur.findall('link'):
        name=link.get('name'); app=vtk.vtkAppendPolyData()
        for v in link.findall('visual'):
            mesh=v.find('geometry/mesh'); f=a.meshes/Path(mesh.get('filename')).name
            if not f.is_file(): raise FileNotFoundError(f)
            if not np.allclose(vec(mesh.get('scale')),1) or not np.allclose(vec(v.find('origin').get('xyz')),0) or not np.allclose(vec(v.find('origin').get('rpy')),0): raise ValueError('Non-identity mesh transform not supported in this audit')
            rd=vtk.vtkSTLReader(); rd.SetFileName(str(f)); rd.Update(); app.AddInputData(rd.GetOutput())
        app.Update(); mesh=vtk.vtkPolyData(); mesh.DeepCopy(app.GetOutput()); meshes[name]=mesh
        b=mesh.GetBounds(); corners=np.array(list(itertools.product(b[:2],b[2:4],b[4:6])))
        T=transforms[name]; world=corners@T[:3,:3].T+T[:3,3]; bounds[name]=(world.min(axis=0),world.max(axis=0))
    print('Pose (deg):',a.pose,flush=True)
    if a.pair and (len(set(a.pair))!=2 or not all(n in meshes for n in a.pair)): p.error('Unknown or repeated link in --pair')
    tested=0; hits=0
    for n,m in itertools.combinations(meshes,2):
        if a.pair and set(a.pair)!={n,m}: continue
        lo,hi=bounds[n]; lo2,hi2=bounds[m]
        if np.any(hi<lo2) or np.any(hi2<lo): continue
        tested+=1; c=vtk.vtkCollisionDetectionFilter(); c.SetInputData(0,meshes[n]); c.SetInputData(1,meshes[m]); c.SetMatrix(0,vtkmatrix(transforms[n])); c.SetMatrix(1,vtkmatrix(transforms[m])); c.SetCollisionModeToFirstContact(); c.SetBoxTolerance(0.0); c.SetCellTolerance(0.0); c.SetNumberOfCellsPerNode(32); c.GenerateScalarsOff(); c.Update()
        if c.GetNumberOfContacts()>0:
            hits+=1; kind='adjacent: check intended mating' if frozenset((n,m)) in adjacent else 'non-adjacent: review contact'
            print(f'INTERSECTION: {n} <-> {m} ({kind})',flush=True)
    print(f'{tested} bounding-box candidates checked; {hits} triangle-contact pairs. No verdict on safety. Surface checks can miss fully contained objects and do not check clearance or continuous trajectories.')
if __name__=='__main__': main()
