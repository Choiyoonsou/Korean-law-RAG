"""부칙을 읽어 기준일 뒤에 시행되는 부분이 있는 개정을 찾는다."""
import re
from datetime import date, timedelta

_SUPPLEMENT = re.compile(r"부\s*칙\s*(?:\([^)]*\)\s*)?<[^>]*?(\d{4})\. ?(\d+)\. ?(\d+)\.[^>]*>")
_AFTER = re.compile(r"공포(?: ?후|한 날부터|한 날로부터|일부터|일로부터) ?(\d+) ?(년|개월|월|일)")
_FIXED = re.compile(r"(\d{4})년 ?(\d+)월 ?(\d+)일")
# 아직 시행 전인 다른 법률을 고친 부분이라 이 법의 시행일과 관계없는 상투 문구
_ROUTINE = re.compile(r"다만, 부칙 제\d+조(?:제\d+항)?에 따라 개정되는 [^.]*?시행일이 도래하지 아니한[^.]*\.?")
_UNCLEAR = re.compile(r"(?:단서|각 호) ?생략|시행일부터|시행되는 날|시행하는 날")


def iso(year, month, day):
    return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"


def _after(promulgated, amount, unit):
    year, month, day = map(int, promulgated.split("-"))
    if unit == "일":
        return (date(year, month, day) + timedelta(amount)).isoformat()
    months = month - 1 + amount * (12 if unit == "년" else 1)
    return iso(year + months // 12, months % 12 + 1, day)


def pending_amendments(supplement, as_of, since="2021-01-01"):
    """시행일 조항에 기준일 뒤의 날짜가 있거나 시행일을 알 수 없는 개정의 공포일자들."""
    marks, found = list(_SUPPLEMENT.finditer(supplement)), set()
    for mark, following in zip(marks, marks[1:] + [None]):
        promulgated = iso(*mark.groups())
        if promulgated < since:
            continue
        clause = supplement[mark.end():following.start() if following else len(supplement)]
        clause = _ROUTINE.sub("", re.split(r"제2조\s*(?:\(|부터|및|생략)", clause, maxsplit=1)[0])
        days = [_after(promulgated, int(n), unit) for n, unit in _AFTER.findall(clause)]
        days += [iso(*parts) for parts in _FIXED.findall(clause)]
        if any(day >= as_of for day in days) or _UNCLEAR.search(clause):
            found.add(promulgated)
    return found
