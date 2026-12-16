# mcp_searchagent

An **agentic search pipeline** built on the **Model Context Protocol (MCP)** — an open-weight LLM (Ollama `gpt-oss:20b`) reasons over a user query, dispatches a live web search via Tavily, synthesizes structured results, then LLM-generates a GraphQL mutation and persists the interaction log to PostgreSQL through an Exograph GraphQL API.

> Built with: `mcp[cli]` · `ollama` · `tavily-python` · `FastMCP` · `Exograph` · Python 3.12

---

## Architecture

```
User Query (stdin)
        │
        ▼
main.py  ─── stdio MCP client ──────────────────────────────┐
                                                            │
app.py   ─── FastMCP server ("SearchAgent MCP App")         │
        │         │                                         │
        │    [MCP Tool: planner_service]  ◄─────────────────┘
        │         │
        │    Step 1: task_extraction_precision  (@mcp.prompt)
        │         │── Ollama gpt-oss:20b  → refined query string
        │         │
        │    Step 2: search_web  (@mcp.tool)
        │         │── TavilyClient.search(query, num_results=3)
        │         │── normalize_result() → [{title, url, snippet, content, score}]
        │         │
        │    Step 3: planner_service_prompt  (@mcp.prompt)
        │         │── Ollama gpt-oss:20b  → structured JSON summary + suggestions
        │         │
        │    Step 4: log_task_query  (@mcp.prompt)
        │         │── Ollama gpt-oss:20b  → GraphQL mutation string (ASCII only)
        │         │
        │    Step 5: DBTool.post()
        │         │── HTTP POST → Exograph GraphQL API
        │         │── Exograph → PostgreSQL (user_task_log_table)
        │         │
        └── Returns [LLM summary dict, DB log response]
```

---

## MCP Primitives Used

| Primitive | Name | Purpose |
|---|---|---|
| `@mcp.tool()` | `planner_service` | Main agentic orchestrator — full pipeline from query to DB |
| `@mcp.tool()` | `search_web` | Tavily web search, returns normalized result list |
| `@mcp.resource()` | `tavily-config` | Serves Tavily API key securely as server-side resource — never exposed to client |
| `@mcp.prompt()` | `task_extraction_precision` | Refines raw user input into a precise, parseable search query |
| `@mcp.prompt()` | `planner_service_prompt` | Synthesizes search results into structured JSON findings + suggestions |
| `@mcp.prompt()` | `log_task_query` | Generates a valid GraphQL `mutation` from task + LLM output for DB persistence |

---

## Key Technical Details

### LLM Layer (`Model/model.py`)
- Uses `ollama.Client` connecting to local Ollama server at `http://localhost:11434`
- Model: `gpt-oss:20b` (open-weight, local inference — no external API calls, data stays on-premise)
- `normalize_result()` — coerces Ollama response into a consistent `{title, snippet, content}` schema; auto-parses stringified JSON dicts via `ast.literal_eval` with a safe fallback
- Synchronous `generate()` call with `stream=False`; structured prompts constrain output to JSON or plain ASCII text

### Search Layer (`MCPTools/SearchTool.py`)
- `@mcp.resource()` pattern used for API key — key is bound at server startup from `.env`, returned only to internal tool calls, never transmitted to the MCP client
- `TavilyClient.search()` with `num_results=3`; results normalized into a typed schema: `{title, url, snippet, content, score}`
- Content normalisation handles both raw string and stringified-JSON content fields uniformly

### Planner Orchestration (`Services/PlannerService.py`)
The `planner_service` tool is the agentic core. Execution sequence:
1. **Query refinement** — LLM validates and sharpens the raw task string; returns `"INVALID TASK"` for unrecognisable input, which raises and exits cleanly
2. **Web search** — refined query sent to `search_web`, results collected as list of dicts
3. **LLM synthesis** — search results serialised to JSON and injected into a structured prompt; LLM returns a JSON summary with key findings and suggestions
4. **GraphQL generation** — LLM given task + response and instructed to emit a valid `mutation AddUserTaskLog` in plain ASCII (no Unicode, no markdown)
5. **DB persistence** — generated mutation posted via `DBTool.post()` to the Exograph GraphQL endpoint

### Database Layer (`DBServer/`)
- **Exograph schema** (`index.exo`) — declarative type definition auto-generates a full CRUD GraphQL API:
  ```exo
  @postgres
  module YourApp {
    @access(true)
    @table("user_task_log_table")
    type UserTaskLog {
      @pk id: Int = autoIncrement()
      task: String
      llm_output: String
    }
  }
  ```
- **`ExographServer` class** — manages the `exo dev` subprocess lifecycle: starts the server, polls `GET /graphql` until HTTP 200/400 (ready), handles `SIGINT` for graceful shutdown with a 10-second kill timeout
- **`DBTool.post()`** — async HTTP POST to `GRAPHQL_API_ENDPOINT` with `{"query": mutation, "variables": null}` payload
- **`DBTool.get()`** — sync GET with query serialised as URL param for read operations

### Transport (`main.py`)
- MCP client connects to the MCP server over **stdio transport** (`stdio_client` + `StdioServerParameters`)
- Spawns `python312 app.py` as the server process; client and server communicate over stdin/stdout pipes
- `client.call_tool("planner_service", {"task": user_input})` dispatches the full agentic pipeline

### CI Pipeline (`.github/workflows/python-package.yml`)
- Runs on `push` and `pull_request` to `main`
- Matrix: Python 3.9, 3.10, 3.11 on `ubuntu-latest`
- Steps: dependency install → `flake8` lint (syntax errors + complexity) → `pytest`

---

## Project Structure

```
mcp_searchagent/
├── app.py                          # FastMCP server initialisation; registers all tools and prompts
├── main.py                         # Async stdio MCP client; CLI entry point
├── requirements.txt                # ollama · fastapi · requests · uvicorn · mcp[cli] · tavily-python
├── Model/
│   └── model.py                    # Ollama client wrapper; normalize_result() schema coercion
├── MCPTools/
│   ├── SearchTool.py               # @mcp.tool: search_web; @mcp.resource: tavily_config
│   └── DBTool.py                   # async post() and sync get() for GraphQL API
├── Services/
│   └── PlannerService.py           # @mcp.tool: planner_service; three @mcp.prompt definitions
├── DBServer/
│   ├── DBConnections_EXOserver.py  # ExographServer class — subprocess lifecycle management
│   ├── exo-connections.py          # One-time Exograph project bootstrap from existing DB
│   └── my-exo-app/
│       └── src/index.exo           # Exograph schema → auto-generated GraphQL CRUD API
└── .github/workflows/
    └── python-package.yml          # CI: lint + test on Python 3.9–3.11
```

---

## Quickstart

### Prerequisites
- Python 3.12
- [Ollama](https://ollama.com) running locally with `gpt-oss:20b` pulled
- PostgreSQL instance
- [Exograph CLI](https://exograph.dev) installed
- Tavily API key ([get one free](https://tavily.com))

### Setup

```bash
git clone https://github.com/Thiruvel-AP/mcp_searchagent
cd mcp_searchagent

python -m venv SearchAgentVENV
# Windows:
SearchAgentVENV\Scripts\activate
# Linux/macOS:
source SearchAgentVENV/bin/activate

pip install -r requirements.txt
```

### Configure environment

```bash
# Keep your real keys out of Git (run once per clone)
git update-index --skip-worktree .env
```

Then replace the placeholders in `.env`. The full setup steps are at the top of that file:

```env
TAVILY_API_KEY=your_tavily_api_key
DATABASE_CREDENTIALS=postgresql://user:password@localhost:5432/dbname
EXOGRAPH_PORT=9876
GRAPHQL_API_ENDPOINT=http://localhost:9876/graphql
```

### Start Exograph (database + GraphQL API)

```bash
cd DBServer
python DBConnections_EXOserver.py
```

### Run the agent

```bash
python main.py
# → Enter your search query: latest GNN methods for multi-omics integration
```

---

## Sector Applications

| Sector | Application |
|---|---|
| **Technology / LLM Engineering** | Template for MCP-based agentic pipelines; LLM-as-orchestrator with tool use, prompt chaining, and persistence |
| **Healthcare & Omics Research** | Literature retrieval automation — refine biomedical query → search PubMed/bioRxiv via Tavily → LLM synthesis → log to DB for audit trail |
| **Finance & Analytics** | Market intelligence aggregation — regulatory search (FCA, SEC filings), news synthesis, interaction logging for compliance records |

---

## Stack

| Component | Technology |
|---|---|
| Agent protocol | Model Context Protocol (`mcp[cli]`) — FastMCP server + stdio client |
| LLM | Ollama `gpt-oss:20b` (local, on-premise) |
| Web search | Tavily API (`tavily-python`) |
| Database | PostgreSQL |
| GraphQL API | Exograph (schema-first, auto-generated from `.exo` type definitions) |
| CI | GitHub Actions — Python 3.9–3.11 matrix |

---

## Security Note

> The `.env` file in this repo holds placeholders only. Run the `skip-worktree` command above before adding real keys, so they are never committed.

The hardcoded absolute Windows path in `DBConnections_EXOserver.py` (`D:\\VS_Codes\\...`) should be replaced with a relative path or `os.path.dirname(__file__)` before deployment or sharing.

---

## Author

**Thiruvel Andagurunathan Pandian** — MSc Data Science, University of Bristol  
Building agentic AI systems that bridge LLM reasoning, live data retrieval, and structured persistence.  
📍 Bristol, UK · **Eligible for Skilled Worker Visa sponsorship** · Open to UK roles

[![LinkedIn](https://img.shields.io/badge/LinkedIn-%230077B5.svg?logo=linkedin&logoColor=white)](https://linkedin.com/in/Thiruvel-AP)
[![GitHub](https://img.shields.io/badge/GitHub-%23121011.svg?logo=github&logoColor=white)](https://github.com/Thiruvel-AP)
