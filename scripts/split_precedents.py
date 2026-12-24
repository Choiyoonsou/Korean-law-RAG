"""판례를 나눠 data/clean/split_v1.json으로 저장한다.

실행: python3 -m scripts.split_precedents data/clean/precedents_v1.jsonl data/clean/links_v1.jsonl data/clean/split_v1.json results/split_v1_stats.json
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from law_rag.clean.split import split


def main():
    parser = argparse.ArgumentParser()
    for name in ("precedents", "links", "output", "stats"):
        parser.add_argument(name)
    args = parser.parse_args()
    keep = ("id", "case_numbers", "cited_cases", "summary", "kind")
    with open(args.precedents, encoding="utf-8") as f:
        rows = [{k: r[k] for k in keep} for r in map(json.loads, f)]
    side = split(rows)
    with open(args.links, encoding="utf-8") as f:
        targets = {r["id"]: {l["target"] for l in r["links"] if l["target"]} for r in map(json.loads, f)}

    counts, usable, focus = Counter(side.values()), Counter(), defaultdict(Counter)
    for row in rows:
        found = targets.get(row["id"], ())
        if row["kind"] == "민사" and row["summary"] and found:
            usable[side[row["id"]]] += 1
            for name, words in (("임대차", ("임대차보호법",)), ("근로", ("근로기준법", "퇴직급여", "최저임금법"))):
                focus[name][side[row["id"]]] += any(w in t for t in found for w in words)
    Path(args.output).write_text(json.dumps(side), encoding="utf-8")
    stats = {"all": counts, "civil_with_summary_and_article": usable, **focus}
    Path(args.stats).write_text(json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
