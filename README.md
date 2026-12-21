# 🎬 리뷰노트 (ReviewNote)

영화를 볼지 말지 고를 때 리뷰를 일일이 읽는 게 번거로워서 만든 서비스입니다.
영화별로 한국어 리뷰를 모으면 **HW2에서 직접 학습한 감성 분석 모델**이 리뷰마다 긍정·부정을 붙이고,
영화별 평가(호평/혹평/호불호)를 계산하며, **LLM이 실제 리뷰를 근거로 장점·단점을 요약**합니다.
LLM이 없거나 엉뚱한 답을 줘도 규칙 기반 요약으로 계속 동작합니다.

오픈소스SW개발방법및도구 HW6 (Product-Level Development with TDD). HW2(영화 리뷰 감성 분석) → HW3(Docker CI/CD)를 확장했습니다.

## 기능
- 영화 제목 + 리뷰 입력 → 긍정/부정과 확률 저장 (SQLite)
- 영화 목록과 평가: 리뷰 3개 미만 `평가 부족`, 긍정 70% 이상 `호평`, 30% 이하 `혹평`, 나머지 `호불호`
- 장단점 요약 (LLM): 각 항목은 근거 리뷰 번호와 리뷰 원문 인용을 포함해야 하며, 검증에 실패한 항목은 버리고 개수를 보여 줌
- `/health`: DB·모델·LLM 설정·버전·커밋, `/api/stats`: LLM 호출·실패·재시도·대체·버린 항목 수

## 빠른 실행 (Docker)
```powershell
docker run -d -p 127.0.0.1:8000:8000 -v reviewnote-data:/data <DockerHub ID>/reviewnote:latest
```
http://127.0.0.1:8000 접속. LLM을 쓰려면 `-e FACTCHAT_API_KEY=... -e FACTCHAT_BASE_URL=... -e FACTCHAT_MODEL=...` 추가.

## 로컬 개발
```powershell
python -m pip install -r requirements-dev.txt
python scripts/train.py            # HW2 감성 분석 모델 학습 (약 30초)
python -m pytest -q                # 테스트 (오프라인, API 키 불필요)
python -m uvicorn app:app --port 8000
```
LLM 설정은 `.env.example` 을 참고해 환경 변수로 넣습니다. `.env` 는 Git에 올라가지 않습니다.

## 구조
```
app.py                    FastAPI 앱 (create_app 으로 DB·분류기·LLM 주입 가능)
mrnotes/review_rules.py   리뷰·제목 검증 (순수 로직)
mrnotes/verdict.py        영화 평가 계산 (순수 로직)
mrnotes/summary_rules.py  LLM 요약 검증 + 대체 요약 (순수 로직)
mrnotes/llm.py            LLM 클라이언트 (transport 주입, 1회 재시도, 대체, 통계)
mrnotes/store.py          SQLite 저장소 (DB_PATH, Docker 볼륨 /data)
mrnotes/sentiment.py      HW2 모델 래퍼
scripts/train.py          NSMC 데이터로 모델 학습
AGENTS.md                 코딩 에이전트 규칙,  docs/PLAN.md  코드 작성 전 계획
.github/workflows/ci-cd.yml  test → build → deploy(롤백 포함)
```

## 규칙과 테스트
| 규칙 (X이면 Y) | 테스트 |
|---|---|
| 공백뿐인 리뷰는 `empty`, 500자 초과는 `too_long`, 같은 영화의 중복 리뷰는 `duplicate` 로 거절 | `tests/test_review_rules.py` |
| 리뷰 3개 미만은 `평가 부족`, 긍정 ≥70% `호평`, ≤30% `혹평` | `tests/test_verdict.py` |
| LLM 항목의 근거 id가 없거나 보낸 적 없으면 `no_evidence`, 인용이 리뷰에 없으면 `quote_mismatch`, 장점이 부정 리뷰를 근거로 들면 `wrong_side` 로 버림, 각 3개까지 | `tests/test_summary_rules.py` |
| JSON이 아니면 정확히 1회 재시도, 2회 실패·타임아웃·키 없음이면 규칙 기반 요약 | `tests/test_llm.py` |
| 같은 DB로 앱을 다시 시작해도 리뷰가 남음 (재배포) | `tests/test_api.py` |

## 배포 (CI/CD)
`main` push → **test**(실패하면 여기서 멈춤) → **build**(Docker Hub `reviewnote:<커밋>`) → **deploy**(Self-hosted Runner, `/health` 가 ok이고 커밋이 일치할 때까지 대기, 실패하면 이전 이미지로 롤백)

GitHub 설정: Secrets `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `FACTCHAT_API_KEY` / Variables `FACTCHAT_BASE_URL`, `FACTCHAT_MODEL`

## 데이터 출처
Naver Sentiment Movie Corpus — https://github.com/e9t/nsmc (CC0 1.0)
