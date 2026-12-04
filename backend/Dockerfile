FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend/src
COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/requirements.lock backend/requirements.lock
COPY backend/src backend/src
RUN python -m pip install --no-cache-dir -r backend/requirements.lock
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "aurel.api:app", "--host", "0.0.0.0", "--port", "8000"]
