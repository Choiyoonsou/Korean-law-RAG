"""판례가 인용한 옛 조문이 현행 조문과 같은 내용인지 비교한다."""
import re
from collections import Counter

ALIASES = {"헌법": "대한민국헌법"}
SAME, KEPT, MOVED = 0.5, 0.65, 0.7  # 두 글자 묶음이 겹치는 비율


def grams(text):
    text = re.sub(r"[^0-9A-Za-z가-힣]", "", text)
    return Counter(text[i:i + 2] for i in range(len(text) - 1))


def similarity(one, other):
    total = sum(one.values()) + sum(other.values())
    return 2 * sum((one & other).values()) / total if total else 0.0


def kept(then, now):
    """옛 조문의 내용이 현행 조문에 남아 있는 비율. 항이 늘어난 조문을 알아본다."""
    return sum((then & now).values()) / sum(then.values()) if then else 0.0


def link(number, then, now):
    """(상태, 현행 조문 번호). then과 now는 {번호: grams}, then은 판결 당시 조문이다.

    current: 같은 번호에 비슷한 내용 / moved: 다른 번호로 옮겨짐 / changed: 내용이 다르거나 없어짐 / unknown: 당시 조문을 모름
    """
    if number not in then:
        return "unknown", None
    if number in now and (similarity(then[number], now[number]) >= SAME or kept(then[number], now[number]) >= KEPT):
        return "current", number
    best = max(now, key=lambda n: similarity(then[number], now[n]), default=None)
    if best is not None and similarity(then[number], now[best]) >= MOVED:
        return "moved", best
    return "changed", None
