"""조문을 검색용 글로 바꾼다. 모든 검색 방법이 같은 글을 쓴다."""
import json


def as_text(row):
    title = f"({row['title']})" if row["title"] else ""
    return f"{row['law']} {row['article']}{title}\n{row['text']}"


def load_articles(path):
    """(조문 번호 목록, 검색용 글 목록)"""
    ids, texts = [], []
    with open(path, encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            ids.append(row["id"])
            texts.append(as_text(row))
    return ids, texts
