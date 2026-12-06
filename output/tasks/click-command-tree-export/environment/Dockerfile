# click 8.5.1 at its real release commit, untouched.
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

# `less` is needed by the repository's own pager tests.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git init -q . \
    && git fetch -q --depth 1 https://github.com/pallets/click.git cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git checkout -q --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"

RUN pip install --no-cache-dir -e . pytest==9.2.0
