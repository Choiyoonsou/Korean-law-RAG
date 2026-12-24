import unittest

from law_rag.evaluate.metrics import interval, mrr, ndcg, recall
from law_rag.search.combine import rrf
from law_rag.search.documents import as_text


class MetricsTest(unittest.TestCase):
    def test_recall_counts_share_of_expected(self):
        self.assertEqual(recall(["a", "x", "b"], ["a", "b"], 2), 0.5)
        self.assertEqual(recall(["a", "x", "b"], ["a", "b"], 3), 1.0)

    def test_ndcg_is_one_only_for_best_order(self):
        self.assertAlmostEqual(ndcg(["a", "b", "x"], ["a", "b"], 10), 1.0)
        self.assertAlmostEqual(ndcg(["x", "a"], ["a"], 10), 0.6309, places=4)

    def test_mrr_uses_first_hit_within_k(self):
        self.assertEqual(mrr(["x", "a", "b"], ["a", "b"], 10), 0.5)
        self.assertEqual(mrr(["x", "a"], ["a"], 1), 0.0)

    def test_interval(self):
        self.assertEqual(interval([1.0] * 10, rounds=200), (1.0, 1.0))
        low, high = interval([0, 1] * 20)
        self.assertTrue(0.3 < low < 0.5 < high < 0.7)

    def test_rrf_prefers_items_found_by_both(self):
        self.assertEqual(rrf([["a", "b"], ["c", "b"]])[0], "b")

    def test_text_has_law_article_and_title(self):
        row = {"law": "민법", "article": "제1조", "title": "법원", "text": "본문"}
        self.assertEqual(as_text(row), "민법 제1조(법원)\n본문")


if __name__ == "__main__":
    unittest.main()
