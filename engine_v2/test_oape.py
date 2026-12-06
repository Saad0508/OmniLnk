import unittest
from engine_v2.oape import Config, Policy

class PolicyTests(unittest.TestCase):
    def test_scale_and_rollback(self):
        p=Policy()
        self.assertTrue(p.observe(Config(4),[2,2,2],[3,3,3]))
        self.assertFalse(p.observe(Config(8),[3,3,3],[2,3,4]))
        self.assertEqual(p.best,Config(4))
    def test_memory_and_efficiency(self):
        p=Policy(memory_budget=1024*1024)
        self.assertTrue(all(p.allowed(c) for c in p.candidates()))
        self.assertTrue(p.observe(Config(1,65536),[3,3,3],[3,3,3]))
        with self.assertRaises(ValueError):
            p.observe(Config(16,4194304),[1]*3,[2]*3)
    def test_invalid(self):
        p=Policy()
        with self.assertRaises(ValueError):
            p.observe(Config(4),[0]*3,[2]*3)
