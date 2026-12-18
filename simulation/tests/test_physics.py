import importlib.util, unittest
from pathlib import Path
@unittest.skipUnless(importlib.util.find_spec('mujoco'), 'MuJoCo unavailable')
class PhysicsTest(unittest.TestCase):
    def test_load_and_step(self):
        import mujoco as mj, numpy as np
        from so100_sim.control import JOINTS,HOME
        m=mj.MjModel.from_xml_path(str(Path(__file__).resolve().parents[1]/'models'/'so100.xml')); d=mj.MjData(m)
        self.assertEqual(m.nu,5)
        for j,q in zip(JOINTS,HOME): d.qpos[m.jnt_qposadr[m.joint(j).id]]=np.deg2rad(q); d.ctrl[m.actuator(j).id]=np.deg2rad(q)
        d.qpos[m.jnt_qposadr[m.joint('gripper_mirror').id]]=np.deg2rad(HOME[-1]); mj.mj_forward(m,d)
        for _ in range(1000): mj.mj_step(m,d)
        self.assertTrue(np.all(np.isfinite(d.qpos)))
        self.assertAlmostEqual(d.time,2,places=5)

    def test_cad_gripper_tracks_and_keeps_jaws_parallel(self):
        import mujoco as mj
        import numpy as np
        from so100_sim.control import HOME, JOINTS, LIMITS
        from so100_sim.main import MODELS, missing_cad_meshes

        if missing_cad_meshes():
            self.skipTest('optional local CAD meshes unavailable')

        model = mj.MjModel.from_xml_path(str(MODELS['cad']))
        data = mj.MjData(model)
        self.assertEqual(model.nmesh, 32)
        self.assertEqual(model.nu, 5)
        actuators = [model.actuator(name).id for name in JOINTS]
        angle_limits = np.rad2deg(model.actuator_ctrlrange[actuators])
        np.testing.assert_allclose(angle_limits, LIMITS, atol=1e-6)
        for i in range(model.ngeom):
            if model.geom_type[i] == mj.mjtGeom.mjGEOM_MESH:
                self.assertEqual(model.geom_contype[i] | model.geom_conaffinity[i], 0)
        left, right = data.body('left_jaw'), data.body('right_jaw')
        gripper = model.joint('gripper').qposadr[0]
        data.ctrl[actuators] = np.deg2rad(HOME)
        mj.mj_forward(model, data)
        reference_rotation = right.xmat.copy()
        # The jaw-pivot distance follows 28 mm plus the projections of both 40 mm levers.
        gaps = []
        for command in (0, 18, 35):
            data.ctrl[actuators[-1]] = np.deg2rad(command)
            for _ in range(1250):
                mj.mj_step(model, data)
            self.assertTrue(np.isfinite(data.qpos).all())
            measured = np.rad2deg(data.qpos[gripper])
            self.assertAlmostEqual(measured, command, delta=0.8)
            np.testing.assert_allclose(left.xmat, right.xmat, atol=0.002)
            np.testing.assert_allclose(right.xmat, reference_rotation, atol=0.03)
            gap = np.linalg.norm(right.xpos - left.xpos)
            gaps.append(gap)
            expected = 0.028 + 0.080 * np.cos(np.deg2rad(63 - measured))
            self.assertAlmostEqual(gap, expected, delta=0.00015)
        self.assertTrue(gaps[0] < gaps[1] < gaps[2])
