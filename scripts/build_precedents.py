"""판례 압축 파일을 정제해 JSONL과 요약을 만든다.

실행: python3 -m scripts.build_precedents data/raw/precedents_hf_2023.zip data/clean/precedents_v1.jsonl results/precedents_v1_stats.json
"""
import argparse
import json
import re
import zipfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from law_rag.clean.precedents import parse_precedent


def parse_part(job):
    path, names = job
    good, bad = [], []
    with zipfile.ZipFile(path) as archive:
        for name in names:
            source_id = re.sub(r"\D", "", Path(name).stem)
            try:
                good.append(parse_precedent(source_id, archive.read(name).decode("utf-8", "replace")))
            except ValueError as error:
                bad.append(str(error))
    return good, bad


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source"), parser.add_argument("output"), parser.add_argument("stats")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    with zipfile.ZipFile(args.source) as archive:
        names = sorted(n for n in archive.namelist() if n.endswith(".txt"))
    jobs = [(args.source, names[i::args.workers * 4]) for i in range(args.workers * 4)]
    rows, errors = [], Counter()
    with Pool(args.workers) as pool:
        for good, bad in pool.imap_unordered(parse_part, jobs):
            rows += good
            errors.update(bad)
    rows.sort(key=lambda r: int(r["id"]))

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    laws = Counter(law for r in rows for law in {a["law"] for a in r["articles"]})
    stats = {
        "source_files": len(names), "parsed": len(rows), "skipped": dict(sorted(errors.items())),
        "kind": dict(Counter(r["kind"] for r in rows).most_common()),
        "with_articles": sum(bool(r["articles"]) for r in rows),
        "with_issues": sum(bool(r["issues"]) for r in rows),
        "with_cited_cases": sum(bool(r["cited_cases"]) for r in rows),
        "duplicate_first_case_number": len(rows) - len({(r["court"], r["case_numbers"][0]) for r in rows}),
        "date_range": [min(r["date"] for r in rows if r["date"]), max(r["date"] for r in rows if r["date"])],
        "top_laws": dict(laws.most_common(30)),
    }
    Path(args.stats).write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
