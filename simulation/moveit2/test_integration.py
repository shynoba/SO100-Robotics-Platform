"""Local integration checks with the private CAD assets, without a ROS installation."""

import json
import unittest
import xml.etree.ElementTree as ET
import numpy as np
from mcap.reader import make_reader
import obstacles as sim
from prepare import description
from obstacles import A, B, mj


class Integration(unittest.TestCase):
    def test_scenes(self):
        for i in range(len(sim.SCENES)):
            with self.subTest(scene=i + 1):
                robot, srdf = description(i)
                self.assertFalse(list(robot.iter("mesh")))
                m = mj.MjModel.from_xml_string(ET.tostring(robot, encoding="unicode"))
                d = mj.MjData(m)
                off = {
                    frozenset((e.get("link1"), e.get("link2")))
                    for e in srdf.iter("disable_collisions")
                }
                fixed_count = len(
                    robot.find("link[@name='base_link']").findall("collision")
                )

                def name(g):
                    b = m.geom_bodyid[g]
                    return (
                        m.body(b).name
                        if b
                        else ("base_link" if g < fixed_count else "environment")
                    )

                def contacts(q):
                    d.qpos[:5] = np.radians(q)
                    mj.mj_forward(m, d)
                    return {
                        frozenset(map(name, c.geom)) for c in d.contact if c.dist < 0
                    } - off

                self.assertFalse(contacts(A))
                self.assertFalse(contacts(B))
                self.assertTrue(
                    any("environment" in pair for pair in contacts((A + B) / 2))
                )

    def test_import(self):
        _, _, targets, _, _ = sim.solve(1)
        plan = dict(
            scene=2,
            joints=list(sim.JOINTS[:4]),
            time_s=(np.arange(len(targets)) * 0.01).tolist(),
            positions_rad=np.radians(targets[:, :4]).tolist(),
        )
        sim.solve(1, plan)
        with self.assertRaises(ValueError):
            sim.validate_plan(plan, 0)
        with self.assertRaises(ValueError):
            sim.solve(
                1,
                dict(
                    plan,
                    time_s=[0, 6],
                    positions_rad=np.radians([A[:4], B[:4]]).tolist(),
                ),
            )
        for bad in (
            dict(time_s=[0] * len(targets)),
            dict(joints=list(reversed(plan["joints"]))),
            dict(positions_rad=np.full((len(targets), 4), np.nan)),
        ):
            with self.assertRaises(ValueError):
                sim.validate_plan(dict(plan, **bad), 1)

    def test_recording(self):
        path = sim.SIM / "recordings/SO100_Studio.mcap"
        scenes = set()
        with path.open("rb") as f:
            reader = make_reader(f, validate_crcs=True)
            for _, channel, msg in reader.iter_messages():
                obj = json.loads(msg.data)
                if channel.topic == "/so100/view":
                    self.assertTrue(
                        all(e["frame_id"] == "world" for e in obj["entities"])
                    )
                    self.assertTrue(obj["entities"][0]["cubes"])
                    self.assertTrue(obj["entities"][-1]["triangles"])
                else:
                    self.assertEqual(channel.topic, "/so100/sim/state")
                    scenes.add(obj["scene"])
                    self.assertGreater(obj["clearance_mm"], 0)
            self.assertEqual(scenes, {s[0] for s in sim.SCENES})
            self.assertEqual(reader.get_summary().statistics.message_count, 2160)


if __name__ == "__main__":
    unittest.main()
