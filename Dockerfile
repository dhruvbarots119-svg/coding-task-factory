# Runs the factory itself. It starts sibling containers through the host's Docker:
#   docker build -t taskfactory .
#   docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
#       -v "$PWD:$PWD" -w "$PWD" taskfactory check
FROM docker:29-cli AS docker

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*
COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker /usr/local/libexec/docker/cli-plugins /usr/local/libexec/docker/cli-plugins
RUN pip install --no-cache-dir "harbor==0.25.*" "anthropic>=2,<3" ruff==0.17.6 && git config --system safe.directory '*'
ENTRYPOINT ["python", "-m", "taskfactory"]
CMD ["check"]
