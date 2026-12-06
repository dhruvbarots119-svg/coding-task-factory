# {name} {version} at its real release commit, untouched.
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

# `less` is needed by the repository's own pager tests.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git init -q . \
    && git fetch -q --depth 1 {url} {base_commit} \
    && git checkout -q --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "{base_commit}"

RUN pip install --no-cache-dir -e . pytest==9.2.0
