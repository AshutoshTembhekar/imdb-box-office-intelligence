FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY tests/ ./tests/
COPY data/ ./data/

RUN python -m pytest -v && python -m src.analytics

CMD ["python", "-m", "src.analytics"]