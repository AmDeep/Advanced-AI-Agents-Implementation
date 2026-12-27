FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY examples ./examples
COPY configs ./configs
COPY schemas ./schemas
RUN python -m pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 agentlab

USER 10001:10001
CMD ["python", "-m", "agentlab", "demo", "all"]
