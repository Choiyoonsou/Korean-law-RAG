# 생활 법률 RAG

일상어로 물으면 관련 법령과 판례를 찾아 출처와 함께 답하는 시스템. 개발 중이며, 지금은 판례 정제까지 된다.

**법률 자문이 아니다.** 실제 문제는 변호사나 대한법률구조공단과 상담해야 한다.

## 준비
```bash
mkdir -p data/raw
curl -L -o data/raw/precedents_hf_2023.zip https://huggingface.co/datasets/woalsdnd/law.go.kr/resolve/main/crawled_data.zip
python3 -m scripts.build_precedents data/raw/precedents_hf_2023.zip data/clean/precedents_v1.jsonl results/precedents_v1_stats.json
./check.sh
```
Python 3.12에서 추가 설치 없이 실행된다.

## 구조
| 위치 | 역할 |
|---|---|
| `law_rag/clean/citations.py` | 참조조문과 사건번호 추출 |
| `law_rag/clean/precedents.py` | 판례를 구역별로 분리, 당사자 구역 제거 |
| `scripts/` | 데이터 생성과 검사 |
| `decisions/` | 중요한 선택과 이유 |
| `results/` | 결과 요약 |

## 출처
법령과 판례: 법제처 국가법령정보센터. 판례 묶음: [woalsdnd/law.go.kr](https://huggingface.co/datasets/woalsdnd/law.go.kr) (MIT)
