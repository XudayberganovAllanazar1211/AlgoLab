# Execution image for untrusted code. Contains only the language toolchains and
# the in-sandbox supervisor. It is started by the judge worker with no network,
# a read-only root filesystem, a non-root user and strict resource limits.
FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends g++ \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 sandbox \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin sandbox

COPY algolab_judge/runner.py /usr/local/bin/algolab-runner
RUN chmod 0755 /usr/local/bin/algolab-runner \
    && sed -i '1s|.*|#!/usr/local/bin/python3|' /usr/local/bin/algolab-runner

ENV ALGOLAB_SANDBOX=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LANG=C.UTF-8
USER 10001:10001
WORKDIR /box
CMD ["sleep", "900"]
