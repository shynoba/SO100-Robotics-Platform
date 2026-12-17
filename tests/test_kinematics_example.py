"""Tests for the generic planar 2R example, NOT the actual SO-100 geometry."""
import math
import unittest
from kinematics.example_2r import fk, jacobian

class PlanarExampleTests(unittest.TestCase):
    def test_stretched(self):
        x,y = fk(0,0,.1,.2)
        self.assertAlmostEqual(x,.3)
        self.assertAlmostEqual(y,0)

    def test_jacobian_finite_difference(self):
        q = [.4,-.7]
        l1,l2 = .1,.2
        h = 1e-6
        J = jacobian(*q,l1,l2)
        for k in (0,1):
            a,b = q.copy(),q.copy()
            a[k] += h
            b[k] -= h
            p,m = fk(*a,l1,l2),fk(*b,l1,l2)
            for i in (0,1):
                self.assertAlmostEqual(J[i][k],(p[i]-m[i])/(2*h),places=7)

    def test_singularity(self):
        J = jacobian(0,0,.1,.2)
        self.assertAlmostEqual(J[0][0]*J[1][1]-J[0][1]*J[1][0],0)

if __name__ == '__main__':
    unittest.main()
