import json
from pathlib import Path
import unittest

from servo_limits import JOINTS, ServoLimits


def calibration():
    return {name: {'id': index + 1, 'min_tick': 950, 'max_tick': 2140, 'margin_ticks': 50}
            for index, name in enumerate(JOINTS)}


class ServoLimitTest(unittest.TestCase):
    def test_accepts_guarded_boundaries_and_maps_ids(self):
        limits = ServoLimits.from_config(calibration())
        measured = dict.fromkeys(JOINTS, 1500)
        targets = {**measured, 'base': 1000, 'gripper': 2090}
        self.assertEqual(limits.check_move(measured, targets), {1: 1000, 2: 1500, 3: 1500, 4: 1500, 5: 2090})

    def test_rejects_placeholder_file(self):
        sample = Path(__file__).with_name('servo_limits.example.json')
        with self.assertRaisesRegex(ValueError, 'base.id'):
            ServoLimits.from_config(json.loads(sample.read_text()))

    def test_rejects_conflicting_or_invalid_calibration(self):
        for joint, updates in (
            ('elbow', {'id': 1}), ('wrist', {'min_tick': 2040}), ('base', {'margin_ticks': 0}),
            ('gripper', {'max_tick': 4096}), ('gripper', {'min_tick': 2100, 'max_tick': 100}),
        ):
            with self.subTest(joint=joint, updates=updates), self.assertRaises(ValueError):
                values = calibration()
                values[joint].update(updates)
                ServoLimits.from_config(values)

    def test_rejects_whole_move_for_invalid_axis(self):
        limits = ServoLimits.from_config(calibration())
        measured = dict.fromkeys(JOINTS, 1500)
        for unsafe in (999, 2091, True, 1500.0):
            with self.subTest(unsafe=unsafe), self.assertRaisesRegex(ValueError, 'gripper demandé'):
                limits.check_move(measured, {**measured, 'gripper': unsafe})
        with self.assertRaisesRegex(ValueError, 'wrist mesuré'):
            limits.check_move({**measured, 'wrist': 999}, measured)
        with self.assertRaisesRegex(ValueError, 'cinq axes'):
            limits.check_move(measured, {'base': 1500})


if __name__ == '__main__':
    unittest.main()
