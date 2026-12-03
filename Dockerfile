# Reproducible environment for the Coding Task Factory.
#   docker build -t taskfactory .
#   docker run --rm -v "$PWD/out:/app/out" taskfactory            # full demo
#   docker run --rm taskfactory python -m pytest -q                 # factory's own tests
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY taskfactory ./taskfactory
COPY targets ./targets
COPY tests ./tests
COPY scripts ./scripts
RUN pip install --no-cache-dir -e . \
    && useradd -m factory && chown -R factory /app
USER factory
ENV PYTHONHASHSEED=0
CMD ["bash", "scripts/run_demo.sh"]
