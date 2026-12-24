"""민사 판례가 인용한 조문을 현행 조문에 연결한다.

판결일에 시행 중이던 판의 본문과 현행 본문을 비교한다. "구 ○○법"으로 인용한 조문은 어느 판인지 알 수 없으므로
판결 전 10년 동안의 모든 판에서 결과가 같을 때만 연결한다. 현행인지 확실하지 않은 조문에는 연결하지 않는다.

실행: python3 -m scripts.link_articles data/raw/legalize-kr.git data/clean/precedents_v1.jsonl data/clean/statutes_v1.jsonl data/clean/links_v1.jsonl results/links_v1_stats.json
"""
import argparse
import json
from collections import Counter, defaultdict
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from law_rag.clean.links import ALIASES, grams, link
from law_rag.clean.statutes import law_key, parse_statute, read_title
from law_rag.collect.law_history import dates, history, list_laws, read_files
from scripts.build_statutes import load_config


def link_law(job):
    """법령 하나를 인용한 (판결일, 조문, 옛 법 여부)마다 연결 결과를 구한다."""
    repo, key, names, current, wanted = job
    texts = read_files(repo, names)
    versions = sorted((*reversed(dates(text)), name) for name, text in texts.items())
    now = {number: grams(text) for number, text in current.items()}

    @lru_cache(maxsize=None)
    def articles(name):
        return {number: text for number, _, text in parse_statute(texts[name]).articles}

    @lru_cache(maxsize=None)
    def compare(number, text):
        return link(number, {number: grams(text)}, now)

    def result(name, number):
        text = articles(name).get(number)
        return compare(number, text) if text else ("unknown", None)

    found = {}
    for date, number, old in wanted:
        started = [v for v in versions if v[0] and v[0] <= date]
        if not started:
            found[key, date, number, old] = ("unknown", None)
            continue
        window = [v for v in started if v[0] >= f"{int(date[:4]) - 10}{date[4:]}"] if old else []
        before = started[:len(started) - len(window)][-1:] if old else started[-1:]
        results = {result(name, number) for _, _, name in before + window}
        found[key, date, number, old] = results.pop() if len(results) == 1 else ("unknown", None)
    return found


def main():
    parser = argparse.ArgumentParser()
    for name in ("repo", "precedents", "statutes", "output", "stats"):
        parser.add_argument(name)
    args = parser.parse_args()
    commit = load_config()["laws_commit"]

    current, unsure = defaultdict(dict), set()
    with open(args.statutes, encoding="utf-8") as f:
        for row in map(json.loads, f):
            current[row["law_key"]][row["article"]] = row["text"]
            if not row["confirmed"]:
                unsure.add(row["id"])
    cites, wanted = [], defaultdict(set)
    with open(args.precedents, encoding="utf-8") as f:
        for row in map(json.loads, f):
            if row["kind"] != "민사":
                continue
            for a in row["articles"]:
                key = ALIASES.get(law_key(a["law"]), law_key(a["law"]))
                cites.append((row["id"], key, row["date"] or "", a["article"], a["old"]))
                if key in current:
                    wanted[key].add((row["date"] or "", a["article"], a["old"]))

    paths = list_laws(args.repo, commit)
    texts = read_files(args.repo, [f"{commit}:{p}" for p in paths])
    files = defaultdict(list)
    for path in paths:
        key = law_key(read_title(texts[f"{commit}:{path}"]))
        if key in wanted:
            files[key].append(path)
    commits = history(args.repo, commit, [p for group in files.values() for p in group])
    jobs = [(args.repo, key, [f"{c}:{p}" for p in files[key] for c in commits[p]], current[key], sorted(wanted[key]))
            for key in sorted(wanted, key=lambda k: -len(wanted[k]))]
    found = {}
    with Pool(16) as pool:
        for part in pool.imap_unordered(link_law, jobs):
            found.update(part)

    counts, by_precedent = Counter(), defaultdict(list)
    for precedent, key, date, number, old in cites:
        status, target = found.get((key, date, number, old), ("no_law", None))
        if target and f"{key} {target}" in unsure:
            status, target = "unconfirmed", None
        counts[status] += 1
        by_precedent[precedent].append({"cited": f"{key} {number}", "status": status,
                                        "target": f"{key} {target}" if target else None})
    with open(args.output, "w", encoding="utf-8") as f:
        f.writelines(json.dumps({"id": i, "links": links}, ensure_ascii=False) + "\n" for i, links in by_precedent.items())
    stats = {"citations": len(cites), **dict(counts.most_common()), "precedents": len(by_precedent),
             "precedents_with_target": sum(any(l["target"] for l in links) for links in by_precedent.values())}
    Path(args.stats).write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
