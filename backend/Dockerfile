FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dépendances système minimales (psycopg2, compilation éventuelle, curl santé)
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# PyTorch CPU uniquement : évite de télécharger les paquets CUDA (plus léger)
RUN pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu torch==2.5.1

COPY requirements.txt .
RUN grep -v '^torch==' requirements.txt > requirements.docker.txt \
    && pip install -r requirements.docker.txt

COPY . .

RUN mkdir -p /app/storage/models /app/storage/reports /app/storage/datasets /app/data/uploads

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
