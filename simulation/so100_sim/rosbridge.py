"""WebSocket client for rosbridge. The ROS graph stays outside the simulator."""

import asyncio
import json
import math
import sys
import time
from collections import deque
from threading import Event, Lock, Thread

from websockets import connect
from websockets.exceptions import WebSocketException

from .control import JOINTS
from .trajectory import parse_trajectory

TRAJECTORY = '/so100/sim/trajectory'
JOINT_STATES = '/so100/sim/joint_states'
STATUS = '/so100/sim/trajectory_status'
TRACKING_ERROR = '/so100/sim/tracking_error_deg'
TIMING = '/so100/sim/timing'
TRAJECTORY_TYPE = 'trajectory_msgs/msg/JointTrajectory'
FLOAT_ARRAY = 'std_msgs/msg/Float64MultiArray'


class RosBridge:
    def __init__(self, url):
        self.url = url
        self._stop = Event()
        self._lock = Lock()
        self._latest_trajectory = None
        self._sample = None
        self._thread = Thread(target=self._run, name='rosbridge', daemon=True)

    def start(self):
        self._thread.start()
        return self

    def close(self):
        self._stop.set()
        self._thread.join(timeout=4)

    def take_trajectory(self):
        with self._lock:
            trajectory = self._latest_trajectory
            self._latest_trajectory = None
        return trajectory

    def update(self, position_deg, velocity_deg_s, effort_nm, error_deg, monitor):
        sec, nanosec = divmod(time.time_ns(), 1_000_000_000)
        message = {
            'header': {'stamp': {'sec': sec, 'nanosec': nanosec}, 'frame_id': ''},
            'name': list(JOINTS),
            'position': [math.radians(q) for q in position_deg],
            'velocity': [math.radians(v) for v in velocity_deg_s],
            'effort': list(map(float, effort_nm)),
        }
        timing = (monitor.planned_s, monitor.elapsed_s, monitor.last_completed_s)
        with self._lock:
            self._sample = (message, list(map(float, error_deg)), timing)

    async def _exchange(self, websocket):
        for topic, message_type in (
            (JOINT_STATES, 'sensor_msgs/msg/JointState'),
            (STATUS, 'std_msgs/msg/String'),
            (TRACKING_ERROR, FLOAT_ARRAY),
            (TIMING, FLOAT_ARRAY),
        ):
            await websocket.send(json.dumps({'op': 'advertise', 'topic': topic, 'type': message_type}))
        await websocket.send(json.dumps({
            'op': 'subscribe', 'topic': TRAJECTORY, 'type': TRAJECTORY_TYPE, 'queue_length': 1,
        }))
        last_sent = None
        sent_at = deque(maxlen=11)
        while not self._stop.is_set():
            with self._lock:
                sample = self._sample
            if sample is not None and sample is not last_sent:
                state, error, (planned, elapsed, last_completed) = sample
                sent_at.append(time.monotonic())
                frequency = (len(sent_at) - 1) / (sent_at[-1] - sent_at[0]) if len(sent_at) > 1 else 0.0
                timing = [planned, elapsed, frequency]
                if last_completed is not None:
                    timing.append(last_completed)
                for topic, body in ((JOINT_STATES, state), (TRACKING_ERROR, {'data': error}),
                                    (TIMING, {'data': timing})):
                    await websocket.send(json.dumps({'op': 'publish', 'topic': topic, 'msg': body}, allow_nan=False))
                last_sent = sample
            try:
                incoming = await asyncio.wait_for(websocket.recv(), timeout=0.05)
            except TimeoutError:
                continue
            try:
                message = json.loads(incoming)
            except (ValueError, UnicodeError):
                continue
            if (not isinstance(message, dict) or message.get('op') != 'publish'
                    or message.get('topic') != TRAJECTORY):
                continue
            try:
                trajectory = parse_trajectory(message.get('msg'))
            except ValueError as error:
                status = f'Trajectoire rejetée : {error}'
            else:
                with self._lock:
                    self._latest_trajectory = trajectory
                status = f'Trajectoire reçue : {len(trajectory.times)} point(s)'
            await websocket.send(json.dumps({'op': 'publish', 'topic': STATUS, 'msg': {'data': status}}))

    async def _connect(self):
        reported_wait = False
        while not self._stop.is_set():
            try:
                async with connect(self.url, open_timeout=2, close_timeout=1, max_size=262_144) as websocket:
                    print('ROS 2 : connexion rosbridge établie.', flush=True)
                    reported_wait = False
                    await self._exchange(websocket)
            except (OSError, WebSocketException, TimeoutError) as error:
                if not reported_wait and not self._stop.is_set():
                    print(f'ROS 2 : attente de rosbridge ({error}).', file=sys.stderr, flush=True)
                    reported_wait = True
            if not self._stop.is_set():
                await asyncio.sleep(0.5)

    def _run(self):
        asyncio.run(self._connect())
