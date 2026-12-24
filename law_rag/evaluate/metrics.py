"""검색 점수. 정답은 조문 번호 목록, 결과는 순위대로 늘어놓은 조문 번호 목록이다."""
import math
import random


def recall(found, expected, k):
    return len(set(found[:k]) & set(expected)) / len(set(expected))


def ndcg(found, expected, k):
    expected = set(expected)
    gain = sum(1 / math.log2(rank + 1) for rank, item in enumerate(found[:k], 1) if item in expected)
    return gain / sum(1 / math.log2(rank + 1) for rank in range(1, min(len(expected), k) + 1))


def mrr(found, expected, k):
    return next((1 / rank for rank, item in enumerate(found[:k], 1) if item in expected), 0.0)


def interval(values, rounds=10000, seed=0):
    """평균의 95% 부트스트랩 구간. 짝지은 비교는 문항별 차이를 넣는다."""
    rng, n = random.Random(seed), len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(rounds))
    return means[int(rounds * 0.025)], means[int(rounds * 0.975) - 1]
