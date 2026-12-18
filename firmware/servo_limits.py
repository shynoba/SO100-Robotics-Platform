"""Validate complete SO-100 position targets in STS3215-C018 encoder ticks."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

JOINTS = ('base', 'shoulder', 'elbow', 'wrist', 'gripper')
FIELDS = {'id', 'min_tick', 'max_tick', 'margin_ticks'}
MAX_TICK = 4095


def require_joints(values, label):
    if not isinstance(values, dict) or set(values) != set(JOINTS):
        raise ValueError(f'{label}: renseigner les cinq axes ({", ".join(JOINTS)})')


def integer(value, label, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{label}: entier requis entre {low} et {high}')
    return value


@dataclass(frozen=True)
class AxisLimits:
    servo_id: int
    minimum: int
    maximum: int

    def check(self, tick, label):
        return integer(tick, label, self.minimum, self.maximum)


@dataclass(frozen=True)
class ServoLimits:
    axes: tuple[AxisLimits, ...]

    @classmethod
    def from_config(cls, config):
        require_joints(config, 'Calibration')
        axes = []
        for joint in JOINTS:
            record = config[joint]
            if not isinstance(record, dict) or set(record) != FIELDS:
                raise ValueError(f'{joint}: calibration incomplète')
            servo_id = integer(record['id'], f'{joint}.id', 0, 253)
            low = integer(record['min_tick'], f'{joint}.min_tick', 0, MAX_TICK)
            high = integer(record['max_tick'], f'{joint}.max_tick', 0, MAX_TICK)
            margin = integer(record['margin_ticks'], f'{joint}.margin_ticks', 1, MAX_TICK)
            if low + margin >= high - margin:
                raise ValueError(f'{joint}: bornes inversées ou plage trop étroite pour la marge')
            axes.append(AxisLimits(servo_id, low + margin, high - margin))
        if len({axis.servo_id for axis in axes}) != len(axes):
            raise ValueError('Les identifiants des servos doivent être uniques')
        return cls(tuple(axes))

    def check_move(self, measured, target):
        """Return bus targets only after checking all measured and requested positions."""
        require_joints(measured, 'Positions mesurées')
        require_joints(target, 'Consignes')
        result = {}
        for name, axis in zip(JOINTS, self.axes):
            axis.check(measured[name], f'{name} mesuré')
            result[axis.servo_id] = axis.check(target[name], f'{name} demandé')
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calibration', type=Path)
    parser.add_argument('--measured', type=Path, help='mesures actuelles en ticks, fichier JSON')
    parser.add_argument('--targets', type=Path, help='consignes en ticks, fichier JSON')
    args = parser.parse_args()
    if (args.measured is None) != (args.targets is None):
        parser.error('fournir --measured et --targets ensemble')
    try:
        limits = ServoLimits.from_config(json.loads(args.calibration.read_text()))
        if args.targets is not None:
            result = limits.check_move(json.loads(args.measured.read_text()), json.loads(args.targets.read_text()))
        else:
            result = {name: {'id': axis.servo_id, 'min_tick': axis.minimum, 'max_tick': axis.maximum}
                      for name, axis in zip(JOINTS, limits.axes)}
    except (OSError, ValueError) as error:
        parser.exit(2, f'Rejet : {error}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
