# Hermes Agent AI on NVIDIA Brev

This project runs a small Hermes model through vLLM on an NVIDIA GPU and exposes it through a FastAPI gateway. Only the gateway port is published; vLLM remains on the private Compose network.

> The tool execution layer is currently a mock. It is not a production sandbox.

## Services

- `vllm-server`: OpenAI-compatible GPU inference server.
- `api-server`: FastAPI gateway on port `8080`.
- `playground`: optional Swagger UI on port `3100` in the local Compose file.

## Requirements

- Docker Engine and Docker Compose v2.
- An NVIDIA GPU and NVIDIA Container Toolkit for the full stack.
- At least 12 GB of VRAM is recommended for the default model.
- A Hugging Face token only when the selected model is private or gated.

## Local preparation

```bash
cp .env.example .env
docker compose config --quiet
docker compose build api-server
```

On a local NVIDIA machine, start and verify the complete stack:

```bash
docker compose up -d
docker compose ps
docker compose logs -f vllm-server
curl http://localhost:8080/health
```

Run a request after vLLM reports healthy:

```bash
curl -X POST http://localhost:8080/v1/agent/run \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Reply with: deployment successful","temperature":0.2}'
```

The optional playground is started with:

```bash
docker compose --profile playground up -d
```

## NVIDIA Brev deployment

Use [DEPLOY_BREV.md](./DEPLOY_BREV.md) for both supported paths:

1. Run the source-based Compose stack in a Brev GPU instance.
2. Publish the API image locally and use the image-only `docker-compose.brev.yml` in Brev Docker Compose Mode.

## Configuration

Copy `.env.example` to `.env` and adjust values there. Never commit `.env`.

| Variable | Purpose | Default |
| --- | --- | --- |
| `API_IMAGE` | API image name/tag | `hermes-agent-api:local` |
| `MODEL_NAME` | Hugging Face model ID | `noxneural/Hermes-3-Llama-3.2-3B-awq-4-bit` |
| `VLLM_IMAGE` | vLLM server image | `vllm/vllm-openai:v0.6.5` |
| `HF_TOKEN` | Hugging Face access token | empty |
| `GPU_COUNT` | GPUs reserved by Compose | `1` |
| `GPU_MEMORY_UTILIZATION` | Fraction of GPU memory vLLM may use | `0.90` |
| `MAX_MODEL_LEN` | Maximum context length | `4096` |
| `API_PORT` | Published gateway port | `8080` |

## Operations

```bash
docker compose ps
docker compose logs --tail=200 vllm-server
docker compose logs --tail=200 api-server
docker compose down            # preserves the model cache
docker compose down --volumes  # also removes the model cache
```

For a public deployment, place TLS and authentication in front of port `8080`. Do not publish vLLM port `8000` directly.
