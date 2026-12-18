import json
import math
from pathlib import Path
import unittest

from so100_sim.control import HOME, JOINTS
from so100_sim.trajectory import parse_trajectory


def point(degrees, seconds):
    return {
        'positions': [math.radians(angle) for angle in degrees],
        'time_from_start': {'sec': seconds, 'nanosec': 0},
    }


class TrajectoryTest(unittest.TestCase):
    def test_interpolates_in_joint_order_and_holds_final_pose(self):
        first = (40., -20., 45., -5., 30.)
        second = (20., -30., 50., -10., 20.)
        trajectory = parse_trajectory({
            'joint_names': list(reversed(JOINTS)),
            'points': [point(reversed(first), 2), point(reversed(second), 4)],
        })
        for elapsed, expected in (
            (0., HOME), (1., tuple((a + b) / 2 for a, b in zip(HOME, first))),
            (2., first), (3., (30., -25., 47.5, -7.5, 25.)), (10., second),
        ):
            with self.subTest(elapsed=elapsed):
                for actual, angle in zip(trajectory.target(elapsed, HOME), expected):
                    self.assertAlmostEqual(actual, angle)

    def test_rejects_malformed_or_unsupported_commands(self):
        base = {'joint_names': list(JOINTS), 'points': [point(HOME, 1)]}
        for invalid in (
            {'joint_names': ['base'] * 5}, {'points': []}, {'points': [point(HOME, 0), point(HOME, 0)]},
            {'points': [point((0, -40, 55, -15, 36), 1)]},
            {'points': [point((0, -40, 55, -15, math.nan), 1)]},
            {'points': [{**point(HOME, 1), 'velocities': [1]}]},
            {'points': [{**point(HOME, 1), 'time_from_start': {'sec': 0, 'nanosec': 1_000_000_000}}]},
            {'header': {'stamp': {'sec': 1, 'nanosec': 0}}},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_trajectory({**base, **invalid})

    def test_example_moves_the_gripper_and_returns_home(self):
        sample = Path(__file__).resolve().parents[1] / 'ros2' / 'demo_trajectory.json'
        trajectory = parse_trajectory(json.loads(sample.read_text()))
        self.assertEqual(trajectory.times, (2., 4., 6.))
        self.assertGreater(trajectory.target(2., HOME)[4], trajectory.target(4., HOME)[4])
        for actual, angle in zip(trajectory.target(7., HOME), HOME):
            self.assertAlmostEqual(actual, angle, places=6)
