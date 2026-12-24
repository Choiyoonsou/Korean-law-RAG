"""판례 원문을 구역별로 나눈다. 당사자와 대리인 구역은 실명이 있어 버린다."""
import re

from .citations import parse_articles, parse_cases

_HEADER = re.compile(r"【([^】\n]{1,40})】")
_META = re.compile(r"^\[(?P<body>[^\]\n]+)\]\s*$", re.M)
_DATE = re.compile(r"(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})")
_KEEP = {"판시사항": "issues", "판결요지": "summary", "결정요지": "summary",
         "참조조문": "articles_text", "참조판례": "cases_text", "이유": "reasoning"}
_RESIDENT_NUMBER = re.compile(r"\d{6}\s*-\s*[1-4]\d{6}")
_JUDGES = re.compile(r"\n\s*(?:대법관|대법원판사|판사|재판장)\s*[가-힣○]{1,}[^\n]*(?:\n[^\n]*)?\s*$")
_JUDGES_INLINE = re.compile(r"((?:판결|결정)한다\.)\s*(?:대법관|대법원판사|판사)[^\n]{0,80}$")
_KINDS = {
    "민사": {"가", "가단", "가합", "가소", "나", "다", "다카", "라", "마", "마카", "카", "카합", "카단", "그", "재다", "민상"},
    "형사": {"고", "고단", "고합", "고정", "노", "도", "로", "모", "초", "감도", "감노", "형상", "고약"},
    "행정": {"구", "구합", "구단", "누", "두", "무", "행상", "아"},
    "가사": {"드", "드단", "드합", "르", "므", "느", "느단", "느합", "브", "스"},
    "특허": {"허", "후", "흐"},
}


def case_kind(case_number):
    match = re.search(r"\d+([가-힣]+)\d+", case_number or "")
    code = match.group(1) if match else ""
    return next((kind for kind, codes in _KINDS.items() if code in codes), "기타")


def _iso_date(match):
    year, month, day = map(int, match.groups())
    return f"{year - 2333 if year > 4000 else year:04d}-{month:02d}-{day:02d}"  # 단기는 서기로


def _squeeze(text):
    text = _RESIDENT_NUMBER.sub("[주민번호]", text)
    return re.sub(r"\n{2,}", "\n", re.sub(r"[ \t\u3000]+", " ", text)).strip()


def _sections(text):
    marks = list(_HEADER.finditer(text))
    sections = {}
    for mark, following in zip(marks, marks[1:] + [None]):
        name = _KEEP.get(re.sub(r"\s", "", mark.group(1)))
        if name:
            body = text[mark.end():following.start() if following else len(text)]
            sections[name] = (sections.get(name, "") + "\n" + body).strip()
    return sections


def parse_precedent(source_id, text):
    """판례 하나를 dict로 바꾼다. 사건번호나 본문이 없으면 ValueError."""
    title = text.strip().split("\n", 1)[0].strip()
    meta = _META.search(text)
    if not meta:
        raise ValueError("사건 정보 없음")
    cases = parse_cases(_DATE.sub(" ", meta["body"]))
    if not cases:
        raise ValueError("사건번호 없음")
    sections = _sections(text)
    if not any(sections.get(key) for key in ("issues", "summary", "reasoning")):
        raise ValueError("본문 없음")
    date = _DATE.search(meta["body"])
    articles = parse_articles(sections.get("articles_text", ""))
    return {
        "id": source_id,
        "title": title,
        "court": re.split(r"\s*\d{4}\s*\.|,", meta["body"], maxsplit=1)[0].strip(),
        "date": _iso_date(date) if date else None,
        "case_numbers": cases,
        "kind": case_kind(cases[0]),
        "issues": _squeeze(sections.get("issues", "")),
        "summary": _squeeze(sections.get("summary", "")),
        "reasoning": _squeeze(_JUDGES_INLINE.sub(r"\1", _JUDGES.sub("", sections.get("reasoning", "")))),
        "articles": [{"law": a.law, "article": a.article, "old": a.old} for a in articles],
        "cited_cases": [c for c in parse_cases(sections.get("cases_text", "")) if c not in cases],
    }
