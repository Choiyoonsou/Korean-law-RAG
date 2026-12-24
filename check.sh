#!/usr/bin/env bash
# 이 프로젝트의 모든 검사를 실행한다. 하나라도 실패하면 실패로 끝난다.
# 다른 파이썬을 쓰려면: PYTHON=/경로/python ./check.sh
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")" || exit 1
PYTHON="${PYTHON:-python3}"
fail=0
step() { local name="$1"; shift; if "$@"; then echo "통과: $name"; else echo "실패: $name"; fail=1; fi; }

secrets_absent() {
  local found
  found=$(git ls-files -co --exclude-standard -z 2>/dev/null | xargs -0 -r grep -lIiE \
    "(sk-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)|(api_?key|secret|token|password)[\"']?\s*[:=]\s*[\"'][A-Za-z0-9+/_-]{16,}[\"']" 2>/dev/null)
  [ -z "$found" ] || { echo "인증키로 보이는 값이 있는 파일:"; echo "$found"; return 1; }
}

if [ -d tests ]; then step "테스트" "$PYTHON" -m unittest discover -q -s tests -t .; else echo "없음: 테스트 (tests/ 폴더가 없음)"; fi
if [ -f .locked ]; then step "잠긴 파일" sha256sum -c --quiet .locked; fi
step "인증키 노출" secrets_absent
if [ -f data/clean/precedents_v1.jsonl ]; then step "판례 데이터" "$PYTHON" -m scripts.check_precedents data/clean/precedents_v1.jsonl; else echo "없음: 판례 데이터 (README의 준비 순서 참고)"; fi
if [ -f data/clean/split_v1.json ]; then step "법령, 연결, 분할" "$PYTHON" -m scripts.check_statutes data/clean questions/dev_v1.jsonl; else echo "없음: 법령 데이터 (README의 준비 순서 참고)"; fi

[ "$fail" -eq 0 ] && echo "모든 검사 통과" || echo "검사 실패"
exit "$fail"
