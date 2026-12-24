import unittest

from law_rag.clean.links import grams, link
from law_rag.clean.split import split

NOTICE = "사용자는 근로자를 해고하려면 적어도 30일 전에 예고를 하여야 한다"
REST = "사용자는 근로시간이 4시간인 경우 30분 이상의 휴게시간을 주어야 한다"
OTHER = "이 법에서 정하지 아니한 사항은 대통령령으로 정하는 바에 따른다"


class LinkTest(unittest.TestCase):
    def check(self, number, then, now):
        return link(number, {k: grams(v) for k, v in then.items()}, {k: grams(v) for k, v in now.items()})

    def test_link(self):
        self.assertEqual(self.check("제1조", {"제1조": NOTICE}, {"제1조": NOTICE + ". 다만, 예외가 있다"}), ("current", "제1조"))
        self.assertEqual(self.check("제32조", {"제32조": NOTICE}, {"제32조": OTHER, "제26조": NOTICE}), ("moved", "제26조"))
        self.assertEqual(self.check("제1조", {"제1조": NOTICE}, {"제1조": REST}), ("changed", None))
        self.assertEqual(self.check("제1조", {"제1조": NOTICE}, {"제1조": NOTICE + REST + OTHER + REST}), ("current", "제1조"))
        self.assertEqual(self.check("제9조", {"제1조": NOTICE}, {"제9조": REST}), ("unknown", None))


class SplitTest(unittest.TestCase):
    def setUp(self):
        self.rows = [{"id": str(i), "case_numbers": [f"2000다{i}"], "cited_cases": [f"2000다{i + 1}"] if i % 5 == 0 else [],
                      "summary": f"판결요지 {i // 2 * 2} " + "가" * 40} for i in range(3000)]
        self.side = split(self.rows)

    def test_groups_stay_together_and_neighbours_are_excluded(self):
        for i in range(0, 3000, 2):
            sides = {self.side[str(i)], self.side[str(i + 1)]}
            self.assertTrue(len(sides) == 1 or sides == {"train", "excluded"}, sides)
        for row in self.rows:
            for case in row["cited_cases"]:
                sides = {self.side[row["id"]], self.side.get(case.split("다")[1], "train")}
                self.assertFalse("train" in sides and sides & {"dev", "test"})

    def test_sizes_and_repeatable(self):
        share = sum(s == "test" for s in self.side.values()) / 3000
        self.assertTrue(0.07 < share < 0.13, share)
        self.assertEqual(self.side, split(self.rows))


if __name__ == "__main__":
    unittest.main()
