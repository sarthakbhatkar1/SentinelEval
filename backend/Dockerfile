FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies
COPY backend/pyproject.toml ./pyproject.toml
RUN pip install --no-cache-dir pip --upgrade && \
    pip install --no-cache-dir \
    "fastapi>=0.115.0" \
    "uvicorn[standard]>=0.30.0" \
    "sqlalchemy[asyncio]>=2.0.30" \
    "asyncpg>=0.30.0" \
    "alembic>=1.14.0" \
    "pydantic>=2.9.0" \
    "pydantic-settings>=2.6.0" \
    "litellm>=1.50.0" \
    "pyyaml>=6.0" \
    "httpx>=0.27.0" \
    "python-dotenv>=1.0.0" \
    "numpy>=1.26.0"

COPY backend/ ./backend/

# Railway injects $PORT; fall back to 8000 for local docker builds.
# Schema is created automatically by the FastAPI lifespan (init_db / create_all).
# When alembic migrations are added, replace the CMD with:
#   CMD ["sh", "-c", "alembic upgrade head && uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
