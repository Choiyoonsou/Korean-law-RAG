"""정제한 판례가 쓸 만한지 검사한다. 문제가 있으면 1로 끝난다."""
import json
import re
import sys

MIN_ROWS, MIN_ARTICLE_RATE, MAX_BAD_LAW_RATE = 80_000, 0.80, 0.001
BAD_LAW = re.compile(r"^(?:항|호|목|구|및|각|단서|내지|부터)\s")
RESIDENT_NUMBER = re.compile(r"\d{6}\s*-\s*[1-4]\d{6}")


def main(path):
    ids, rows, with_articles, laws, bad_laws, problems = set(), 0, 0, 0, 0, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            rows += 1
            ids.add(row["id"])
            with_articles += bool(row["articles"])
            laws += len(row["articles"])
            bad_laws += sum(bool(BAD_LAW.match(a["law"])) for a in row["articles"])
            if RESIDENT_NUMBER.search(line):
                problems.append(f"주민번호 형식: {row['id']}")
            if row["date"] and not "1945" <= row["date"][:4] <= "2030":
                problems.append(f"날짜 이상: {row['id']} {row['date']}")
    if rows < MIN_ROWS:
        problems.append(f"판례 수 부족: {rows}")
    if len(ids) != rows:
        problems.append(f"번호 중복: {rows - len(ids)}건")
    if with_articles < rows * MIN_ARTICLE_RATE:
        problems.append(f"조문 있는 판례 비율 부족: {with_articles}/{rows}")
    if bad_laws > laws * MAX_BAD_LAW_RATE:
        problems.append(f"이상한 법령명: {bad_laws}/{laws}")
    print(f"판례 {rows}건, 조문 있음 {with_articles}건, 이상한 법령명 {bad_laws}/{laws}")
    print("\n".join(problems[:20]))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
