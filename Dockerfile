# Uygulama imajı (web API). GPU gerekmez: torch CPU sürümüyle kurulur. Embedding modeli (bge-m3) imaja gömülmez;
# docker-compose ./models klasörünü bağlar, model yoksa ilk çalıştırmada oraya indirilir (~4,3 GB).
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.13.0 \
    && pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY db ./db
COPY data/dictionary ./data/dictionary

RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/models /app/data/raw /app/data/processed /app/reports /app/traces \
    && chown -R app /app/models /app/data /app/reports /app/traces
USER app

EXPOSE 8000
# Kapsayıcı içinde 0.0.0.0; ana makinede yalnızca 127.0.0.1'e açılır (docker-compose.yml ports).
CMD ["python", "-m", "uvicorn", "recipe_assistant.api.main:build", "--factory", "--host", "0.0.0.0", "--port", "8000"]
