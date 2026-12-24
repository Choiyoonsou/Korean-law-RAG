"""한 검색 방법으로 질문마다 상위 100개 조문을 찾아 data/runs/에 저장한다.

사용법: python -m scripts.run_search <bm25|모델 이름|이름+이름|이름+이름+rerank> <질문.jsonl> [--limit N] [--device cuda:0]
'a+b'는 이미 저장한 두 결과를 순위로 합치고, '+rerank'는 합친 상위 50개를 다시 정렬한다.
"""
import argparse
import json
import time
from pathlib import Path

from law_rag.search.documents import load_articles

RERANK_TOP = 50


def combine(name, questions, ids, texts, config, folder, device):
    from law_rag.search.combine import rrf

    parts = name.split("+")
    runs = [json.loads((folder / f"{part}.json").read_text())["found"] for part in parts if part != "rerank"]
    merged = {q["id"]: rrf([[item for item, _ in run[q["id"]]] for run in runs])[:100] for q in questions}
    if parts[-1] != "rerank":
        return {key: [(item, None) for item in items] for key, items in merged.items()}
    import torch
    from sentence_transformers import CrossEncoder

    text = dict(zip(ids, texts))
    model = CrossEncoder(config["reranker"]["repo"], revision=config["reranker"]["revision"], device=device,
                         max_length=config["max_tokens"], activation_fn=torch.nn.Identity(),
                         model_kwargs={"dtype": torch.float32})
    found = {}
    for q in questions:
        items = merged[q["id"]][:RERANK_TOP]
        scores = model.predict([(q["question"], text[item]) for item in items], batch_size=16, show_progress_bar=False)
        found[q["id"]] = sorted(((item, float(s)) for item, s in zip(items, scores)), key=lambda pair: -pair[1])
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("questions", type=Path)
    parser.add_argument("--articles", type=Path, default=Path("data/clean/statutes_v1.jsonl"))
    parser.add_argument("--limit", type=int, help="시험용: 조문 앞 N개와 예상 조문만 쓴다")
    parser.add_argument("--part", help="예: 2/4. 조문을 나눠 여러 GPU에서 돌린다. 모두 끝나면 --merge로 합친다")
    parser.add_argument("--merge", type=int, help="나눈 결과 N개를 합친다")
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()

    config = json.loads(Path("configs/search_models.json").read_text())
    questions = [json.loads(line) for line in args.questions.read_text().splitlines()]
    ids, texts = load_articles(args.articles)
    folder = Path("data/runs") / args.questions.stem
    if args.limit:
        folder = folder.with_name(folder.name + "_trial")
        wanted = {a for q in questions for a in q["expected_articles"]}
        keep = [i for i, item in enumerate(ids) if i < args.limit or item in wanted]
        ids, texts = [ids[i] for i in keep], [texts[i] for i in keep]
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{args.name}.json"
    if args.merge:
        parts = [json.loads((folder / "parts" / f"{args.name}.{n}.json").read_text()) for n in range(args.merge)]
        if sum(part["articles"] for part in parts) != len(ids):
            raise SystemExit("조각을 합친 조문 수가 전체와 다름")
        found = {q["id"]: sorted((hit for part in parts for hit in part["found"][q["id"]]), key=lambda hit: -hit[1])[:100]
                 for q in questions}
        target.write_text(json.dumps({"name": args.name, "articles": len(ids), "found": found,
                                      "seconds": round(sum(part["seconds"] for part in parts), 1)}, ensure_ascii=False))
        return
    if args.part and (args.name == "bm25" or "+" in args.name):
        parser.error("--part는 임베딩 모델에만 쓴다")
    if args.part:
        number, count = map(int, args.part.split("/"))
        ids, texts = ids[number - 1::count], texts[number - 1::count]
        (folder / "parts").mkdir(exist_ok=True)
        target = folder / "parts" / f"{args.name}.{number - 1}.json"

    start = time.time()
    if "+" in args.name:
        found = combine(args.name, questions, ids, texts, config, folder, args.device)
    else:
        asked = [q["question"] for q in questions]
        if args.name == "bm25":
            from law_rag.search.bm25 import search
            rows = search(texts, asked)
        else:
            from law_rag.search.embedding import load, search
            model = load(config[args.name], config["max_tokens"], args.device)
            start, shown = time.time(), [0]

            def progress(done):
                if done - shown[0] >= 10000 or done == len(texts):
                    shown[0] = done
                    print(f"{args.name}: {done}/{len(texts)}, {time.time() - start:.0f}초", flush=True)

            rows = search(model, config[args.name], texts, asked, config["max_tokens"], progress=progress)
        found = {q["id"]: [(ids[row], score) for row, score in hits] for q, hits in zip(questions, rows)}
    output = {"name": args.name, "articles": len(ids), "seconds": round(time.time() - start, 1), "found": found}
    target.write_text(json.dumps(output, ensure_ascii=False))
    print(f"{args.name}: 끝, {output['seconds']}초")


if __name__ == "__main__":
    main()
