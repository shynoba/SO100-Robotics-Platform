"""Translate ROS joint trajectories into the simulator's degree-based contract."""

import math
from bisect import bisect_right
from dataclasses import dataclass

from .control import JOINTS, validate


@dataclass(frozen=True)
class Trajectory:
    times: tuple[float, ...]
    positions_deg: tuple[tuple[float, ...], ...]

    def target(self, elapsed, start):
        """Interpolate from the reference at receipt, then hold the last waypoint."""
        index = bisect_right(self.times, elapsed)
        if index == len(self.times):
            return self.positions_deg[-1]
        if index:
            time_before = self.times[index - 1]
            position_before = self.positions_deg[index - 1]
        else:
            time_before = 0.0
            position_before = start
        fraction = (elapsed - time_before) / (self.times[index] - time_before)
        return tuple(
            a + fraction * (b - a)
            for a, b in zip(position_before, self.positions_deg[index])
        )


def duration_seconds(value):
    if not isinstance(value, dict):
        raise ValueError('time_from_start must be a ROS duration')
    sec, ns = value.get('sec', 0), value.get('nanosec', 0)
    if (type(sec) is not int or type(ns) is not int
            or not 0 <= sec <= 2_147_483_647 or not 0 <= ns < 1_000_000_000):
        raise ValueError('invalid duration: expected nonnegative sec and nanosec')
    return sec + ns / 1e9


def parse_trajectory(message):
    if not isinstance(message, dict):
        raise ValueError('expected a JointTrajectory message')
    header = message.get('header', {})
    if not isinstance(header, dict) or duration_seconds(header.get('stamp', {})):
        raise ValueError('use a zero header stamp to start on receipt')

    names = message.get('joint_names')
    if (not isinstance(names, list) or len(names) != len(JOINTS)
            or any(not isinstance(name, str) or name not in JOINTS for name in names)
            or len(set(names)) != len(JOINTS)):
        raise ValueError(f'joint_names must include each of {JOINTS} exactly once')
    order = [names.index(name) for name in JOINTS]
    points = message.get('points')
    if not isinstance(points, list) or not 1 <= len(points) <= 256:
        raise ValueError('points must contain between 1 and 256 waypoints')

    times, positions = [], []
    for point in points:
        if not isinstance(point, dict):
            raise ValueError('each waypoint must be a JointTrajectoryPoint')
        if any(point.get(field) for field in ('velocities', 'accelerations', 'effort')):
            raise ValueError('send positions and time_from_start only')
        time_s = duration_seconds(point.get('time_from_start'))
        if times and time_s <= times[-1]:
            raise ValueError('waypoint times must be strictly increasing')
        radians = point.get('positions')
        if (not isinstance(radians, list) or len(radians) != len(JOINTS)
                or any(type(value) not in (int, float) for value in radians)):
            raise ValueError('positions must contain five angles in radians')
        try:
            ordered_deg = [math.degrees(radians[i]) for i in order]
        except OverflowError as error:
            raise ValueError('position out of range') from error
        positions.append(validate(ordered_deg))
        times.append(time_s)
    return Trajectory(tuple(times), tuple(positions))
