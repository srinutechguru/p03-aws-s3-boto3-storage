FROM python:3.12-slim AS builder
WORKDIR /wheels
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:3.12-slim
LABEL maintainer="srinutechguru@gmail.com"
RUN groupadd -r stggroup && useradd -r -g stggroup stguser
WORKDIR /app
COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && rm -rf /wheels
COPY main.py .
RUN chown -R stguser:stggroup /app
USER stguser
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]


# Multi-Stage, Non-Root stguser
# Quick Local Syntax & Build Check:
# python3 -m py_compile app/main.py && echo "[OK] app/main.py syntax valid"
# docker build -t srinutechguru/p03-s3-storage:v1.0.0 ./app
