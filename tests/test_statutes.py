import unittest

from law_rag.clean.statutes import in_force, overlapping, parse_statute


def make(body, title="가상임대차법", effective="2026-01-02", promulgated="2025-10-01"):
    return (f"---\n제목: {title}\n법령ID: '001248'\n법령구분: 법률\n공포일자: {promulgated}\n시행일자: {effective}\n"
            f"출처: https://www.law.go.kr/법령/{title}\n첨부파일:\n- 별표번호: '0001'\n  제목: 수수료\n---\n\n# {title}\n\n{body}\n\n"
            "## 부칙\n\n부칙 <제1호>\n\n##### 제1조 (시행일)\n\n이 법은 공포한 날부터 시행한다.\n")


BODY = """## 제1장 총칙

##### 제3조 (대항력 등)

**①** 임대차는 효력이 생긴다. <개정 2015.1.6>

**②** 삭제 <2017.11.28>

  1\\. 「은행법」에 따른 은행

##### 제3조의2 (보증금의 회수)

회수할 수 있다. [전문개정 2008.3.21]

##### 제4조

삭제 <1989.12.30>

##### 제5조
"""


class ParseTest(unittest.TestCase):
    def test_articles(self):
        law = parse_statute(make(BODY))
        self.assertEqual(law.articles, (
            ("제3조", "대항력 등", "① 임대차는 효력이 생긴다.\n② 삭제\n1. 「은행법」에 따른 은행"),
            ("제3조의2", "보증금의 회수", "회수할 수 있다."),
        ))
        self.assertEqual((law.title, law.law_id, law.effective, law.abolished),
                         ("가상임대차법", "001248", "2026-01-02", False))

    def test_abolished(self):
        for body in ("##### 제0조\n\n가상임대차법은 이를 폐지한다.", "「가상임대차법」을 폐지한다."):
            with self.subTest(body=body):
                law = parse_statute(make(body))
                self.assertTrue(law.abolished)
                self.assertEqual(law.articles, ())

    def test_body_without_articles(self):
        law = parse_statute(make("최고이자율은 연 20퍼센트로 한다. <개정 2014.6.11, 2021.4.6>"))
        self.assertEqual(law.articles, (("본문", "", "최고이자율은 연 20퍼센트로 한다."),))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            parse_statute("# 제목만")


class InForceTest(unittest.TestCase):
    def law(self, effective, body="##### 제1조 (목적)\n\n글", promulgated="2025-01-01"):
        return parse_statute(make(body, effective=effective, promulgated=promulgated))

    def test_future_version_is_not_chosen(self):
        old, new = self.law("2024-01-01"), self.law("2028-03-01")
        self.assertEqual(in_force([new, old], "2026-12-24"), old)
        self.assertEqual(in_force([new, old], "2028-03-01").effective, "2028-03-01")

    def test_abolished_then_reenacted(self):
        gone = self.law("1997-03-13", "##### 제0조\n\n가상임대차법은 이를 폐지한다.", "1997-03-13")
        now = self.law("2026-10-02")
        self.assertEqual(in_force([gone, now], "2026-12-24"), now)
        self.assertIsNone(in_force([gone, now], "2000-01-01"))

    def test_table_lines_removed(self):
        law = self.law("2025-01-01", '##### 제1조 (표)\n\n다음과 같다.\n<img src="x" >\n┌──┬──┐\n│85 이하│1/75│\n└──┴──┘\n</img>')
        self.assertEqual(law.articles[0][2], "다음과 같다.\n85 이하 1/75")

    def test_overlapping(self):
        as_of = "2026-12-24"
        self.assertFalse(overlapping([("2024-01-01", "2024-07-01"), ("2025-01-01", "2025-07-01")], as_of))
        self.assertTrue(overlapping([("2026-04-07", "2026-10-08"), ("2026-08-04", "2026-10-02")], as_of))
        self.assertTrue(overlapping([("2024-01-01", "2024-07-01"), ("2026-06-09", "2027-06-10")], as_of))

    def test_nothing_in_force(self):
        self.assertIsNone(in_force([self.law("2027-01-01")], "2026-12-24"))
        self.assertIsNone(in_force([], "2026-12-24"))
