"""여러 검색 결과를 순위로 합친다."""


def rrf(rankings, k=60):
    """Reciprocal Rank Fusion: 순위가 높을수록 큰 점수(1 / (k + 순위))를 주고 더한다."""
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0) + 1 / (k + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))
