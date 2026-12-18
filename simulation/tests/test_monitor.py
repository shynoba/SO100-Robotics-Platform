import unittest

from so100_sim.monitor import MotionMonitor


class MotionMonitorTest(unittest.TestCase):
    def test_requires_a_stable_final_pose_after_the_planned_time(self):
        monitor = MotionMonitor()
        zero = [0.] * 5
        monitor.start(1., 2.)
        monitor.observe(2., False, zero, zero)
        monitor.observe(3., True, [3.] * 5, zero)
        monitor.observe(4., True, zero, [6.] * 5)
        self.assertIsNone(monitor.last_completed_s)
        monitor.observe(4.5, True, zero, zero)
        monitor.observe(4.55, True, [3.] * 5, zero)
        monitor.observe(4.6, True, zero, zero)
        monitor.observe(4.75, True, zero, zero)
        self.assertEqual(monitor.last_completed_s, 3.75)
        monitor.observe(6., True, zero, zero)
        self.assertEqual(monitor.elapsed_s, 3.75)

    def test_new_action_restarts_progress_and_preserves_last_completion(self):
        monitor = MotionMonitor()
        zero = [0.] * 5
        monitor.start(1., 0.)
        monitor.observe(2., True, zero, zero)
        monitor.observe(2.5, True, zero, zero)
        monitor.start(3., 1.)
        self.assertEqual((monitor.planned_s, monitor.elapsed_s, monitor.last_completed_s), (1., 0., 1.5))
