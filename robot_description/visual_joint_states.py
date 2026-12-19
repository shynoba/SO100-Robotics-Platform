#!/usr/bin/env python3
"""Read-only simulation state adapter or standalone visualization demo. Never publishes commands."""
import argparse
import math
import time

ACTIVE = ['base','shoulder','elbow','wrist','gripper']
PASSIVE = ['right_jaw_parallel','right_linkage','gripper_mirror','left_jaw_parallel','left_linkage']
OFFSET = math.radians(18)
OUTPUT = '/so100/sim/visual_joint_states'
INPUT = '/so100/sim/joint_states'

def expanded(names, positions):
    if len(names)!=len(positions) or len(set(names))!=len(names): raise ValueError('Malformed JointState')
    q=dict(zip(names,positions))
    vals=[float(q[n]) for n in ACTIVE]
    if not all(math.isfinite(x) for x in vals): raise ValueError('Non-finite position')
    return ACTIVE+PASSIVE, vals+[vals[-1]-OFFSET]*len(PASSIVE)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Publish synthetic poses only; no MuJoCo or hardware needed')
    args, ros_args=parser.parse_known_args()
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState
    rclpy.init(args=ros_args)
    class Adapter(Node):
        def __init__(self):
            super().__init__('so100_visual_joint_states')
            self.publisher=self.create_publisher(JointState,OUTPUT,10)
            if args.demo:
                self.t0=time.monotonic(); self.timer=self.create_timer(.05,self.demo)
            else:
                self.sub=self.create_subscription(JointState,INPUT,self.relay,qos_profile_sensor_data)
            self.get_logger().info(f'Visualization only: {OUTPUT}, mode={"synthetic demo" if args.demo else "relay"}')
        def publish_pose(self,names,positions,stamp):
            try: names,positions=expanded(names,positions)
            except (KeyError,ValueError,TypeError) as e:
                self.get_logger().warn(f'Invalid input joint state: {e}',throttle_duration_sec=2.0); return
            msg=JointState(); msg.header.stamp=stamp; msg.header.frame_id='base_link'; msg.name=names; msg.position=positions
            self.publisher.publish(msg)
        def relay(self,msg):
            self.publish_pose(msg.name,msg.position,msg.header.stamp)
        def demo(self):
            # CAD reference pose, small synthetic rotation of base and opening of gripper.
            t=time.monotonic()-self.t0
            q=[8*math.sin(t/3),-40,55,-15,18+4*math.sin(t/3)]
            self.publish_pose(ACTIVE,list(map(math.radians,q)),self.get_clock().now().to_msg())
    node=Adapter()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
if __name__=='__main__': main()
