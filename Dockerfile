FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# HW2 감성 분석 모델을 이미지 빌드 중에 학습해서 넣는다 (학습 데이터는 지움).
COPY scripts/ ./scripts/
RUN python scripts/train.py && rm -rf data

COPY app.py .
COPY mrnotes/ ./mrnotes/
COPY static/ ./static/

ARG APP_VERSION=dev
ARG GIT_SHA=local
# 리뷰 DB는 /data 볼륨에 둔다. API 키는 이미지에 넣지 않고 실행할 때 환경 변수로 받는다.
ENV APP_VERSION=${APP_VERSION} \
    GIT_SHA=${GIT_SHA} \
    DB_PATH=/data/reviewnote.db
VOLUME ["/data"]

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
