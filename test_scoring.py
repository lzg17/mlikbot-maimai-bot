import unittest

from scoring import calculate_average_accuracy, normalize_score_source


class ScoreSourceTests(unittest.TestCase):
    def test_normalize_comma_separated_scores(self):
        source = "123:4:x:1000000,456:3:x:990000"

        self.assertEqual(
            normalize_score_source(source),
            ["123:4:x:1000000", "456:3:x:990000"],
        )

    def test_average_accuracy_accepts_serialized_and_missing_sources(self):
        self.assertEqual(
            calculate_average_accuracy(
                "123:4:x:1000000,456:3:x:990000",
                None,
            ),
            99.5,
        )

    def test_average_accuracy_accepts_mapping_records(self):
        self.assertEqual(
            calculate_average_accuracy(
                [{"achievement": 100.0}, {"achievement": 990000}]
            ),
            99.5,
        )

    def test_average_accuracy_skips_malformed_records(self):
        self.assertEqual(
            calculate_average_accuracy("invalid", [{"achievement": "not-a-number"}]),
            0.0,
        )


if __name__ == "__main__":
    unittest.main()
