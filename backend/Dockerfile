FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml ./
COPY backend/ ./backend/
RUN pip install --no-cache-dir .

# Hosts such as Railway inject $PORT; fall back to 8000 locally.
# The schema is created on startup (init_db).
EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
