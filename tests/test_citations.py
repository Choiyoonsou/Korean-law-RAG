import unittest

from law_rag.clean.citations import Article, parse_articles, parse_cases


def pairs(text):
    return [(a.law, a.article) for a in parse_articles(text)]


class ArticlesTest(unittest.TestCase):
    def test_line_breaks_between_laws(self):
        self.assertEqual(pairs("민사소송법 제202조\n,\n\n민법 제147조"),
                         [("민사소송법", "제202조"), ("민법", "제147조")])

    def test_several_articles_and_paragraphs(self):
        self.assertEqual(pairs("주택임대차보호법 제3조 제1항, 제2항, 제3조의2 제1항, 제8조"),
                         [("주택임대차보호법", "제3조"), ("주택임대차보호법", "제3조의2"), ("주택임대차보호법", "제8조")])

    def test_old_law_with_nested_parens(self):
        self.assertEqual(
            parse_articles("[1] 구 근로기준법(2007. 4. 11. 법률 제8372호(전문)로 개정되기 전의 것) 제34조 / [2] 민법 제2조"),
            [Article("근로기준법", "제34조", True), Article("민법", "제2조", False)])

    def test_same_law_reference(self):
        self.assertEqual(pairs("소득세법 제27조, 같은 법 시행령 제55조, 같은법 제28조"),
                         [("소득세법", "제27조"), ("소득세법 시행령", "제55조"), ("소득세법", "제28조")])

    def test_enumeration_letters(self):
        self.assertEqual(pairs("가. 민법 제750조 나. 상가건물 임대차보호법 제10조의4"),
                         [("민법", "제750조"), ("상가건물 임대차보호법", "제10조의4")])

    def test_paragraph_word_is_not_part_of_law_name(self):
        self.assertEqual(pairs("민사소송법 제202조 제1항 민법 제2조 제1항 제3호 구 상표법 제7조 제1항 단서 형법 제1조 각 호 상법 제5조"),
                         [("민사소송법", "제202조"), ("민법", "제2조"), ("상표법", "제7조"), ("형법", "제1조"), ("상법", "제5조")])

    def test_subparagraph_in_parens(self):
        self.assertEqual(pairs("상표법 제7조 제1항 제2호 (가)목 민법 제2조 나목 형법 제1조"),
                         [("상표법", "제7조"), ("민법", "제2조"), ("형법", "제1조")])

    def test_conjunction_is_not_part_of_law_name(self):
        self.assertEqual(parse_articles("민법 제1조 및 구 형법 제2조 또는 상법 제3조"),
                         [Article("민법", "제1조", False), Article("형법", "제2조", True), Article("상법", "제3조", False)])

    def test_old_same_law(self):
        self.assertEqual(parse_articles("소득세법 제1조, 구 같은 법 제2조"),
                         [Article("소득세법", "제1조", False), Article("소득세법", "제2조", True)])

    def test_decree_spacing_is_unified(self):
        self.assertEqual(pairs("소득세법시행령 제1조, 소득세법 시행령 제1조, 소득세법시행규칙 제2조"),
                         [("소득세법 시행령", "제1조"), ("소득세법 시행규칙", "제2조")])

    def test_appendix_is_skipped(self):
        self.assertEqual(pairs("주택임대차보호법 부칙 제3조, 민법 제1조"), [("민법", "제1조")])

    def test_unknown_same_law_and_empty(self):
        self.assertEqual(pairs("같은 법 제3조"), [])
        self.assertEqual(pairs(""), [])


class CasesTest(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(
            parse_cases("대법원 1998. 7. 10. 선고 98다7001 판결(공1998하, 2087), 대법원 2020. 1. 2. 선고 2019다12345, 98다7001"),
            ["98다7001", "2019다12345"])
