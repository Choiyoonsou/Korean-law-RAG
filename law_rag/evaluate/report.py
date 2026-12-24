"""벤치마크 점수와 진행 기록을 한 장짜리 HTML과 README용 SVG로 만든다."""
from html import escape

REPO = "https://github.com/Choiyoonsou/Korean-law-RAG"
NAMES = {
    "bm25": ("BM25", "단어 검색"), "bge-m3": ("bge-m3", "임베딩, 5.7억"),
    "arctic-ko": ("arctic-ko", "임베딩, 5.7억"), "kure-v2": ("KURE-v2", "다중 벡터, 1.5억"),
    "qwen3-4b": ("Qwen3-Embedding-4B", "임베딩, 40억"), "qwen3-8b": ("Qwen3-Embedding-8B", "임베딩, 76억"),
}


def label(name):
    """(이름, 설명)"""
    if name in NAMES:
        return NAMES[name]
    parts = name.split("+")
    title = " + ".join("재순위" if p == "rerank" else NAMES[p][0] for p in parts)
    return title, "결합 검색" if parts[-1] != "rerank" else "bge-reranker-v2-m3로 다시 정렬"


def percent(value):
    """32.5%는 33%로 (파이썬 기본 반올림은 32%)"""
    return f"{int(value * 100 + 0.5)}%"


def bars(methods, base):
    rows = []
    for name, score in methods.items():
        title, note = label(name)
        low, high = score["recall@5_95"]
        tip = f"{title}: {percent(score['recall@5'])}, 95% 구간 {percent(low)}~{percent(high)}"
        rows.append(
            f'<div class="bar{" base" if name == base else ""}" tabindex="0" data-tip="{escape(tip)}">'
            f'<span class="who"><b>{escape(title)}</b><small>{escape(note)}</small></span>'
            f'<span class="track"><i style="width:{score["recall@5"] * 100:.1f}%"></i>'
            f'<u style="left:{low * 100:.1f}%;width:{(high - low) * 100:.1f}%"></u></span>'
            f'<span class="value">{percent(score["recall@5"])}</span></div>')
    return "\n".join(rows)


def score_table(methods):
    groups = list(next(iter(methods.values()))["groups"])
    head = "".join(f"<th>{escape(h)}</th>" for h in
                   ["방법", "Recall@5", "95% 구간", "Recall@10", "nDCG@10", "MRR@10", *groups])
    body = []
    for name, s in methods.items():
        cells = [percent(s["recall@5"]), "~".join(percent(x) for x in s["recall@5_95"]), percent(s["recall@10"]),
                 f"{s['ndcg@10']:.3f}", f"{s['mrr@10']:.3f}", *(percent(s["groups"][g]) for g in groups)]
        body.append(f"<tr><th>{escape(label(name)[0])}</th>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def rank_table(methods, questions):
    names = list(methods)
    head = "<th>질문</th>" + "".join(f"<th>{escape(label(n)[0])}</th>" for n in names)
    body = []
    for q in questions:
        if not q["expected_articles"]:
            continue
        cells = ""
        for name in names:
            rank = methods[name]["first_rank"][q["id"]]
            cells += f'<td class="{"hit" if rank and rank <= 5 else "miss"}">{rank or "100위 밖"}</td>'
        body.append(f"<tr><th>{escape(q['question'])}<small>{escape(', '.join(q['expected_articles']))}</small></th>"
                    f"{cells}</tr>")
    return f'<table class="ranks"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def timeline(history, values):
    rows = []
    for step in history:
        problem = f"<p class='problem'><b>문제</b> {escape(step['problem'].format(**values))}</p>" if "problem" in step else ""
        rows.append(f"<li><h3>{escape(step['title'])}</h3><div><p>{escape(step['what'].format(**values))}</p>{problem}"
                    f"<p class='result'><b>결과</b> {escape(step['result'].format(**values))}</p>"
                    f"<a href='{REPO}/blob/main/{escape(step['link'])}'>{escape(step['link'])}</a></div></li>")
    return "".join(rows)


def svg(methods, base, questions):
    """README에 그대로 보이는 막대그래프"""
    row, left, width, top = 44, 250, 420, 62
    height = top + row * len(methods) + 34
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" width="760" height="{height}" '
           'font-family="system-ui, sans-serif" role="img">',
           f'<title>검색 방법별 Recall@5</title><rect width="760" height="{height}" fill="#ffffff"/>',
           '<text x="20" y="28" font-size="17" font-weight="600" fill="#191919">맞는 조문을 5위 안에 찾은 비율 (Recall@5)</text>',
           f'<text x="20" y="48" font-size="12.5" fill="#666666">개발용 질문 {questions}개, 임시 정답 기준. 가는 선은 95% 구간</text>']
    for i, (name, s) in enumerate(methods.items()):
        y, (title, note), (low, high) = top + i * row, label(name), s["recall@5_95"]
        size, middle = max(s["recall@5"] * width, 4), y + 20
        out += [f'<text x="20" y="{y + 18}" font-size="13.5" fill="#191919">{escape(title)}</text>',
                f'<text x="20" y="{y + 33}" font-size="11.5" fill="#666666">{escape(note)}</text>',
                f'<path d="M{left} {y + 11}h{size - 4:.1f}a4 4 0 0 1 4 4v10a4 4 0 0 1 -4 4h-{size - 4:.1f}z" '
                f'fill="{"#8c1d35" if name == base else "#c9a3ab"}"/>',
                f'<path d="M{left + low * width:.1f} {middle}H{left + high * width:.1f}" stroke="#191919" stroke-width="1.5"/>',
                f'<text x="{left + width + 24}" y="{y + 25}" font-size="14" font-weight="600" fill="#191919">'
                f'{percent(s["recall@5"])}</text>']
    out += [f'<path d="M{left} {top + 4}V{height - 30}" stroke="#999999"/>',
            f'<text x="20" y="{height - 10}" font-size="11.5" fill="#666666">진한 막대: 비교 기준 {escape(label(base)[0])}</text></svg>']
    return "\n".join(out) + "\n"
