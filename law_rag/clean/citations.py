"""참조조문과 참조판례 문자열에서 조문과 사건번호를 뽑는다."""
import re
from dataclasses import dataclass

_LETTERS = "가나다라마바사아자차카타파하"  # 항목 번호. "구"는 옛 법 표시라 넣지 않는다
_PAREN = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|（[^（）]*）")
_BELOW_ARTICLE = re.compile(r"제\s*\d+\s*(?:항|호|목)(?:\s*의\s*\d+)?|각\s*(?:항|호|목)|(?<![가-힣])[가-하]?(?:항|호|목)(?![가-힣])|(?<![가-힣])(?:단서|본문|전문|전단|후단|별표)(?![가-힣])")
_ITEM = re.compile(
    r"(?P<law>[가-힣][가-힣ㆍ·\s]*?(?:법률|법|시행령|령|규칙|규정|규약|헌법))\s*(?=제\s*\d+\s*조|부칙)"
    r"|(?P<appendix>부칙)"
    r"|제\s*(?P<article>\d+)\s*조(?:\s*의\s*(?P<sub>\d+))?"
)
_SAME = re.compile(r"^(?:같은|동|위)\s*(?:법률|법)\s*(?P<rest>시행령|시행규칙)?$")
_CASE = re.compile(r"(?<!\d)(\d{2}|\d{4})\s?([가-힣]{1,3})\s?(\d{1,7})(?!\d)")


@dataclass(frozen=True)
class Article:
    law: str
    article: str
    old: bool  # "구 ○○법"처럼 옛 법으로 적힌 것


def _strip_parens(text):
    previous = None
    while previous != text:
        previous, text = text, _PAREN.sub(" ", text)
    return text


def _clean_law(raw):
    name = re.sub(r"\s+", " ", raw).strip()
    name = re.sub(rf"^(?:[{_LETTERS}]\s+)+(?=[가-힣]{{2}})", "", name)
    name = re.sub(r"^(?:(?:및|각|내지|부터|또는)\s+)+", "", name)
    old = bool(re.match(r"^구\s*(?=[가-힣])", name)) and not name.startswith("구역")
    if old:
        name = re.sub(r"^구\s*", "", name)
    return re.sub(r"(?<=[법률])\s*(시행령|시행규칙)$", r" \1", name), old


def parse_articles(text):
    """참조조문 문자열에서 중복 없는 Article 목록을 나온 순서대로 돌려준다. 부칙은 뺀다."""
    text = _BELOW_ARTICLE.sub(" , ", _strip_parens(text))
    text = re.sub(rf"(?<![가-힣])[{_LETTERS}]\s*\.", " / ", text)
    found, law, base, old, in_appendix = {}, None, None, False, False
    for item in _ITEM.finditer(text):
        if item["law"]:
            name, is_old = _clean_law(item["law"])
            same = _SAME.match(name)
            if same:
                if base is None:
                    law = None
                    continue
                old = old or is_old
                law = f"{base} {same['rest']}" if same["rest"] else base
            else:
                law, old = name, is_old
                base = re.sub(r"\s*(?:시행령|시행규칙)$", "", name)
            in_appendix = False
        elif item["appendix"]:
            in_appendix = True
        elif law and not in_appendix:
            number = f"제{int(item['article'])}조" + (f"의{int(item['sub'])}" if item["sub"] else "")
            found.setdefault((law, number), Article(law, number, old))
    return list(found.values())


def parse_cases(text):
    """사건번호를 '98다7001' 형식으로 돌려준다."""
    return list(dict.fromkeys("".join(m) for m in _CASE.findall(text)))
