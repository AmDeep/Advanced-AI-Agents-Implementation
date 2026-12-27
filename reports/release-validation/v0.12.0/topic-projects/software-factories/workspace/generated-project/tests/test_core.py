import unittest
from metrics_service import summarize
class MetricsTests(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(summarize([2, 4, 6])['count'], 3)
        self.assertEqual(summarize([2, 4, 6])['mean'], 4.0)
    def test_empty(self):
        with self.assertRaises(ValueError): summarize([])
if __name__ == '__main__': unittest.main()
