# 생활 법률 RAG

일상어로 물으면 관련 법령과 판례를 찾아 출처와 함께 답하는 시스템. 개발 중이며, 지금은 판례와 법령 정제, 개발용 질문 초안까지 되어 있다.

**법률 자문이 아니다.** 실제 문제는 변호사나 대한법률구조공단과 상담해야 한다.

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
Python 3.12에서 추가 설치 없이 실행된다. `fetch_official_laws`는 법제처에서 받은 날의 현행판을 저장하므로, 다른 날 실행하면 결과가 달라질 수 있다. 법제처 서버에 부담을 주지 않도록 천천히 받아 30분 넘게 걸린다.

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
| `configs/data.json` | 법령 기준일과 저장소 커밋 |
| `questions/` | 개발용 질문 |
| `scripts/` | 데이터 생성과 검사 |
| `decisions/` | 중요한 선택과 이유 |
| `results/` | 결과 요약 |

## 출처
법령과 판례: 법제처 국가법령정보센터. 법령 이력: [legalize-kr](https://github.com/legalize-kr/legalize-kr). 판례 묶음: [woalsdnd/law.go.kr](https://huggingface.co/datasets/woalsdnd/law.go.kr) (MIT)

## 라이선스
이 저장소의 코드와 문서는 [MIT](LICENSE). 법령과 판례 데이터는 저장소에 들어 있지 않으며, 위 출처의 조건을 따른다.
