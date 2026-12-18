"""MuJoCo simulation: no serial port, no hardware output."""
import argparse, csv, math, time
from pathlib import Path
from contextlib import nullcontext
from urllib.parse import urlparse
from xml.etree import ElementTree
from .control import JOINTS, HOME, advance, demo, CommandBuffer
from .bridge import Bridge
from .rosbridge import RosBridge
from .monitor import MotionMonitor

MODEL_DIR = Path(__file__).resolve().parents[1] / 'models'
MODELS = {'cad': MODEL_DIR / 'so100_cad.xml', 'primitive': MODEL_DIR / 'so100.xml'}


def missing_cad_meshes():
    model = ElementTree.parse(MODELS['cad'])
    return [mesh.attrib['file'] for mesh in model.findall('./asset/mesh')
            if not (MODEL_DIR / mesh.attrib['file']).is_file()]

def run(args):
    import mujoco as mj
    import numpy as np
    model=mj.MjModel.from_xml_path(str(MODELS[args.model])); data=mj.MjData(model)
    joints=[model.joint(j).id for j in JOINTS]; qidx=model.jnt_qposadr[joints]; vidx=model.jnt_dofadr[joints]
    act=[model.actuator(j).id for j in JOINTS]
    data.qpos[qidx]=np.deg2rad(HOME)
    mirror_idx = model.jnt_qposadr[model.joint('gripper_mirror').id]
    data.qpos[mirror_idx] += data.qpos[qidx[-1]] - model.qpos0[qidx[-1]]
    data.ctrl[act]=np.deg2rad(HOME); mj.mj_forward(model,data)
    cmd=CommandBuffer(); ref=HOME
    bridge=None; ros=None; csvfile=None; writer=None
    trajectory = None
    monitor = MotionMonitor()
    try:
        if args.rosbridge:
            ros = RosBridge(args.rosbridge).start()
        elif not args.no_bridge:
            bridge=Bridge(cmd,args.port).start(); print(f'Foxglove: ws://127.0.0.1:{bridge.port}',flush=True)
        if args.csv:
            path=Path(args.csv); path.parent.mkdir(parents=True,exist_ok=True); csvfile=path.open('x',newline='')
        if args.headless: context=nullcontext(None)
        else:
            import mujoco.viewer
            context=mujoco.viewer.launch_passive(model,data,show_left_ui=False,show_right_ui=False)
        with context as viewer:
            if viewer:
                if args.model == 'cad':
                    viewer.cam.lookat[:] = [0, -.06, .13]
                    viewer.cam.distance = .60
                    viewer.cam.azimuth = 145
                    viewer.cam.elevation = -22
                else:
                    viewer.cam.lookat[:]=[.13,0,.18]; viewer.cam.distance=.72; viewer.cam.azimuth=125; viewer.cam.elevation=-22
            print('SIMULATION ONLY. Ctrl-C or close the viewer to exit.',flush=True)
            start=time.monotonic(); last_pub=-1.; next_frame=0.; dt=model.opt.timestep
            while (viewer is None or viewer.is_running()) and (args.seconds is None or data.time<args.seconds):
                if ros:
                    incoming = ros.take_trajectory()
                    if incoming is not None:
                        trajectory = incoming
                        trajectory_start = data.time
                        trajectory_origin = ref
                        monitor.start(time.monotonic(), trajectory.times[-1])
                    target, mode = HOME, 'ros_idle'
                    if trajectory is not None:
                        elapsed = data.time - trajectory_start
                        target = trajectory.target(elapsed, trajectory_origin)
                        mode = 'ros_trajectory' if elapsed < trajectory.times[-1] else 'ros_hold'
                else:
                    target,seq=cmd.snapshot(); mode='demo' if args.demo and seq==0 else 'manual'
                    if mode=='demo': target=demo(data.time)
                ref=advance(ref,target,dt)
                lock=viewer.lock() if viewer else nullcontext()
                with lock:
                    data.ctrl[act]=np.deg2rad(ref); mj.mj_step(model,data)
                    if not np.all(np.isfinite(data.qpos)): raise RuntimeError('nonfinite model state')
                    if data.time-last_pub>=.05-1e-8:
                        measured=np.rad2deg(data.qpos[qidx]); vel=np.rad2deg(data.qvel[vidx]); xyz=data.site('tool_center').xpos.copy()
                        state={'sim_time_s':float(data.time),'mode':mode}
                        for i,j in enumerate(JOINTS):
                            for k,v in [('target_deg',target[i]),('reference_deg',ref[i]),('position_deg',measured[i]),('velocity_deg_s',vel[i]),('error_deg',ref[i]-measured[i])]: state[f'{j}_{k}']=float(v)
                        state.update({f'tool_{a}_m':float(v) for a,v in zip('xyz',xyz)})
                        if bridge: bridge.update(state)
                        if ros:
                            if trajectory is not None:
                                monitor.observe(time.monotonic(), mode == 'ros_hold',
                                                measured - trajectory.positions_deg[-1], vel)
                            ros.update(measured, vel, data.qfrc_actuator[vidx], np.array(ref) - measured, monitor)
                        if csvfile:
                            if writer is None: writer=csv.DictWriter(csvfile,fieldnames=list(state)); writer.writeheader()
                            writer.writerow(state)
                        last_pub=data.time
                if viewer and data.time>=next_frame:
                    viewer.sync(); next_frame+=1/60
                if not args.fast:
                    remaining=start+data.time-time.monotonic()
                    if remaining>0: time.sleep(remaining)
            print(f'Completed {data.time:.2f} simulated seconds.')
    finally:
        if csvfile: csvfile.close()
        if bridge: bridge.close()
        if ros: ros.close()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--demo',action='store_true'); p.add_argument('--headless',action='store_true'); p.add_argument('--seconds',type=float); p.add_argument('--fast',action='store_true'); p.add_argument('--no-bridge',action='store_true'); p.add_argument('--port',type=int,default=8765); p.add_argument('--csv')
    p.add_argument('--model', choices=MODELS, help='robot geometry (default: CAD when its meshes are installed)')
    p.add_argument('--rosbridge', metavar='URL', help='receive ROS 2 trajectories via rosbridge WebSocket')
    a=p.parse_args()
    if a.model != 'primitive':
        missing = missing_cad_meshes()
        if a.model == 'cad' and missing:
            p.error(f'{len(missing)} CAD meshes missing under {MODEL_DIR / "cad_meshes"}')
        if a.model is None:
            a.model = 'primitive' if missing else 'cad'
            if missing:
                print('Maillages CAO absents : modèle simplifié chargé.', flush=True)
    if a.seconds is not None and (not math.isfinite(a.seconds) or a.seconds<=0): p.error('--seconds must be positive and finite')
    if a.fast and not a.headless: p.error('--fast requires --headless')
    if a.headless and a.seconds is None: p.error('--headless requires --seconds')
    if a.rosbridge:
        try:
            endpoint = urlparse(a.rosbridge)
            endpoint.port
        except ValueError:
            p.error('--rosbridge requires a valid ws:// or wss:// URL')
        if endpoint.scheme not in ('ws', 'wss') or not endpoint.hostname:
            p.error('--rosbridge requires a valid ws:// or wss:// URL')
        if a.fast or a.demo:
            p.error('--rosbridge runs in realtime and waits for a ROS 2 command')
    try: run(a)
    except KeyboardInterrupt: pass

if __name__=='__main__': main()
