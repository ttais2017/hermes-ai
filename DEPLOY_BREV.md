# Deploy the Docker Compose stack on NVIDIA Brev

The repository supports two deployment paths. The GPU-instance path is the simplest while developing. The image-only path is suitable for Brev **Docker Compose Mode**, where the uploaded YAML does not include this repository as a Docker build context.

## Option A: Build from source on a Brev GPU instance

### 1. Install the Brev CLI

On Windows, use WSL. Inside Ubuntu/WSL:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/brevdev/brev-cli/main/bin/install-latest.sh)"
brev --version
brev login --skip-browser
```

### 2. Preview and create an instance

Preview matching offers before incurring cost:

```bash
brev create hermes-ai --min-vram 12 --min-disk 100 --stoppable --sort price --dry-run
```

Create the instance after reviewing the offer:

```bash
brev create hermes-ai --min-vram 12 --min-disk 100 --stoppable --sort price
brev shell hermes-ai
```

### 3. Deploy inside Brev

Keep the project under the persistent workspace:

```bash
cd /home/ubuntu/workspace
git clone <REPOSITORY_URL> hermes-agenten-ai
cd hermes-agenten-ai
cp .env.example .env
nvidia-smi
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs -f vllm-server
```

If the repository is not available remotely, package and copy it from WSL:

```bash
cd /mnt/c/Dev/Projects/2026/materna
tar --exclude='hermes-agenten-ai/.env' --exclude='hermes-agenten-ai/.git' \
  -czf /tmp/hermes-agenten-ai.tar.gz hermes-agenten-ai
brev copy /tmp/hermes-agenten-ai.tar.gz hermes-ai:/home/ubuntu/workspace/
```

Then extract the archive in the instance and run the same Compose commands.

### 4. Connect securely

From a second local WSL terminal:

```bash
brev port-forward hermes-ai --port 8080:8080
```

Open `http://localhost:8080/docs` or test:

```bash
curl http://localhost:8080/health
```

The Brev web-console tunnel is convenient for browser UIs, but it adds browser authentication. Use CLI port forwarding for direct API clients.

## Option B: Publish locally and use Brev Docker Compose Mode

The image-only [docker-compose.brev.yml](./docker-compose.brev.yml) has no local build context or bind mount, so Brev can launch it from an uploaded file or URL.

### 1. Build and publish the API image

Choose a registry reachable from Brev. Example with GitHub Container Registry:

```bash
export API_IMAGE=ghcr.io/<OWNER>/hermes-agent-api:latest
echo "$GHCR_TOKEN" | docker login ghcr.io -u <GITHUB_USER> --password-stdin
docker buildx build --platform linux/amd64 -t "$API_IMAGE" --push .
```

The included GitHub Actions workflow also publishes `ghcr.io/<owner>/hermes-agent-api:latest` from the default branch. Make the package public, or configure registry credentials in Brev.

### 2. Prepare the Compose file

Brev accepts a Compose file by upload or by GitHub/GitLab URL. Before uploading, set the published image in `docker-compose.brev.yml`. If your Brev form supports environment variables, set `API_IMAGE` there; otherwise replace the `${API_IMAGE:?...}` expression with the literal image URI.

For a private/gated model, add `HF_TOKEN` as a secret environment variable. Do not place a token directly in the YAML.

Validate the final file locally:

```bash
API_IMAGE=ghcr.io/<OWNER>/hermes-agent-api:latest \
  docker compose -f docker-compose.brev.yml config --quiet
```

### 3. Create the Brev environment

In the NVIDIA Brev console:

1. Select **+ New** and **Docker Compose Mode**.
2. Upload `docker-compose.brev.yml` or provide its repository URL.
3. Configure `API_IMAGE` and optional `HF_TOKEN`.
4. Disable JupyterLab to avoid unnecessary services.
5. Select a GPU with at least 12 GB VRAM and deploy.
6. Expose only port `8080` through a Brev tunnel when browser access is needed.

## Lifecycle and diagnostics

Stop the instance when it is not in use:

```bash
brev stop hermes-ai
brev start hermes-ai
brev refresh
brev shell hermes-ai
```

Deleting an instance removes its persistent workspace. To inspect failures in a source-based deployment:

```bash
cd /home/ubuntu/workspace/hermes-agenten-ai
docker compose ps
docker compose logs --tail=200 vllm-server
docker compose logs --tail=200 api-server
nvidia-smi
```

Common failures:

- `unauthorized` or `gated repo`: configure `HF_TOKEN` and recreate the services.
- `CUDA out of memory`: lower `GPU_MEMORY_UTILIZATION` or `MAX_MODEL_LEN`, or choose a larger GPU.
- `no space left on device`: select more disk space or remove unused Docker data.
- `port already allocated`: change `API_PORT`; for example, forward local `8081` to remote `8080` with `--port 8081:8080`.
- API image pull denied: make the registry package public or configure registry credentials in Brev.

## Security notes

- `.env` is excluded from Git and the Docker build context.
- vLLM port `8000` is intentionally not published.
- The API has no authentication. Add an authenticated TLS reverse proxy before exposing it publicly.
- `execute_in_sandbox` is only a mock and must not be treated as isolation for untrusted tool calls.

## Official references

- [NVIDIA Brev custom containers and Docker Compose](https://docs.nvidia.com/brev/guides/development-tools/custom-containers)
- [NVIDIA Brev CLI installation](https://docs.nvidia.com/brev/latest/cli/getting-started)
- [NVIDIA Brev port forwarding](https://docs.nvidia.com/brev/cli/connectivity)
- [vLLM GPU container installation](https://docs.vllm.ai/en/latest/getting_started/installation/gpu/)
