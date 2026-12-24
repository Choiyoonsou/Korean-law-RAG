"""기준일에 시행 중인 법령을 조문별 JSONL로 만든다.

fetch_official_laws로 받은 법제처 현행판이 있으면 그것을 쓰고, 없으면 legalize-kr 저장소를 쓴다.
저장소를 쓴 법 중 개정이 겹쳐 현행인지 확실하지 않은 것은 confirmed=false로 표시한다.

실행: python3 -m scripts.build_statutes data/raw/legalize-kr.git data/raw/official data/clean/statutes_v1.jsonl results/statutes_v1_stats.json
"""
import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from law_rag.clean.statutes import in_force, law_key, overlapping, parse_statute, read_title
from law_rag.collect.law_history import dates, history, list_laws, read_files
from law_rag.collect.official_law import articles_to_check, parse_body, partly_future, with_start_note

RECENT = 12  # 겹치는 개정을 찾으려고 파일마다 읽는 최근 판 수


def load_config(path="configs/data.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _words(text):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", unicodedata.normalize("NFKC", re.sub(r"\[표\].*", "", text)))


def official_articles(page, checked, as_of):
    """(조문 목록, 현행인지 확실하지 않은 번호). 조문별 화면으로 받은 것이 있으면 그것으로 바꾼다."""
    articles = {item[0]: item for item in parse_body(page["body"])}
    noted = with_start_note(page["body"])
    unsure = partly_future(page["body"], as_of) - checked.keys()
    unsure |= {number for number in articles_to_check(page["body"], as_of) if number not in checked}
    for number, block in checked.items():
        whole, found = articles.pop(number, None), parse_body(block or "")
        if found:  # 본문이 같으면 표와 수식 설명이 더 나은 전체 화면 것을 쓴다
            one, other = _words(whole[2]) if whole else "", _words(found[0][2])
            same = one and (one == other or number in noted and other.startswith(one))
            articles[number] = whole if same else found[0]
        unsure |= partly_future(block or "", as_of)
    return sorted(articles.values(), key=lambda item: [int(n) for n in re.findall(r"\d+", item[0])]), unsure


def choose(job):
    """법령 하나를 (이름, 법령 또는 None, 겹침 여부)로 바꾼다."""
    repo, as_of, key, names_by_file = job
    texts = []
    for names in names_by_file:
        found = list(read_files(repo, names[:RECENT]).values())
        if not any(dates(text)[1] <= as_of for text in found):
            found = list(read_files(repo, names).values())
        texts += found
    law = in_force([parse_statute(text) for text in texts if dates(text)[1] <= as_of], as_of)
    return key, law, overlapping([dates(text) for text in texts], as_of)


def choose_all(repo, config, workers=16):
    commit = config["laws_commit"]
    paths = list_laws(repo, commit)
    texts = read_files(repo, [f"{commit}:{p}" for p in paths])
    commits = history(repo, commit, paths)
    groups = defaultdict(list)
    for path in paths:
        groups[law_key(read_title(texts[f"{commit}:{path}"]))].append([f"{c}:{path}" for c in commits[path]])
    with Pool(workers) as pool:
        return pool.map(choose, [(repo, config["as_of"], key, files) for key, files in groups.items()], chunksize=4)


def main():
    parser = argparse.ArgumentParser()
    for name in ("repo", "official", "output", "stats"):
        parser.add_argument(name)
    args = parser.parse_args()
    config = load_config()

    rows, laws = [], Counter()
    for key, law, overlaps in sorted(choose_all(args.repo, config)):
        saved = Path(args.official) / f"{key}.json"
        page = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else None
        if page:
            title, effective, origin = page["name"], page["effective"], "official"
            if effective > config["as_of"]:
                raise SystemExit(f"기준일 뒤의 판: {title} {effective}")
            checks = Path(f"{args.official}_articles") / f"{key}.json"
            checked = json.loads(checks.read_text(encoding="utf-8")) if checks.exists() else {}
            articles, unsure = official_articles(page, checked, config["as_of"])
        elif law:
            title, effective, articles = law.title, law.effective, law.articles
            origin = "mirror_overlapping" if overlaps else "mirror"
            unsure = {number for number, _, _ in articles} if overlaps else set()
        else:
            laws["excluded"] += 1
            continue
        laws[origin] += 1
        for number, heading, text in articles:
            rows.append({
                "id": f"{key} {number}", "law": title, "law_key": key, "article": number, "title": heading, "text": text,
                "effective": effective, "confirmed": number not in unsure, "origin": origin,
                "source": f"https://www.law.go.kr/법령/{key}",
            })

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    stats = {"laws_commit": config["laws_commit"], "as_of": config["as_of"], "laws": dict(sorted(laws.items())),
             "articles": len(rows), "unconfirmed_articles": sum(not row["confirmed"] for row in rows)}
    Path(args.stats).write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
