# Hermes Agent AI on NVIDIA Brev

Stack de inferencia con vLLM, una API FastAPI y un Swagger UI opcional. El
modelo se ejecuta en la GPU NVIDIA; la API solo se publica en el puerto 8080.

> Si no tienes GPU ni Docker local, sigue directamente la guía completa
> [DEPLOY_BREV.md](./DEPLOY_BREV.md). Todo se construye y valida en Brev.

## Requisitos

- Una GPU NVIDIA con al menos 8 GB de VRAM (12 GB recomendados).
- Docker Engine, Docker Compose v2 y NVIDIA Container Toolkit. Las instancias
  GPU de Brev ya los incluyen.
- Un token de Hugging Face únicamente si el modelo elegido es privado o gated.

## Arranque

```bash
cp .env.example .env
# Edita .env; no lo subas al repositorio.
docker compose config
docker compose up --build -d
docker compose ps
docker compose logs -f vllm-server
```

El primer arranque puede tardar varios minutos mientras se descarga el modelo.
Cuando la API esté sana:

```bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/v1/agent/run \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Hola, ¿qué eres?","temperature":0.2}'
```

Para arrancar también Swagger UI:

```bash
docker compose --profile playground up --build -d
```

- API/OpenAPI: `http://localhost:8080/docs`
- Swagger UI opcional: `http://localhost:3100`

## Despliegue en NVIDIA Brev

### Opción recomendada: instancia GPU + repositorio

Instala el CLI en Linux o WSL, inicia sesión y crea una instancia. El filtro de
VRAM permite que Brev elija una oferta disponible sin depender de un nombre de
instancia concreto:

```bash
brev login
brev create hermes-ai --min-vram 12 --min-disk 100
brev shell hermes-ai
```

Dentro de la instancia:

```bash
cd /home/ubuntu/workspace
git clone <URL-DEL-REPOSITORIO> hermes-agenten-ai
cd hermes-agenten-ai
cp .env.example .env
# Si hace falta, añade HF_TOKEN al .env con un editor.
docker compose config
docker compose up --build -d
docker compose ps
```

Desde tu equipo, publica la API mediante un túnel SSH administrado por Brev:

```bash
brev port-forward hermes-ai --port 8080:8080
```

No es necesario abrir vLLM (8000) a Internet: la API accede a él por la red
interna de Compose.

### Opción Brev Console: Docker Compose Mode

En la consola selecciona **+ New → Docker Compose Mode** y proporciona este
`docker-compose.yml` por upload o URL. Ten presente que este Compose construye
la API desde el `Dockerfile` del repositorio. Si la consola solo recibe el YAML
y no el contexto completo, usa la opción recomendada anterior o publica la
imagen de la API en un registry y reemplaza `build:` por `image:`.

Configura `HF_TOKEN` como variable secreta si el modelo lo necesita, selecciona
una GPU con VRAM suficiente y desactiva JupyterLab para evitar puertos/servicios
innecesarios.

## Operación

```bash
docker compose ps
docker compose logs -f api-server
docker compose logs -f vllm-server
docker compose down                 # conserva la caché del modelo
docker compose down --volumes       # también elimina la caché
```

Si falta memoria, baja `GPU_MEMORY_UTILIZATION`, `MAX_MODEL_LEN` o usa un modelo
más pequeño. `GPU_MEMORY_UTILIZATION` es una fracción (por ejemplo `0.80`), no
un porcentaje entero.

## Seguridad

- `.env` está excluido tanto de Git como del contexto de build.
- No expongas el puerto 8000 de vLLM públicamente.
- Para un servicio público, coloca autenticación y TLS delante del puerto 8080.
- `execute_in_sandbox` es actualmente una simulación, no un sandbox real.
