FROM python:3.13-slim

LABEL org.opencontainers.image.title="penguins-etl" \
      org.opencontainers.image.description="ETL pipeline: Palmer Penguins CSV to average body mass by species and island" \
      org.opencontainers.image.source="https://github.com/anuwday/penguins"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pytest.ini .
COPY src/ src/
COPY tests/ tests/
COPY data/ data/
COPY expected_output/ expected_output/

CMD ["python", "-m", "penguins_etl"]
