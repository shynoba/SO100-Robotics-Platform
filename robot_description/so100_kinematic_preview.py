#!/usr/bin/env python3
"""Visual-only ROS 2 trajectory preview. No hardware, physics, or collision checking."""
import math
import sys
import time

ACTIVE = ['base', 'shoulder', 'elbow', 'wrist', 'gripper']
PASSIVE = ['right_jaw_parallel', 'right_linkage', 'gripper_mirror', 'left_jaw_parallel', 'left_linkage']
HOME = tuple(map(math.radians, (0, -40, 55, -15, 18)))
# Deliberately narrow demonstration envelope, NOT calibrated or collision-qualified.
BOUNDS = tuple((math.radians(a), math.radians(b)) for a,b in [(-8,8),(-45,-35),(50,60),(-20,-10),(14,22)])
VMAX = math.radians(10)
AMAX = math.radians(30)
PREFIX = '/so100/sim/'

def validate(names, points, start):
    if len(names) != 5 or set(names) != set(ACTIVE):
        raise ValueError('Specify each of the five active joints exactly once')
    if not 1 <= len(points) <= 100:
        raise ValueError('Expected 1 to 100 points')
    order = [names.index(n) for n in ACTIVE]
    result = [(0.0, tuple(start))]
    for t, p in points:
        if not math.isfinite(t) or not result[-1][0] < t <= 120 or len(p) != 5:
            raise ValueError('Invalid point or non-increasing duration (max 120 s)')
        q = tuple(float(p[i]) for i in order)
        if any(not math.isfinite(x) or x < lo-1e-8 or x > hi+1e-8 for x,(lo,hi) in zip(q,BOUNDS)):
            raise ValueError('Outside narrow visual demonstration envelope')
        prev_t, prev_q = result[-1]
        dt = t - prev_t
        for x,y in zip(q,prev_q):
            d = abs(x-y)
            if 1.875*d/dt > VMAX or (10/math.sqrt(3))*d/dt**2 > AMAX:
                raise ValueError('Preview velocity/acceleration limit exceeded; increase duration')
        result.append((t,q))
    return result

def sample(points,t):
    if t >= points[-1][0]:
        return points[-1][1], (0.,)*5
    t = max(0., t)
    for (a,q0),(b,q1) in zip(points,points[1:]):
        if t <= b:
            u=(t-a)/(b-a)
            s=u**3*(10+u*(-15+6*u))
            ds=30*u*u*(1-u)**2/(b-a)
            return tuple(x+s*(y-x) for x,y in zip(q0,q1)), tuple(ds*(y-x) for x,y in zip(q0,q1))
    raise RuntimeError('No segment')

def expanded(q,v):
    return list(q)+[q[-1]-HOME[-1]]*5,list(v)+[v[-1]]*5

def self_test():
    target=list(HOME); target[0]=math.radians(6)
    p=validate(ACTIVE,[(2.,target)],HOME)
    assert sample(p,0)[0] == HOME
    assert sample(p,2)[0] == tuple(target)
    assert abs(sample(p,1)[0][0]-math.radians(3)) < 1e-12
    assert sample(p,0)[1] == (0.,)*5 and sample(p,2)[1] == (0.,)*5
    assert len(expanded(HOME,(0.,)*5)[0]) == 10
    for t,q in [(0.1,target),(2.,[1.,*HOME[1:]]),(2.,[float('nan'),*HOME[1:]])]:
        try: validate(ACTIVE,[(t,q)],HOME)
        except ValueError: pass
        else: raise AssertionError('Invalid trajectory accepted')
    print('Preview interpolation and validation checks passed (no ROS runtime test).')

def main():
    if '--self-test' in sys.argv:
        self_test(); return
    import rclpy
    from rclpy.node import Node
    from sensor_msgs.msg import JointState
    from trajectory_msgs.msg import JointTrajectory
    from std_msgs.msg import String
    rclpy.init()
    class Preview(Node):
        def __init__(self):
            super().__init__('so100_kinematic_preview')
            self.q=HOME; self.plan=None; self.t0=0.
            self.vis=self.create_publisher(JointState,PREFIX+'visual_joint_states',10)
            self.state=self.create_publisher(JointState,PREFIX+'joint_states',10)
            self.status=self.create_publisher(String,PREFIX+'trajectory_status',10)
            self.sub=self.create_subscription(JointTrajectory,PREFIX+'trajectory',self.command,10)
            self.timer=self.create_timer(.05,self.tick)
            self.get_logger().info('KINEMATIC PREVIEW ONLY. No hardware or collision checks. Waiting for trajectory.')
        def report(self,s):
            self.status.publish(String(data=s)); self.get_logger().info(s)
        def command(self,msg):
            try:
                if self.plan is not None: raise ValueError('Preview busy; wait for completion')
                if msg.header.stamp.sec or msg.header.stamp.nanosec: raise ValueError('Use zero header timestamp')
                points=[]
                for p in msg.points:
                    if p.velocities or p.accelerations or p.effort: raise ValueError('Only position waypoints supported')
                    if not 0 <= p.time_from_start.nanosec < 1000000000: raise ValueError('Invalid nanoseconds')
                    points.append((p.time_from_start.sec+p.time_from_start.nanosec*1e-9,p.positions))
                self.plan=validate(list(msg.joint_names),points,self.q)
            except (ValueError,TypeError,OverflowError) as e:
                self.report('Preview rejected: '+str(e)); return
            self.t0=time.monotonic(); self.report('Preview accepted')
        def tick(self):
            v=(0.,)*5
            if self.plan is not None:
                elapsed=time.monotonic()-self.t0
                self.q,v=sample(self.plan,elapsed)
                if elapsed>=self.plan[-1][0]:
                    self.plan=None; self.report('Preview completed (synthetic only)')
            stamp=self.get_clock().now().to_msg()
            for pub,names,q,dq in [(self.state,ACTIVE,list(self.q),list(v)),(self.vis,ACTIVE+PASSIVE,*expanded(self.q,v))]:
                m=JointState(); m.header.stamp=stamp; m.header.frame_id='base_link'; m.name=names; m.position=q; m.velocity=dq; m.effort=[]; pub.publish(m)
    node=Preview()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()

if __name__=='__main__': main()
