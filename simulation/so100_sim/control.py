"""Common joint command contract, independent of simulation and transport."""
import math
from threading import Lock

JOINTS = ('base', 'shoulder', 'elbow', 'wrist', 'gripper')
# Provisional virtual limits only. Never copy to hardware without calibration.
LIMITS = ((-90,90),(-85,60),(-100,100),(-80,80),(0,35))
HOME = (0.,-40.,55.,-15.,18.)
SPEED = (55.,45.,45.,55.,30.)  # degrees/s, virtual only

def validate(values):
    if not isinstance(values, (list, tuple)) or len(values) != len(JOINTS):
        raise ValueError('position_deg must contain exactly five numbers')
    result=[]
    for name,value,(low,high) in zip(JOINTS,values,LIMITS):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f'{name}: expected finite degrees in [{low}, {high}]')
        result.append(float(value))
    return tuple(result)

def advance(current, target, dt):
    target=validate(target)
    if not math.isfinite(dt) or dt < 0: raise ValueError('invalid dt')
    return tuple(a+max(-v*dt,min(v*dt,b-a)) for a,b,v in zip(current,target,SPEED))

class CommandBuffer:
    def __init__(self):
        self._lock=Lock(); self._target=HOME; self._demo=False; self._seq=0
    def set(self, message):
        if not isinstance(message,dict) or set(message)!={'position_deg'}:
            raise ValueError('expected only position_deg')
        target=validate(message['position_deg'])
        with self._lock:
            self._target=target; self._demo=False; self._seq+=1
    def snapshot(self):
        with self._lock: return self._target,self._seq

def demo(t):
    return (35*math.sin(t*.55),-40+12*math.sin(t*.7),55+16*math.sin(t*.7+.7),-15+12*math.sin(t*.7+1.4),18+12*math.sin(t*.9))
