FROM python:3.11-slim

# 작업 디렉터리
WORKDIR /app

# 시스템 의존성 (필요 시 추가)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 의존성 설치
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 소스 복사
COPY . /app

# 환경 변수
ENV PORT=8501

EXPOSE 8501

# 실행: PORT 환경변수를 사용해 Streamlit 실행
CMD ["sh", "-c", "streamlit run app.py --server.port ${PORT:-8501} --server.address 0.0.0.0 --server.enableCORS false"]
