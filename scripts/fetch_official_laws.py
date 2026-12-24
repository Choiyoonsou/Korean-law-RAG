"""민사 판례가 인용했거나 집중 분야인 법의 현행판을 법제처에서 받는다. 이미 받은 것은 건너뛴다.

아직 시행 전일 수 있는 조문은 조문별 화면으로 한 번 더 받아 <저장 위치>_articles에 둔다.

실행: python3 -m scripts.fetch_official_laws data/raw/legalize-kr.git data/clean/precedents_v1.jsonl data/raw/official
"""
import argparse
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from law_rag.clean.statutes import law_key
from law_rag.collect.official_law import articles_to_check, fetch_article, fetch_current, parse_body
from scripts.build_statutes import choose_all, load_config


def squeeze(text):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", unicodedata.normalize("NFKC", text))


def uncertain(page, law, as_of):
    """조문별 화면으로 확인할 조문. 시행 전 개정이 있는 법은 저장소의 시행 중인 판과 다른 조문도 넣는다."""
    numbers = articles_to_check(page["body"], as_of)
    whole = {number: squeeze(text) for number, _, text in parse_body(page["body"])}
    mirror = {number: squeeze(text) for number, _, text in law.articles if number.startswith("제")}
    if numbers:
        numbers |= {n for n in whole.keys() | mirror.keys() if whole.get(n) != mirror.get(n)}
    return numbers | (mirror.keys() - whole.keys())


def main():
    parser = argparse.ArgumentParser()
    for name in ("repo", "precedents", "output"):
        parser.add_argument(name)
    args = parser.parse_args()
    config, output = load_config(), Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    cited = set()
    with open(args.precedents, encoding="utf-8") as f:
        for row in map(json.loads, f):
            if row["kind"] == "민사":
                cited.update(law_key(a["law"]) for a in row["articles"])
    checks = Path(f"{output}_articles")
    checks.mkdir(exist_ok=True)
    wanted = [(key, law) for key, law, _ in choose_all(args.repo, config)
              if law and (key in cited or any(word in key for word in config["focus_laws"]))]
    todo = [(key, law.title) for key, law in wanted if not (output / f"{key}.json").exists()]
    print(f"필요 {len(wanted)}개, 받을 것 {len(todo)}개", flush=True)

    def save(item):
        key, title = item
        try:
            page = fetch_current(title)
        except OSError as error:
            return f"실패 {title}: {error}"
        if not page:
            return f"없음 {title}"
        (output / f"{key}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")

    with ThreadPoolExecutor(3) as pool:
        problems = [message for message in pool.map(save, todo) if message]
    print(f"완료, 문제 {len(problems)}개")
    print("\n".join(problems))

    tasks, saved = [], {}
    for key, law in wanted:
        if not (output / f"{key}.json").exists():
            continue
        page, path = json.loads((output / f"{key}.json").read_text(encoding="utf-8")), checks / f"{key}.json"
        saved[key] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        tasks += [(key, page["name"], n) for n in sorted(uncertain(page, law, config["as_of"]) - saved[key].keys())]
    print(f"조문별로 확인할 것 {len(tasks)}개", flush=True)

    def check(task):
        try:
            return task, fetch_article(task[1], task[2]), None
        except OSError as error:
            return task, None, error

    failed = []
    with ThreadPoolExecutor(4) as pool:
        for (key, _, number), found, error in pool.map(check, tasks):
            if error:
                failed.append(f"실패 {key} {number}: {error}")
            else:
                saved[key][number] = found
    for key, articles in saved.items():
        (checks / f"{key}.json").write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
    print(f"조문 확인 완료, 실패 {len(failed)}개")
    print("\n".join(failed[:20]))


if __name__ == "__main__":
    main()
