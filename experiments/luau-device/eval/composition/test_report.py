import unittest
from report import needs_condition


class DependencyTests(unittest.TestCase):
    def test_bounds_mask_a_guard(self):
        self.assertFalse(needs_condition(2, ("x>=1:x-=1,y+=1",)))
        self.assertTrue(needs_condition(2, ("x>=2:x-=1,y+=1",)))
        self.assertTrue(needs_condition(2, ("x=y:y+=1",)))
