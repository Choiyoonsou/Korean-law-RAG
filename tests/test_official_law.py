import unittest

from law_rag.collect.official_law import articles_to_check, parse_body, partly_future

BODY = """<div class="pgroup"><p class="gtit">제1장 총칙</p></div>
<div class="pgroup"><ul class="lawico01"><li>연혁</li></ul><div class="lawcon"> <p class="pty1_p4"> <input type="checkbox" />
<span class="bl"><label for="Y005400"> 제54조(휴게) </label> </span> ① 사용자는 휴게시간을 <a class="nun">주어야</a> 한다. <span class="sfon">&lt;개정 2026. 6. 9.&gt;</span> </p>
<p class="pty1_de2_1">② 휴게시간은 자유롭게 이용한다. </p> <p></p> </div> </div>
<div class="lawcon"><p class="pty1_p4"><span class="bl"><label>제54조의2</label></span> 삭제 <span class="sfon">&lt;2020. 1. 1.&gt;</span></p></div>
<div id="arDivArea"><div class="lawcon"><p><span class="bl"><label>제1조(시행일)</label></span> 이 법은</p></div></div>"""


class ParseBodyTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_body(BODY), [
            ("제54조", "휴게", "① 사용자는 휴게시간을 주어야 한다.\n② 휴게시간은 자유롭게 이용한다.")])

    def test_table_image_and_future_part(self):
        body = ('<div class="lawcon"><p><span class="bl"><label>제27조(주차장)</label></span> 다음 표에 따른다.<br /><img alt="85이하 1/75 " src="/LSW/flDownload.do?flSeq=1" /><img alt="위임행정규칙" src="/btn.svg" /></p>'
                '<p><span class="sfon">[시행일: 2027. 1. 1.] 제27조제2호</span></p></div>')
        self.assertEqual(parse_body(body), [("제27조", "주차장", "다음 표에 따른다.\n[표] 85이하 1/75")])
        self.assertEqual(partly_future(body, "2026-12-24"), {"제27조"})
        self.assertEqual(partly_future(body, "2027-01-01"), set())

    def test_start_note_is_not_text(self):
        body = ('<div class="lawcon"><p><span class="bl">제55조(휴일)</span> 휴일을 준다.</p><p>[시행일] 제55조의 개정규정은 다음 날부터 시행한다.</p>'
                '<p>1. 상시 300명 이상: 2020년 1월 1일</p></div>')
        self.assertEqual(parse_body(body), [("제55조", "휴일", "휴일을 준다.")])

    def test_articles_to_check(self):
        block = '<div class="lawcon"><p><span class="bl">제{}조</span> 내용 <span class="sfon">&lt;개정 {}&gt;</span></p></div>'
        body = (block.format(1, "2026. 6. 9.") + block.format(2, "2020. 1. 1.") +
                '<div id="arDivArea">부 칙 &lt;법률 제1호, 2026. 6. 9.&gt; 제1조(시행일) 이 법은 공포 후 1년이 경과한 날부터 시행한다.</div>')
        self.assertEqual(articles_to_check(body, "2026-12-24"), {"제1조"})
        self.assertEqual(articles_to_check(body, "2027-12-24"), set())

    def test_empty(self):
        self.assertEqual(parse_body("<html></html>"), [])
