
import unittest

from viral_scorer import analyze_moment, rank_moments


class TestViralScorer(unittest.TestCase):

    def test_analyze_moment_returns_valid_score(self):
        result = analyze_moment(
            "Wait! The shocking truth is finally revealed."
        )

        self.assertGreaterEqual(result.total, 0)
        self.assertLessEqual(result.total, 100)

    def test_score_has_all_categories(self):
        result = analyze_moment("This is an amazing discovery.")

        self.assertGreaterEqual(result.hook, 0)
        self.assertGreaterEqual(result.emotion, 0)
        self.assertGreaterEqual(result.curiosity, 0)
        self.assertGreaterEqual(result.clarity, 0)
        self.assertGreaterEqual(result.replay, 0)

    def test_empty_text_does_not_crash(self):
        result = analyze_moment("")

        self.assertEqual(result.total, 0)

    def test_rank_moments_orders_highest_first(self):
        moments = [
            {"text": "This is a normal sentence."},
            {"text": "Wait! The shocking truth is finally revealed."},
        ]

        ranked = rank_moments(moments)

        self.assertEqual(len(ranked), 2)
        self.assertGreaterEqual(
            ranked[0]["viral_score"],
            ranked[1]["viral_score"],
        )

    def test_original_data_is_preserved(self):
        moments = [
            {"text": "Amazing discovery!", "start": 10, "end": 20}
        ]

        ranked = rank_moments(moments)

        self.assertEqual(ranked[0]["start"], 10)
        self.assertEqual(ranked[0]["end"], 20)


if __name__ == "__main__":
    unittest.main()
