"""Measure completion of a simulated joint trajectory independently of ROS."""

from dataclasses import dataclass

POSE_TOLERANCE_DEG = 2.0
SPEED_TOLERANCE_DEG_S = 5.0
STABLE_TIME_S = 0.1


@dataclass
class MotionMonitor:
    planned_s: float = 0.0
    elapsed_s: float = 0.0
    last_completed_s: float | None = None
    _started_at: float | None = None
    _stable_since: float | None = None

    def start(self, now, planned_s):
        self.planned_s = planned_s
        self.elapsed_s = 0.0
        self._started_at = now
        self._stable_since = None

    def observe(self, now, schedule_finished, final_error_deg, velocity_deg_s):
        if self._started_at is None:
            return
        self.elapsed_s = now - self._started_at
        stable = (schedule_finished and max(abs(x) for x in final_error_deg) <= POSE_TOLERANCE_DEG
                  and max(abs(x) for x in velocity_deg_s) <= SPEED_TOLERANCE_DEG_S)
        if not stable:
            self._stable_since = None
            return
        if self._stable_since is None:
            self._stable_since = now
        elif now - self._stable_since >= STABLE_TIME_S:
            self.last_completed_s = self.elapsed_s
            self._started_at = None
