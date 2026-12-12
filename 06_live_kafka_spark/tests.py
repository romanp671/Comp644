"""Offline code-level validation. Does NOT prove Kafka or Spark are running."""
import unittest
from http_ingest import prepare_event

class TestHTTPValidation(unittest.TestCase):
    def test_valid(self):
        event = prepare_event({"collision_type": "Rear end", "number_injured": 1, "number_killed": 0, "source": "test"})
        self.assertEqual(event["collision_type"], "Rear end")
        self.assertIsNotNone(event["event_id"])
        self.assertIsNotNone(event["received_at"])
    def test_required_type(self):
        with self.assertRaises(ValueError):
            prepare_event({"weather": "Rain"})
    def test_negative_counts(self):
        with self.assertRaises(ValueError):
            prepare_event({"collision_type": "Rear end", "number_injured": -1})
    def test_unknown_not_zero(self):
        event = prepare_event({"collision_type": "Rear end"})
        self.assertIsNone(event["number_injured"])
        self.assertIsNone(event["number_killed"])

if __name__ == "__main__":
    unittest.main()
