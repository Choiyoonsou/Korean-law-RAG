"""법령, 조문 연결, 판례 분할 결과를 검사한다. 문제가 있으면 1로 끝난다.

실행: python3 -m scripts.check_statutes data/clean questions/dev_v1.jsonl
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from scripts.build_statutes import load_config

MIN_LAWS, MIN_ARTICLES, MIN_TARGET_RATE = 5_500, 190_000, 0.75
CORE = {"주택임대차보호법": 38, "상가건물임대차보호법": 25, "근로기준법": 120, "민법": 1_100, "민사소송법": 500, "민사집행법": 300}
LEAST_SPLIT = {"train": 40_000, "dev": 1_500, "test": 6_000}
LEFTOVER = re.compile(r"위임행정규칙$|\[\s*시행일|<(?:개정|신설|삭제)|\*\*|</?(?:img|span|p|a)\b|&(?:lt|gt|amp|nbsp);|[\u2500-\u257f]")


def rows(path):
    with open(path, encoding="utf-8") as f:
        yield from map(json.loads, f)


def main(folder, questions):
    folder, as_of, problems = Path(folder), load_config()["as_of"], []
    ids, unsure, per_law, leftover = set(), set(), Counter(), 0
    for row in rows(folder / "statutes_v1.jsonl"):
        if row["id"] in ids:
            problems.append(f"조문 중복: {row['id']}")
        if not row["text"].strip():
            problems.append(f"본문 없음: {row['id']}")
        if not "1945" <= row["effective"] <= as_of:
            problems.append(f"시행일 이상: {row['id']} {row['effective']}")
        ids.add(row["id"])
        per_law[row["law_key"]] += 1
        leftover += bool(LEFTOVER.search(row["text"]))
        if not row["confirmed"]:
            unsure.add(row["id"])
    if len(per_law) < MIN_LAWS or len(ids) < MIN_ARTICLES:
        problems.append(f"법령 부족: 법 {len(per_law)}, 조문 {len(ids)}")
    if leftover > len(ids) * 0.001:
        problems.append(f"지워지지 않은 표시: {leftover}")
    problems += [f"조문 부족: {law} {per_law[law]}" for law, least in CORE.items() if per_law[law] < least]

    total = linked = 0
    for row in rows(folder / "links_v1.jsonl"):
        total += 1
        targets = [link["target"] for link in row["links"] if link["target"]]
        linked += bool(targets)
        problems += [f"없거나 불확실한 조문에 연결: {row['id']} {t}" for t in targets if t not in ids or t in unsure]
    if linked < total * MIN_TARGET_RATE:
        problems.append(f"현행 조문에 연결된 판례 부족: {linked}/{total}")

    side = json.loads((folder / "split_v1.json").read_text(encoding="utf-8"))
    cases, summaries, precedents = {}, {}, []
    problems += [f"분할이 비었거나 작음: {name}" for name, least in LEAST_SPLIT.items() if Counter(side.values())[name] < least]
    for row in rows(folder / "precedents_v1.jsonl"):
        precedents.append((row["id"], row["cited_cases"]))
        summary = re.sub(r"\s", "", row["summary"] or "")
        if len(summary) >= 30:
            summaries.setdefault(summary, set()).add(side[row["id"]])
        for case in row["case_numbers"]:
            cases.setdefault(case, set()).add(side[row["id"]])
    problems += [f"같은 사건이 양쪽에 있음: {c}" for c, s in cases.items() if "train" in s and s & {"dev", "test"}]
    problems += [f"같은 판결요지가 양쪽에 있음: {s[:30]}" for s, sides in summaries.items() if "train" in sides and sides & {"dev", "test"}]
    for item, cited in precedents:
        for case in cited:
            sides = cases.get(case, set())
            if side[item] == "train" and sides & {"dev", "test"} or side[item] in ("dev", "test") and "train" in sides:
                problems.append(f"학습용과 평가용이 이어짐: {item} {case}")

    asked = list(rows(questions))
    if len({q["id"] for q in asked}) != len(asked) or len({q["question"] for q in asked}) != len(asked):
        problems.append("질문 중복")
    problems += [f"정답 유무가 분류와 다름: {q['id']}" for q in asked if bool(q["expected_articles"]) == (q["group"] == "답할 수 없음")]
    problems += [f"질문의 조문이 없음: {q['id']} {a}" for q in asked for a in q["expected_articles"] if a not in ids]
    print(f"법 {len(per_law)}개, 조문 {len(ids)}개 (현행 확인 {len(ids) - len(unsure)}), 남은 표시 {leftover}, "
          f"조문에 연결된 판례 {linked}/{total}, 질문 {len(asked)}개")
    print("\n".join(problems[:20]))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
