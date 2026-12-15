FROM python:3.12-slim-bookworm

RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-17-jre-headless && \
    rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PYTHONUNBUFFERED=1
ENV SPARK_LOCAL_IP=127.0.0.1

RUN python -m pip install --no-cache-dir \
    "pyspark==4.3.0" \
    "pandas>=2.2,<3" \
    numpy scikit-learn \
    fastapi uvicorn python-multipart \
    pillow beautifulsoup4

RUN python -m pip install --no-cache-dir \
    torch torchvision \
    --index-url https://download.pytorch.org/whl/cpu

WORKDIR /app
