# Trusted judge worker. It is the ONLY service that talks to the Docker daemon;
# it starts one disposable sandbox container (see sandbox/Dockerfile) per job.
FROM python:3.12-slim-bookworm

COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY algolab_judge ./algolab_judge

ENV PYTHONUNBUFFERED=1 \
    JUDGE_SANDBOX=docker \
    JUDGE_SANDBOX_IMAGE=algolab-sandbox:latest
CMD ["python", "-m", "algolab_judge"]
