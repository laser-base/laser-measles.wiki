# Random notes for now. The experiment and the write up are a work in progress. Cleanup later.

## MCP Server Setup

### Decision: We will run 2 MCP servers, 1 that just knows about `laser-core` and one that just knows about `laser-measles`.

### Files
For each MCP server, we need:
- Dockerfile
- ingest.py -> vector_store
- main.py

### Actions
1. Generate vector store by running (a version of) `ingest.py`
2. Build and run MCP server in docker via `docker-compose up -d`

Because our docker-compose.yml files is:

```
services:
  laser-mcp:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: laser-mcp-test
    ports:
      - "8088:8000"
    env_file:
      - .env
    restart: unless-stopped
    volumes:
      - ./vectorstore:/app/vectorstore
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health')"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s

  laser-measles-mcp:
    build:
      context: .
      dockerfile: Dockerfile.measles
    container_name: laser-measles-mcp
    ports:
      - "8089:8000"
    env_file:
      - .env
    restart: unless-stopped
    volumes:
      - ./vectorstore_measles:/app/vectorstore
    healthcheck:
      test: ["CMD", "python", "-c", "import requests; requests.get('http://localhost:8000/health')"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s
```

And we then observe:

```
docker container ps
CONTAINER ID   IMAGE                      COMMAND                  CREATED         STATUS                PORTS                               NAMES
87f88fb0d167   laser-mcp-laser-mcp        "python main.py"         3 days ago      Up 3 days (healthy)   0.0.0.0:8088->8000/tcp              laser-mcp-test
7aee67a32a48   laser-mcp-measles:latest   "python main.py"         3 days ago      Up 3 days             0.0.0.0:8001->8000/tcp              laser-mcp-measles
```

## MCP Client (Claude Code) Setup

Configure mcp servers like this:

```
$ claude mcp add jenner-core-mcp --transport http "http://localhost:8088/mcp"
$ claude mcp add jenner-mcp --transport http "http://localhost:8001/mcp"
```

Notes:
* This is for a locally running mcp server. We want to run them in some remote service, at least in AKS, but that's future.
* All attempts to get claude code to configure itself correctly with mcp services failed.
* `jenner-mcp` is the laser-measles JENNER. `jenner-core-mcp` is the laser-core JENNER. Naming things well is hard.


# Prompts

`❯ Using python3.11 and /var/opt/idm/venv_measles and the MCP server available to you, build up a series of progressively more interesting working laser-measles models. Do not rummage around on local disk for information outside of the pwd.`