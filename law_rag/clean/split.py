"""판례를 학습용, 개발용, 최종 평가용으로 나눈다."""
import hashlib
import re
from collections import defaultdict


def _bucket(name):
    return int(hashlib.sha256(name.encode()).hexdigest(), 16) % 1000


def split(rows, dev=30, test=100):
    """{판례 번호: train/dev/test/excluded}. dev와 test는 1000 중 몇인지.

    사건번호나 판결요지가 같은 판례는 한 묶음으로 같은 쪽에 둔다. 참조판례로 이어진 묶음을 모두 합치면 하나의 큰
    덩어리가 되므로, 평가 쪽 판례와 직접 이어진(인용하거나 인용된) 학습 판례를 excluded로 뺀다.
    """
    parent = {row["id"]: row["id"] for row in rows}

    def root(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    first, by_case = {}, defaultdict(set)
    for row in rows:
        summary = re.sub(r"\s", "", row["summary"] or "")
        marks = [("case", c) for c in row["case_numbers"]] + ([("summary", summary)] if len(summary) >= 30 else [])
        for mark in marks:
            one, other = sorted((root(row["id"]), root(first.setdefault(mark, row["id"]))))
            parent[other] = one
        for case in row["case_numbers"]:
            by_case[case].add(row["id"])

    side = {}
    for row in rows:
        bucket = _bucket(root(row["id"]))
        side[row["id"]] = "test" if bucket < test else "dev" if bucket < test + dev else "train"
    drop = set()
    for row in rows:
        for case in row["cited_cases"]:
            for other in by_case.get(case, ()):
                pair = (row["id"], other)
                if {side[i] for i in pair} & {"dev", "test"}:
                    drop.update(i for i in pair if side[i] == "train")
    for item in drop:
        side[item] = "excluded"
    return side
