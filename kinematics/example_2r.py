"""Exemple pédagogique 2R (dimensions fictives en mètres), pas le SO-100."""
import math
def fk(q1,q2,l1,l2):
    return (l1*math.cos(q1)+l2*math.cos(q1+q2),l1*math.sin(q1)+l2*math.sin(q1+q2))
def jacobian(q1,q2,l1,l2):
    return ((-l1*math.sin(q1)-l2*math.sin(q1+q2),-l2*math.sin(q1+q2)),(l1*math.cos(q1)+l2*math.cos(q1+q2),l2*math.cos(q1+q2)))
if __name__ == '__main__':
    assert math.isclose(fk(0,0,.1,.2)[0],.3)
    assert math.isclose(jacobian(0,0,.1,.2)[1][1],.2)
    print(fk(.5,.2,.1,.2))
