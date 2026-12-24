import unittest

from scripts.build_statutes import official_articles

BLOCK = '<div class="lawcon"><p><span class="bl">{}</span> {}</p></div>'
END = ('<div id="arDivArea">부 칙 &lt;법률 제1호, 2026. 6. 9.&gt; 제1조(시행일) 이 법은 공포 후 1년이 경과한 날부터 시행한다.</div>')
NEW = ' <span class="sfon">&lt;개정 2026. 6. 9.&gt;</span>'


class OfficialArticlesTest(unittest.TestCase):
    def build(self, blocks, checked):
        page = {"body": "".join(BLOCK.format(*block) for block in blocks) + END}
        articles, unsure = official_articles(page, checked, "2026-12-24")
        return {number: text for number, _, text in articles}, unsure

    def test_pending_text_is_replaced_or_removed(self):
        blocks = [("제1조", "그대로"), ("제2조", "시행 전" + NEW), ("제3조", "시행 전 신설" + NEW)]
        articles, unsure = self.build(blocks, {"제2조": BLOCK.format("제2조", "오늘 내용"), "제3조": None})
        self.assertEqual(articles, {"제1조": "그대로", "제2조": "오늘 내용"})
        self.assertEqual(unsure, set())

    def test_unchecked_pending_text_is_unsure(self):
        self.assertEqual(self.build([("제2조", "시행 전" + NEW)], {})[1], {"제2조"})

    def test_start_note_list_is_not_added(self):
        blocks = [("제55조", '휴일을 준다. <span class="sfon">[시행일] 다음 날부터 시행한다. 1. 300명 이상: 2020년</span>')]
        articles, _ = self.build(blocks, {"제55조": BLOCK.format("제55조", "휴일을 준다.</p><p>1. 300명 이상: 2020년")})
        self.assertEqual(articles, {"제55조": "휴일을 준다."})


if __name__ == "__main__":
    unittest.main()
