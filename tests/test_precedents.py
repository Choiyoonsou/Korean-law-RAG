import unittest

from law_rag.clean.precedents import case_kind, parse_precedent

SAMPLE = """보증금반환
[대법원 2002. 5. 10., 선고, 2000다50909, 판결]
【판시사항】
임차인의 대항력
【판결요지】
대항력이 있다.
【참조조문】
주택임대차보호법 제3조
【참조판례】
대법원 1998. 7. 10. 선고 98다7001 판결
【전문】
【원고, 상고인】
홍길순 (소송대리인 변호사 김가상)
【피 고】
이가상
【주 문】
상고를 기각한다.
【이 유】
상고이유를 본다.
원심은 정당하다.
대법관   박가상(재판장) 최가상
"""


class PrecedentTest(unittest.TestCase):
    def setUp(self):
        self.result = parse_precedent("1", SAMPLE)

    def test_metadata(self):
        r = self.result
        self.assertEqual((r["title"], r["court"], r["date"], r["case_numbers"], r["kind"]),
                         ("보증금반환", "대법원", "2002-05-10", ["2000다50909"], "민사"))

    def test_sections(self):
        r = self.result
        self.assertEqual((r["issues"], r["summary"]), ("임차인의 대항력", "대항력이 있다."))
        self.assertEqual(r["reasoning"], "상고이유를 본다.\n원심은 정당하다.")
        self.assertEqual(r["articles"], [{"law": "주택임대차보호법", "article": "제3조", "old": False}])
        self.assertEqual(r["cited_cases"], ["98다7001"])

    def test_names_are_dropped(self):
        for name in ("홍길순", "김가상", "이가상", "박가상", "최가상"):
            self.assertNotIn(name, str(self.result))

    def test_bad_input(self):
        for text in ("", "제목만", "제목\n[대법원 2002. 5. 10., 선고, 판결]\n【이유】\n글",
                     "제목\n[대법원 2002. 5. 10., 선고, 2000다1, 판결]\n【원고】\n홍길순"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_precedent("1", text)

    def test_dangi_year(self):
        text = "제목\n[대법원 4293. 12. 28., 선고, 4293민상1, 판결]\n【이유】\n글"
        self.assertEqual(parse_precedent("1", text)["date"], "1960-12-28")

    def test_resident_number_is_masked(self):
        result = parse_precedent("1", SAMPLE.replace("원심은", "피고(800101-1234567)의 원심은"))
        self.assertNotIn("1234567", str(result))
        self.assertIn("[주민번호]", result["reasoning"])

    def test_judges_on_same_line_are_dropped(self):
        text = SAMPLE.replace("원심은 정당하다.\n대법관   박가상(재판장) 최가상", "주문과 같이 판결한다. 대법관 박가상(재판장) 최가상")
        self.assertTrue(parse_precedent("1", text)["reasoning"].endswith("판결한다."))

    def test_kind(self):
        self.assertEqual([case_kind(c) for c in ("2019고단1", "2010두3", "2015가합22", "99므1", "")],
                         ["형사", "행정", "민사", "가사", "기타"])
