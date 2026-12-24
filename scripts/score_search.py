"""저장한 검색 결과를 채점한다.

사용법: python -m scripts.score_search <질문.jsonl> <결과 폴더> <요약.json> [기준 방법]
"""
import json
import sys
from pathlib import Path

from law_rag.evaluate.metrics import interval, mrr, ndcg, recall

METRICS = {"recall@5": lambda f, e: recall(f, e, 5), "recall@10": lambda f, e: recall(f, e, 10),
           "ndcg@10": lambda f, e: ndcg(f, e, 10), "mrr@10": lambda f, e: mrr(f, e, 10)}


def main(questions, folder, output, base="arctic-ko"):
    questions = [json.loads(line) for line in Path(questions).read_text().splitlines()]
    questions = [q for q in questions if q["expected_articles"]]
    runs = {p.stem: json.loads(p.read_text()) for p in sorted(Path(folder).glob("*.json"))}
    if len({run["articles"] for run in runs.values() if "+" not in run["name"]}) != 1:
        sys.exit("검색한 조문 수가 서로 다름")
    each = {name: {m: [f([i for i, _ in run["found"][q["id"]]], q["expected_articles"]) for q in questions]
                   for m, f in METRICS.items()} for name, run in runs.items()}
    summary = {"questions": len(questions), "articles": max(run["articles"] for run in runs.values()), "base": base,
               "methods": {}}
    mean = lambda values: sum(values) / len(values)
    for name, scores in sorted(each.items(), key=lambda item: -mean(item[1]["recall@5"])):
        difference = [a - b for a, b in zip(scores["recall@5"], each[base]["recall@5"])]
        groups = {}
        for q, value in zip(questions, scores["recall@5"]):
            groups.setdefault(q["group"], []).append(value)
        summary["methods"][name] = {
            **{m: round(mean(v), 4) for m, v in scores.items()},
            "recall@5_95": [round(x, 4) for x in interval(scores["recall@5"])],
            "difference": round(mean(difference), 4), "difference_95": [round(x, 4) for x in interval(difference)],
            "groups": {g: round(mean(v), 4) for g, v in groups.items()}, "seconds": runs[name]["seconds"],
            "per_question": {q["id"]: round(v, 4) for q, v in zip(questions, scores["recall@5"])},
            "first_rank": {q["id"]: next((rank for rank, (item, _) in enumerate(runs[name]["found"][q["id"]], 1)
                                          if item in q["expected_articles"]), None) for q in questions}}
        s = summary["methods"][name]
        print(f"{name:28} R@5 {s['recall@5']:.3f} {s['recall@5_95']}  R@10 {s['recall@10']:.3f}  nDCG {s['ndcg@10']:.3f}"
              f"  MRR {s['mrr@10']:.3f}  차이 {s['difference']:+.3f} {s['difference_95']}  {s['groups']}")
    Path(output).write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
