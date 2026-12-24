"""legalize-kr git 저장소에서 법령 파일과 과거 판을 읽는다."""
import re
import subprocess
from collections import defaultdict

_DATES = {name: re.compile(rf"^{name}: *'?([\d-]*)", re.M) for name in ("공포일자", "시행일자")}


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", *args],
                          input=data, stdout=subprocess.PIPE, check=True).stdout


def list_laws(repo, commit):
    names = git(repo, "ls-tree", "-r", "--name-only", commit, "kr").decode().split("\n")
    return [name for name in names if name.endswith(".md")]


def read_files(repo, names):
    """'커밋:경로' 목록의 내용을 한 번에 읽어 {이름: 내용}으로 돌려준다."""
    if not names:
        return {}
    output, position, texts = git(repo, "cat-file", "--batch", data="\n".join(names).encode() + b"\n"), 0, {}
    for name in names:
        end = output.index(b"\n", position)
        size = int(output[position:end].rsplit(b" ", 1)[1])
        texts[name] = output[end + 1:end + 1 + size].decode("utf-8")
        position = end + 1 + size + 1
    return texts


def history(repo, commit, paths):
    """경로마다 그 파일을 바꾼 커밋을 최신순으로 모은다."""
    wanted, commits, current = set(paths), defaultdict(list), None
    log = git(repo, "log", "--format=%x01%H", "--name-only", "--no-renames", "--diff-filter=AM", commit, "--", "kr")
    for line in log.decode().split("\n"):
        if line.startswith("\x01"):
            current = line[1:]
        elif line in wanted:
            commits[line].append(current)
    return commits


def dates(markdown):
    """(공포일자, 시행일자). 없으면 빈 문자열."""
    head = markdown[:markdown.find("\n---", 3)]
    found = (_DATES[name].search(head) for name in ("공포일자", "시행일자"))
    return tuple(match.group(1) if match else "" for match in found)
