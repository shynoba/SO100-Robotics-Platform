import math, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from so100_sim.control import JOINTS,LIMITS,HOME,SPEED,validate,advance,demo,CommandBuffer
class ControlTest(unittest.TestCase):
    def test_home(self): self.assertEqual(validate(HOME),HOME)
    def test_invalid(self):
        for v in ([0]*4,[0]*6,[0,0,0,0,36],[91,0,0,0,0],[0,0,float('nan'),0,0],[True,0,0,0,0],['0',0,0,0,0]):
            with self.subTest(v=v), self.assertRaises(ValueError): validate(v)
    def test_rate(self):
        nxt=advance(HOME,(90,60,-100,80,0),.1)
        for a,b,v in zip(HOME,nxt,SPEED): self.assertLessEqual(abs(a-b),v*.1+1e-10)
    def test_demo_limits(self):
        for i in range(1000): validate(demo(i*.02))
    def test_buffer(self):
        c=CommandBuffer(); self.assertEqual(c.snapshot(),(HOME,0)); c.set({'position_deg':[10,-30,45,-10,20]}); self.assertEqual(c.snapshot(),((10,-30,45,-10,20),1))
        with self.assertRaises(ValueError): c.set({'position_deg':[0]*4})
        self.assertEqual(c.snapshot()[1],1)
    def test_model_contract(self):
        r=ET.parse(Path(__file__).resolve().parents[1]/'models/so100.xml').getroot()
        for actuator,joint,limits in zip(r.findall('./actuator/position'),JOINTS,LIMITS):
            self.assertEqual(actuator.get('joint'),joint)
            self.assertEqual(tuple(map(float,r.find(f'.//worldbody//joint[@name="{joint}"]').get('range').split())),limits)
            for x,y in zip(map(float,actuator.get('ctrlrange').split()),limits): self.assertAlmostEqual(x,math.radians(y),places=7)
        self.assertEqual(len(r.findall('./actuator/position')),5)
