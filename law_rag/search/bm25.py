"""형태소 단위 단어 검색(BM25)."""
import re

import bm25s
from kiwipiepy import Kiwi

# 뜻이 있는 말만 쓴다: 명사, 동사, 형용사, 어근, 외국어, 한자, 숫자. 조사와 어미는 뺀다.
KEEP = re.compile(r"^(NN|NR|VV|VA|XR|SL|SH|SN)")


def tokenize(texts, workers=16):
    kiwi = Kiwi(num_workers=workers)
    return [[t.form for t in tokens if KEEP.match(t.tag)] for tokens in kiwi.tokenize(texts)]


def search(texts, questions, k=100):
    """질문마다 [(글 순번, 점수)] k개"""
    index = bm25s.BM25()
    index.index(tokenize(texts), show_progress=False)
    found = []
    for words in tokenize(questions):
        rows, scores = index.retrieve([words], k=k, show_progress=False)
        found.append([(int(row), float(score)) for row, score in zip(rows[0], scores[0])])
    return found
