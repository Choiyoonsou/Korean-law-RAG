"""국가법령정보센터의 현행 법령 화면을 읽는다. 인증키가 필요 없다.

법령 전체 화면은 최근 개정이 일부만 시행됐을 때 시행 전 조문도 표시 없이 보여 준다.
조문별 화면은 오늘 시행 중인 본문을 보여 주므로, 그런 개정이 건드린 조문은 조문별 화면으로 다시 받는다.
"""
import html
import re
import time
import urllib.parse
import urllib.request

from law_rag.clean.pending import iso, pending_amendments

BASE = "https://www.law.go.kr"
_AGENT = "Mozilla/5.0 (compatible; korean-law-rag)"
_ARTICLE = re.compile(r"^제(\d+)조(?:의(\d+))?\s*(?:\((.*)\))?")
_TABLE = re.compile(r'<img(?=[^>]*\bsrc="[^"]*flDownload)[^>]*\balt="([^"]*)"[^>]*>')  # 표와 수식 그림. 버튼 그림은 뺀다
_START_NOTE = re.compile(r"\[\s*시행일\s*(?::[^\]]*)?\].*", re.S)
_NOTES = re.compile(r'<span class="sfon">.*?</span>', re.S)


def _get(url, pause):
    time.sleep(pause)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": _AGENT}), timeout=30) as reply:
        return reply.read().decode("utf-8")


def _hidden(page, name):
    match = re.search(rf'<input[^>]*\bid="{name}"[^>]*\bvalue="([^"]*)"', page)
    return html.unescape(match.group(1)) if match else ""


def fetch_current(name, pause=0.5):
    """현행판의 {name, lsi_seq, effective, body}. 그 이름의 법령이 없으면 None."""
    page = _get(f"{BASE}/{urllib.parse.quote('법령')}/{urllib.parse.quote(name)}", pause)
    found, lsi_seq, effective = _hidden(page, "lsNm"), _hidden(page, "lsiSeq"), _hidden(page, "frm_efYd")
    if re.sub(r"[\sㆍ·]", "", found) != re.sub(r"[\sㆍ·]", "", name) or not re.fullmatch(r"\d{8}", effective):
        return None
    body = _get(f"{BASE}/LSW/lsInfoR.do?lsiSeq={lsi_seq}&efYd={effective}&chrClsCd=010202", pause)
    return {"name": found, "lsi_seq": lsi_seq,
            "effective": f"{effective[:4]}-{effective[4:6]}-{effective[6:]}", "body": body}


def fetch_article(name, number, pause=0.5):
    """조문별 화면의 HTML 조각. 오늘 시행 중인 그 조문이 없으면 None."""
    main, branch = re.fullmatch(r"제(\d+)조(?:의(\d+))?", number).groups()
    query = urllib.parse.urlencode({"lsNm": name, "joNo": f"{int(main):04d}{int(branch or 0):02d}", "mode": 2,
                                    "chrClsCd": "010202"})
    page = _get(f"{BASE}/LSW/lsLinkProc.do?{query}", pause)
    if "조문정보" not in page:
        raise OSError(f"조문별 화면이 아님: {name} {number}")
    start = page.find('<div class="lawcon">')
    return page[start:].split("</div>", 1)[0] + "</div>" if start >= 0 else None


def _text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def _blocks(body):
    """부칙 앞까지의 (조문 번호, 제목, 조문 HTML)."""
    for block in body.split('id="arDivArea"', 1)[0].split('<div class="lawcon">')[1:]:
        label = re.search(r'<span class="bl">(.*?)</span>', block, re.S)
        match = _ARTICLE.match(_text(label.group(1))) if label else None
        if match:
            number = f"제{int(match[1])}조" + (f"의{int(match[2])}" if match[2] else "")
            yield number, _text(match[3] or ""), block[label.end():].split("</div>", 1)[0]


def parse_body(body):
    """화면 HTML에서 (조문 번호, 제목, 본문) 목록을 뽑는다. 삭제된 조문과 부칙은 뺀다."""
    articles = []
    for number, title, content in _blocks(body):
        content = _TABLE.sub(r"</p>[표] \1</p>", _NOTES.sub("", content))
        lines = [_text(line) for line in content.split("</p>")]
        text = "\n".join(line for line in lines if line and not re.fullmatch(r"\[표\]\s*(?:img\d*)?", line))
        text = _START_NOTE.sub("", text).strip()
        if text and text != "삭제":
            articles.append((number, title, text))
    return articles


def articles_to_check(body, as_of):
    """전체 화면의 본문이 아직 시행 전일 수 있어 조문별 화면으로 확인할 조문 번호들."""
    pending = pending_amendments(_text(body[body.find('id="arDivArea"'):]), as_of)
    found = set()
    for number, _, content in _blocks(body):
        notes = " ".join(_NOTES.findall(content))
        if pending & {iso(*parts) for parts in re.findall(r"(\d{4})\. ?(\d+)\. ?(\d+)\.", notes)}:
            found.add(number)
    return found


def with_start_note(body):
    """시행일 안내가 붙은 조문 번호들. 조문별 화면은 이 안내의 목록을 본문처럼 보여 준다."""
    return {number for number, _, content in _blocks(body) if re.search(r"\[\s*시행일", _text(content))}


def partly_future(body, as_of):
    """일부 항이나 호가 기준일 뒤에 시행되는 조문 번호들."""
    found = set()
    for number, _, content in _blocks(body):
        for note in re.findall(r"\[\s*시행일.*", _text(content)):
            days = (f"{int(y)}-{int(m):02d}-{int(d):02d}" for y, m, d in re.findall(r"(\d{4})\. ?(\d+)\. ?(\d+)\.", note))
            if any(day > as_of for day in days):
                found.add(number)
    return found
