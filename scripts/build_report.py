"""점수와 진행 기록으로 docs/index.html과 docs/benchmark.svg를 만든다.

사용법: python -m scripts.build_report <점수.json> <질문.jsonl> [만들 폴더]
제목과 해석 문장은 docs/report_text.json에 있다.
"""
import json
import sys
from pathlib import Path
from string import Template

from law_rag.evaluate import report


def main(scores, questions, output="docs"):
    scores = json.loads(Path(scores).read_text())
    questions = [json.loads(line) for line in Path(questions).read_text().splitlines()]
    stats = {name: json.loads(Path(f"results/{name}_v1_stats.json").read_text())
             for name in ["precedents", "statutes", "links", "split"]}
    text = json.loads(Path("docs/report_text.json").read_text())
    methods, count = scores["methods"], lambda n: f"{n:,}"
    shown = {name.replace("-", "_"): report.percent(s["recall@5"]) for name, s in methods.items() if "+" not in name}
    shown["civil_best"] = report.percent(max(s["groups"]["민사"] for s in methods.values()))
    text = {key: value.format(**shown) for key, value in text.items()}
    split = stats["split"]
    values = {
        "parsed": count(stats["precedents"]["parsed"]), "skipped": count(sum(stats["precedents"]["skipped"].values())),
        "citations": count(stats["links"]["citations"]), "changed": count(stats["links"]["changed"]),
        "linked": count(stats["links"]["current"] + stats["links"]["moved"]),
        **{side: count(split["all"][side]) for side in ["train", "dev", "test"]},
        "articles": count(scores["articles"]), "methods": len(methods), "benchmark": text["benchmark"]}
    page = Template(Path("docs/template.html").read_text()).substitute(
        headline=text["headline"], lead=text["lead"], verdict=text["verdict"], repo=report.REPO,
        articles=values["articles"], questions=scores["questions"], unconfirmed=count(stats["statutes"]["unconfirmed_articles"]),
        lease=split["임대차"]["train"], labor=split["근로"]["train"], bars=report.bars(methods, scores["base"]),
        scores=report.score_table(methods), ranks=report.rank_table(methods, questions),
        steps=report.timeline(json.loads(Path("docs/history.json").read_text()), values))
    Path(output).mkdir(exist_ok=True)
    (Path(output) / "index.html").write_text(page)
    (Path(output) / "benchmark.svg").write_text(report.svg(methods, scores["base"], scores["questions"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
