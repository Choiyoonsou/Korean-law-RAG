# 생활 법률 RAG

일상어로 물으면 관련 법령과 판례를 찾아 출처와 함께 답하는 시스템. 개발 중이며, 지금은 데이터 정제와 파인튜닝 전 검색 비교까지 되어 있다.

**법률 자문이 아니다.** 실제 문제는 변호사나 대한법률구조공단과 상담해야 한다.

## 지금까지의 결과
![검색 방법별로 맞는 조문을 5위 안에 찾은 비율](docs/benchmark.svg)

현행 조문 194,598개에서 일상어 질문 40개에 맞는 조문을 찾게 했다. 단어 검색(BM25)은 10%, 가장 큰 임베딩 모델도 59%만 5위 안에 찾았다. 정답이 아직 초안이고 질문이 적어 **임시 점수**다. 이 차이를 파인튜닝으로 줄이는 것이 목표다.

무엇을 했고 어떤 문제를 어떻게 풀었는지는 **[진행 기록 페이지](https://choiyoonsou.github.io/Korean-law-RAG/)** 에, 선택한 이유는 [decisions](decisions)에 있다.

## 준비
```bash
mkdir -p data/raw
curl -L -o data/raw/precedents_hf_2023.zip https://huggingface.co/datasets/woalsdnd/law.go.kr/resolve/main/crawled_data.zip
python3 -m scripts.build_precedents data/raw/precedents_hf_2023.zip data/clean/precedents_v1.jsonl results/precedents_v1_stats.json

git clone --bare https://github.com/legalize-kr/legalize-kr.git data/raw/legalize-kr.git
python3 -m scripts.fetch_official_laws data/raw/legalize-kr.git data/clean/precedents_v1.jsonl data/raw/official
python3 -m scripts.build_statutes data/raw/legalize-kr.git data/raw/official data/clean/statutes_v1.jsonl results/statutes_v1_stats.json
python3 -m scripts.link_articles data/raw/legalize-kr.git data/clean/precedents_v1.jsonl data/clean/statutes_v1.jsonl data/clean/links_v1.jsonl results/links_v1_stats.json
python3 -m scripts.split_precedents data/clean/precedents_v1.jsonl data/clean/links_v1.jsonl data/clean/split_v1.json results/split_v1_stats.json
./check.sh
```
데이터 정제는 Python 3.12에서 추가 설치 없이 실행된다. `fetch_official_laws`는 법제처에서 받은 날의 현행판을 저장하므로, 다른 날 실행하면 결과가 달라질 수 있다. 법제처 서버에 부담을 주지 않도록 천천히 받아 30분 넘게 걸린다.

## 검색 비교
GPU가 필요하다. L40S 1장으로 모두 돌리면 약 3시간 걸린다 (`qwen3-8b`가 절반 이상). `--part 1/4 --device cuda:1`처럼 나눠 돌리고 `--merge 4`로 합칠 수 있다.
```bash
pip install -r requirements.txt
Q=questions/dev_v1.jsonl
for m in bm25 arctic-ko bge-m3 kure-v2 qwen3-4b qwen3-8b; do python -m scripts.run_search $m $Q; done
for m in bm25+arctic-ko bm25+arctic-ko+rerank arctic-ko+rerank; do python -m scripts.run_search $m $Q; done
python -m scripts.score_search $Q data/runs/dev_v1 results/search_dev_v1.json
python -m scripts.build_report results/search_dev_v1.json $Q
```

## 구조
| 위치 | 역할 |
|---|---|
| `law_rag/clean/citations.py` | 참조조문과 사건번호 추출 |
| `law_rag/clean/precedents.py` | 판례를 구역별로 분리, 당사자 구역 제거 |
| `law_rag/clean/statutes.py` | 법령을 조문으로 분리, 시행 중인 판 선택 |
| `law_rag/clean/pending.py` | 부칙에서 아직 시행 전인 개정 찾기 |
| `law_rag/clean/links.py` | 판결 당시 조문과 현행 조문 비교 |
| `law_rag/clean/split.py` | 판례를 학습용, 개발용, 평가용으로 분할 |
| `law_rag/collect/` | 법령 저장소와 법제처 화면 읽기 |
| `law_rag/search/` | BM25, 임베딩, 결합 검색 |
| `law_rag/evaluate/` | 검색 점수와 기록 페이지 |
| `configs/` | 법령 기준일, 저장소 커밋, 모델 버전 |
| `questions/` | 개발용 질문 |
| `scripts/` | 데이터 생성과 검사 |
| `decisions/` | 중요한 선택과 이유 |
| `results/` | 결과 요약 |
| `docs/` | 진행 기록 페이지 |

## 출처
법령과 판례: 법제처 국가법령정보센터. 법령 이력: [legalize-kr](https://github.com/legalize-kr/legalize-kr). 판례 묶음: [woalsdnd/law.go.kr](https://huggingface.co/datasets/woalsdnd/law.go.kr) (MIT)

## 라이선스
이 저장소의 코드와 문서는 [MIT](LICENSE). 법령과 판례 데이터는 저장소에 들어 있지 않으며, 위 출처의 조건을 따른다.
