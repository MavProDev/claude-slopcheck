import unittest

from feedmill import alarms, parse


class ReadingsTest(unittest.TestCase):
    def test_fahrenheit(self):
        self.assertEqual(parse("dryer 176F"), ("dryer", 80.0))

    def test_alarm(self):
        self.assertEqual(alarms([("dryer", 95.0), ("mixer", 20.0)]), ["dryer"])


if __name__ == "__main__":
    unittest.main()
