import unittest

from counter import summarize


class SummarizeTests(unittest.TestCase):
    def test_normal_values(self):
        self.assertEqual(summarize([2, 3, 5]), {"count": 3, "total": 10, "mean": 10 / 3})

    def test_negative_and_zero_values(self):
        self.assertEqual(summarize([-2, 0, 2]), {"count": 3, "total": 0, "mean": 0.0})

    def test_empty_values(self):
        with self.assertRaisesRegex(ValueError, "at least one integer"):
            summarize([])

    def test_rejects_non_integer_and_boolean(self):
        for values in ([1, 2.5], [True, 1]):
            with self.subTest(values=values), self.assertRaises(TypeError):
                summarize(values)


if __name__ == "__main__":
    unittest.main()
