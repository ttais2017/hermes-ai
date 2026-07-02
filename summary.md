# 1. Initialize folders
mkdir -p sandbox_workspace

# 2. Build the Python service and run containers in detached mode
docker compose up --build -d

# 3. Stream vLLM engine initialization logs to verify model caching
docker logs -f vllm-hermes-engine