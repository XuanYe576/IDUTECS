FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    STREAMLIT_BROWSER_GATHERUSAGESTATS=false STREAMLIT_SERVER_HEADLESS=true
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates fonts-dejavu && rm -rf /var/lib/apt/lists/* && \
    pip install --upgrade pip && pip install -r /app/requirements.txt
COPY app.py /app/app.py
EXPOSE 8501
CMD ["streamlit","run","app.py","--server.port=8501","--server.headless=true","--server.address=0.0.0.0"]
