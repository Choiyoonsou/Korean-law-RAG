import tempfile
import unittest
from pathlib import Path

from law_rag.evaluate.report import label, percent
from scripts.build_report import main


class ReportTest(unittest.TestCase):
    def test_published_page_matches_results(self):
        with tempfile.TemporaryDirectory() as folder:
            main("results/search_dev_v1.json", "questions/dev_v1.jsonl", folder)
            for name in ["index.html", "benchmark.svg"]:
                self.assertEqual((Path(folder) / name).read_text(), (Path("docs") / name).read_text(),
                                 "docs가 옛 결과다. scripts.build_report를 다시 실행")

    def test_half_is_rounded_up(self):
        self.assertEqual([percent(x) for x in (0.325, 0.4625, 0.1, 0)], ["33%", "46%", "10%", "0%"])

    def test_label_of_combined_search(self):
        self.assertEqual(label("bm25+arctic-ko+rerank")[0], "BM25 + arctic-ko + 재순위")


if __name__ == "__main__":
    unittest.main()
