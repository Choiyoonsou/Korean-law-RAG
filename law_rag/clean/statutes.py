"""법령 Markdown을 조문으로 나누고, 기준일에 시행 중인 판을 고른다."""
import re
from dataclasses import dataclass

_FIELD = re.compile(r"^(제목|법령ID|법령구분|공포일자|시행일자|출처): *(.*)$", re.M)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$", re.M)
_ARTICLE = re.compile(r"제(\d+)조(?:의(\d+))?\s*(?:\((.*)\))?\s*(?:<[^>]*>)?\s*$")
_ABOLISHED = re.compile(r"폐지(?:한다|함)")
_MARKS = re.compile(
    r"\s*<(?:개정|신설|삭제|전문개정|제목개정|단서|종전)[^<>]*>"
    r"|\s*<\s*\d{4}[\d.,\s]*>"
    r"|\s*\[(?:전문개정|본조신설|제목개정|종전|시행일|법률 제)[^\[\]]*\]"
)
_DELETED = re.compile(r"^삭제(?:\s*<[^>]*>)?\s*$")


def law_key(name):
    """띄어쓰기와 가운뎃점이 달라도 같은 법령이면 같은 값."""
    return re.sub(r"[\sㆍ·]", "", name)


def read_title(markdown):
    return re.search(r"^제목: *(.*)$", markdown, re.M).group(1).strip().strip("'\"")


@dataclass(frozen=True)
class Statute:
    title: str
    law_id: str
    kind: str
    promulgated: str
    effective: str
    source: str
    abolished: bool
    articles: tuple  # (조문 번호, 제목, 본문)

    @property
    def key(self):
        return law_key(self.title)


def _clean(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\\([.\-*_()\[\]<>#~])", r"\1", text)
    text = _MARKS.sub("", text)
    text = re.sub(r"</?img[^>]*>|[\u2500-\u257f]", " ", text)
    lines = (re.sub(r"[ \t\u3000]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def _split(body):
    """부칙 앞까지를 (조문 목록, 조문 밖 본문)으로 나눈다."""
    articles, loose = [], []
    marks = list(_HEADING.finditer(body))
    loose.append(body[:marks[0].start()] if marks else body)
    for mark, following in zip(marks, marks[1:] + [None]):
        heading = mark.group(2).strip()
        if re.match(r"부\s*칙", heading):
            break
        content = body[mark.end():following.start() if following else len(body)]
        match = _ARTICLE.match(heading) if len(mark.group(1)) == 5 else None
        if not match or match.group(1) == "0":
            loose.append(content)
            continue
        number = f"제{int(match.group(1))}조" + (f"의{int(match.group(2))}" if match.group(2) else "")
        articles.append((number, _clean(match.group(3) or ""), content))
    return articles, _clean("\n".join(loose))


def parse_statute(markdown):
    """법령 파일 하나를 Statute로 바꾼다. 삭제되거나 빈 조문은 뺀다."""
    parts = markdown.split("\n---", 1)
    if not markdown.startswith("---") or len(parts) != 2:
        raise ValueError("머리 정보 없음")
    head, body = parts
    meta = {key: value.strip().strip("'\"") for key, value in _FIELD.findall(head)}
    raw_articles, loose = _split(body)
    articles = []
    for number, title, content in raw_articles:
        text = _clean(content)
        if text and not _DELETED.match(content.strip()) and text != "삭제":
            articles.append((number, title, text))
    abolished = not articles and len(loose) < 400 and bool(_ABOLISHED.search(loose))
    if not articles and not abolished and loose:
        articles.append(("본문", "", loose))
    return Statute(read_title(head), meta.get("법령ID", ""), meta.get("법령구분", ""), meta.get("공포일자", ""),
                   meta.get("시행일자", ""), meta.get("출처", ""), abolished, tuple(articles))


def in_force(versions, as_of):
    """같은 법령의 여러 판 중 기준일에 시행 중인 판. 시행 전이거나 폐지됐으면 None."""
    started = [v for v in versions if v.effective and v.effective <= as_of]
    if not started:
        return None
    latest = max(started, key=lambda v: (v.effective, v.promulgated, not v.abolished))
    return None if latest.abolished else latest


def overlapping(dates, as_of):
    """개정이 겹쳐 판 하나를 고르는 것만으로 현행을 알 수 없으면 True. dates는 (공포일자, 시행일자) 목록.

    시행 전 개정이 있거나(일부 조문만 먼저 시행될 수 있다), 먼저 공포된 개정이 더 늦게 시행된 경우다.
    """
    started = [d for d in dates if d[1] <= as_of]
    return len(started) < len(dates) or bool(started) and max(d[1] for d in started) > max(started)[1]
