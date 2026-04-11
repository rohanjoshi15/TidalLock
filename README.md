# TIDALLOCK
### Universal Multi-Agent Framework with Hybrid A2A & MCP Architecture

TIDALLOCK is a production-grade, modular multi-agent system built for autonomous regulatory research, clinical document analysis, and healthcare oversight. It uses a two-layer hybrid architecture: **Agent-to-Agent (A2A)** for high-level orchestration between agents, and the **Model Context Protocol (MCP)** for secure, hallucination-proof tool execution within each agent.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Protocol Deep Dives](#protocol-deep-dives)
   - [A2A: Agent-to-Agent Protocol](#a-a2a-agent-to-agent-protocol)
   - [MCP: Model Context Protocol](#b-mcp-model-context-protocol)
   - [How A2A and MCP Work Together](#c-how-a2a-and-mcp-work-together)
3. [File Structure & Purpose](#file-structure--purpose)
4. [Agent Registry](#agent-registry)
5. [Tools & Libraries](#tools--libraries)
6. [End-to-End Data Lifecycle](#end-to-end-data-lifecycle)
7. [Worked Examples](#worked-examples)
8. [Deployment & Security](#deployment--security)

---

## System Overview

Most AI systems are single-agent: one LLM reads a prompt and produces an answer. TIDALLOCK is fundamentally different. It decomposes a complex user request into a **directed task graph** where each node is a specialized agent, and each agent uses verified Python tools to produce artifacts instead of generating data from memory.

```
User Prompt (NLP)
      │
      ▼
┌─────────────┐       A2A (REST)        ┌──────────────────┐
│   Planner   │ ──────────────────────► │  Worker Agent(s) │
│   Agent     │ ◄────────────────────── │  (Specialist)    │
└─────────────┘    Artifacts / Status   └────────┬─────────┘
                                                 │ MCP (stdio / JSON-RPC)
                                                 ▼
                                        ┌──────────────────┐
                                        │  Python Tool     │
                                        │  Server (Local)  │
                                        └──────────────────┘
```

The core insight: **the LLM never fabricates data**. Every fact in the final response is the output of a verified Python function — a database query, a file parse, an API call — observed by the LLM and woven into its reasoning.

---

## Protocol Deep Dives

### A. A2A: Agent-to-Agent Protocol

#### What it is

A2A is a **REST-based orchestration protocol** that defines how one agent (the Planner) assigns tasks to another agent (a Worker) and tracks progress until completion. Think of it as a job queue over HTTP: the Planner posts a job, the Worker picks it up, and the Planner polls until it's done.

#### Why it exists

Without A2A, multi-step tasks would require a single monolithic agent to handle everything — document parsing, web search, email sending — which limits specialization and creates a single point of failure. A2A lets each agent be a focused expert. The Planner speaks to all of them through a uniform interface.

#### How it works (step by step)

```
Step 1: Planner submits a task
  POST http://worker-agent:8002/tasks/send
  Body: { "id": "uuid", "message": { "role": "user", "parts": [...] } }

Step 2: Worker acknowledges immediately
  HTTP 202 Accepted
  Body: { "id": "uuid-123", "status": "submitted" }

Step 3: Planner polls for progress
  GET http://worker-agent:8002/tasks/uuid-123
  Response: { "status": "working", "artifacts": [] }

Step 4: Worker completes and returns artifacts
  GET http://worker-agent:8002/tasks/uuid-123
  Response: { "status": "completed", "artifacts": [{ "type": "data", "content": {...} }] }
```

#### Sequence diagram

```
Planner Agent                         Worker Agent
     │                                     │
     │── POST /tasks/send ───────────────► │
     │◄─ 202 Accepted (id: uuid-123) ───── │
     │                                     │  [Worker is processing...]
     │── GET /tasks/uuid-123 ────────────► │
     │◄─ 200 { status: "working" } ──────  │
     │── GET /tasks/uuid-123 ────────────► │
     │◄─ 200 { status: "completed",        │
     │         artifacts: [...] } ────────  │
     │                                     │
```

#### A2A message format

Each task payload carries a structured message with typed `parts`. This makes the protocol extensible — a part can be text, binary data, a file path, or a structured JSON blob:

```json
{
  "id": "706221bf-ddd9-4ef1-ae26-c72449b492d5",
  "message": {
    "role": "user",
    "parts": [
      {
        "type": "text",
        "text": "Search FDA MAUDE for Philips heart monitors."
      },
      {
        "type": "data",
        "data": { "file_path": "reports/safety.pdf" }
      }
    ]
  }
}
```

| Field | Purpose |
|---|---|
| `id` | UUID that uniquely identifies this task across all agents |
| `message.role` | Always `"user"` from the Planner's perspective |
| `parts[].type` | `"text"` for instructions, `"data"` for structured payloads, `"file"` for binary references |
| `artifacts` | The output objects returned by the Worker when status is `"completed"` |

---

### B. MCP: Model Context Protocol

#### What it is

MCP is a **local JSON-RPC protocol over stdio** that connects an LLM reasoning loop (inside an agent) to a set of trusted Python tools (a local tool server). The LLM describes what tool it wants to call, MCP executes the real Python function, and returns the actual result back as an observation. The LLM never guesses data — it only observes what the code returned.

#### Why it exists

LLMs hallucinate when asked to produce factual data from memory (dates, device IDs, clinical findings). MCP eliminates this by making the LLM a **reasoning engine** that decides *which* tool to call, while the tool itself always produces ground-truth output. The LLM sees the output, not invents it.

#### How it works (step by step)

```
Step 1: LLM decides it needs a tool
  LLM produces: { "name": "search_fda_maude", "arguments": { "device_category": "heart monitors" } }

Step 2: llm_loop.py serializes this as JSON-RPC and writes to the MCP server's stdin
  { "method": "tools/call", "params": { "name": "search_fda_maude", "arguments": {...} } }

Step 3: MCP server receives the call, executes the Python function
  Python: search_fda_maude(device_category="heart monitors") → returns list of records

Step 4: MCP server serializes the result and writes to stdout
  { "result": { "content": [{ "type": "text", "text": "Found 14 records: ..." }] } }

Step 5: llm_loop.py feeds this observation back into the LLM's context
  LLM now reasons using the actual data, not invented data
```

#### Architecture diagram

```
┌────────────────────────────────────┐
│         Agent Runtime              │
│                                    │
│   ┌──────────────┐                 │
│   │  Llama-3-70B │  ◄── Reasoning  │
│   └──────┬───────┘                 │
│          │  Tool Request           │
│   ┌──────▼───────┐                 │
│   │  llm_loop.py │                 │
│   └──────┬───────┘                 │
└──────────┼─────────────────────────┘
           │  JSON-RPC over stdio
           │
┌──────────▼─────────────────────────┐
│         MCP Tool Server            │
│                                    │
│   ┌──────────────────────────────┐ │
│   │  search_fda_maude()          │ │
│   │  read_pdf()                  │ │
│   │  read_excel()                │ │
│   │  fetch_eudamed_registry()    │ │
│   │  send_email_smtp()           │ │
│   └──────────────────────────────┘ │
└────────────────────────────────────┘
```

#### MCP tool call format

```json
{
  "method": "tools/call",
  "params": {
    "name": "search_fda_maude",
    "arguments": {
      "device_category": "heart monitors",
      "manufacturer": "Philips"
    }
  }
}
```

| Field | Purpose |
|---|---|
| `method` | Always `"tools/call"` for tool invocation |
| `params.name` | The Python function name registered in the tool server |
| `params.arguments` | Key-value arguments passed directly to the Python function |

#### Why stdio instead of HTTP?

Using `stdio` (standard input/output) for MCP means the tool server is a **child process** of the agent. This gives isolation (crashes don't take down the agent), zero network overhead, and a clean process boundary without authentication complexity. The agent spawns the server, they communicate through pipes, and the server is killed when the agent is done.

---

### C. How A2A and MCP Work Together

These two protocols operate at entirely different levels and never conflict:

| | A2A | MCP |
|---|---|---|
| **Level** | Inter-agent (network) | Intra-agent (local process) |
| **Transport** | HTTP REST | stdio (JSON-RPC) |
| **Who calls it** | Planner Agent | LLM reasoning loop inside an Agent |
| **What it does** | Routes tasks between agents | Executes Python tools within an agent |
| **Output** | Task artifacts | Tool observations |

In a single request, both protocols fire: A2A dispatches the task to the right agent, and then MCP fires inside that agent to execute the actual work. A2A is the highway; MCP is the engine.

---

## File Structure & Purpose

```
tidallock/
│
├── run_all.sh                  # Master startup script — launches all 9 FastAPI servers
├── .env                        # Secrets (OpenRouter API key, Twilio, Google OAuth)
│
├── planner/
│   ├── planner_agent.py        # FastAPI app on port 8001; task decomposition logic
│   ├── task_graph.py           # Builds and resolves the DAG of subtasks
│   └── llm_loop.py             # Core reasoning loop: feeds context to LLM, handles MCP calls
│
├── document/
│   ├── document_agent.py       # FastAPI app on port 8002; handles PDF/DOCX/XLSX tasks
│   └── mcp_file_tools.py       # MCP tool server: read_pdf, read_excel, write_word
│
├── research/
│   ├── research_agent.py       # FastAPI app on port 8003; web + regulatory search
│   └── mcp_research_tools.py   # MCP tool server: fetch_eudamed_registry, search_fda_maude, pubmed_search
│
├── comms/
│   ├── comms_agent.py          # FastAPI app on port 8004; messaging and calendar
│   └── mcp_comms_tools.py      # MCP tool server: send_email_smtp, send_sms, post_slack
│
├── data/
│   ├── data_agent.py           # FastAPI app on port 8005; computation and analysis
│   └── mcp_data_tools.py       # MCP tool server: run_regression, execute_sql, generate_plot
│
├── memory/
│   ├── memory_agent.py         # FastAPI app on port 8006; long-term context retrieval
│   └── mcp_memory_tools.py     # MCP tool server: store_embedding, semantic_search (ChromaDB)
│
├── browser/
│   ├── browser_agent.py        # FastAPI app on port 8007; visual web automation
│   └── mcp_browser_tools.py    # MCP tool server: playwright_navigate, screenshot, extract_text
│
├── scheduler/
│   ├── scheduler_agent.py      # FastAPI app on port 8008; cron-style job management
│   └── mcp_scheduler_tools.py  # MCP tool server: create_job, list_jobs, cancel_job
│
├── shared/
│   ├── task_store.py           # In-memory/persistent store for task state and artifacts
│   ├── artifact.py             # Artifact schema: typed output objects passed between agents
│   └── auth.py                 # Inter-agent API key validation middleware
│
└── ui/
    └── gradio_app.py           # Gradio web UI; input prompt, download reports, view logs
```

### Key file explanations

**`planner_agent.py`** — The brain of the system. Receives the raw user prompt, calls the LLM to decompose it into a JSON task graph (which tasks depend on which), dispatches subtasks to Worker agents over A2A, polls for completion, and synthesizes the final answer.

**`task_graph.py`** — Builds a directed acyclic graph (DAG) from the JSON plan. Resolves dependencies so that tasks only start when their inputs are ready. For example, the email task won't start until the regression result is available.

**`llm_loop.py`** — Shared by all agents. This is the core MCP client: it maintains a conversation with the LLM (Llama 3), detects when the LLM requests a tool call, serializes the call as JSON-RPC to the local MCP tool server via stdio, receives the result, and feeds it back into the LLM's context as an observation.

**`mcp_file_tools.py`** — A standalone Python process that exposes file-parsing functions over MCP. It registers `read_pdf`, `read_excel`, `write_word`, and similar functions. The Document Agent spawns this as a subprocess.

**`task_store.py`** — Holds the state of every in-flight task: its status (`submitted`, `working`, `completed`, `failed`) and its artifacts (the structured outputs). Agents write to this store; the Planner reads from it during polling.

**`artifact.py`** — Defines the standard schema for agent outputs. Every tool result is wrapped in an `Artifact` object with a `type` (e.g., `"table"`, `"text"`, `"file_path"`) and a `content` field. This is what gets passed in A2A payloads between agents.

**`gradio_app.py`** — The user-facing web interface. Accepts a natural language prompt, sends it to the Planner Agent, streams back status updates, and provides download links for any file artifacts (DOCX, XLSX, PDF) using a whitelist regex to prevent path traversal.

---

## Agent Registry

| Agent | Port | Trigger Keyword | Responsibility |
|---|---|---|---|
| **Planner** | 8001 | `plan` | Decomposes prompts into task graphs; orchestrates all other agents; synthesizes the final report |
| **Document** | 8002 | `doc` | Reads and writes PDF, DOCX, and XLSX files natively without OCR errors |
| **Research** | 8003 | `web` | Queries Tavily (general web), PubMed (clinical), FDA MAUDE (device safety), and EUDAMED (EU registry) |
| **Comms** | 8004 | `comms` | Sends emails (Gmail SMTP), SMS (Twilio), Slack messages, and creates calendar events |
| **Data** | 8005 | `data` | Runs Python-based regression, SQL queries, and generates plots in a sandboxed environment |
| **Memory** | 8006 | `memory` | Stores and retrieves long-term context using ChromaDB vector embeddings |
| **Browser** | 8007 | `browser` | Automates real browser sessions (Playwright) for sites with no API |
| **Scheduler** | 8008 | `cron` | Creates, lists, and cancels persistent recurring jobs (e.g., weekly safety checks) |

---

## Tools & Libraries

### LLM & Inference

| Library | Version | Purpose |
|---|---|---|
| `openrouter` | latest | Unified API gateway; routes requests to Llama-3-70B (or other models) |
| `llama-cpp-python` | optional | Local inference fallback if OpenRouter is unavailable |

### Agent Framework & APIs

| Library | Purpose |
|---|---|
| `fastapi` | Each agent runs as a FastAPI app; handles A2A REST endpoints (`/tasks/send`, `/tasks/{id}`) |
| `uvicorn` | ASGI server that runs each FastAPI app |
| `httpx` | Async HTTP client; used by the Planner to make A2A calls to Worker agents |
| `pydantic` | Schema validation for all A2A message payloads and artifacts |

### Document Processing (Document Agent)

| Library | Purpose |
|---|---|
| `pdfplumber` | Extracts text and tables from PDFs with high layout fidelity |
| `python-docx` | Reads and writes DOCX files |
| `openpyxl` | Reads and writes XLSX spreadsheets |
| `pandas` | Data manipulation layer; used after file parsing |

### Regulatory Research (Research Agent)

| Library | Purpose |
|---|---|
| `tavily-python` | General web search with semantic ranking |
| `requests` | HTTP calls to PubMed E-utilities and FDA MAUDE open APIs |
| `beautifulsoup4` | HTML parsing for sites without structured APIs |

### Communications (Comms Agent)

| Library | Purpose |
|---|---|
| `smtplib` (stdlib) | Gmail SMTP for sending emails |
| `twilio` | SMS sending |
| `slack-sdk` | Posting messages to Slack channels |
| `google-api-python-client` | Google Calendar event creation |

### Data & Analysis (Data Agent)

| Library | Purpose |
|---|---|
| `scikit-learn` | Linear regression, clustering, and other ML models |
| `scipy` | Statistical tests |
| `matplotlib` / `seaborn` | Plot generation (saved as PNG artifacts) |
| `sqlalchemy` | SQL query execution in sandboxed environments |
| `pandas` | Dataframe operations |

### Memory (Memory Agent)

| Library | Purpose |
|---|---|
| `chromadb` | Local vector database for semantic storage and retrieval |
| `sentence-transformers` | Produces embeddings from text for ChromaDB indexing |

### Browser Automation (Browser Agent)

| Library | Purpose |
|---|---|
| `playwright` | Headless Chromium browser automation; navigates, clicks, screenshots |
| `beautifulsoup4` | Parses HTML from Playwright's page source |

### Scheduling (Scheduler Agent)

| Library | Purpose |
|---|---|
| `apscheduler` | Persistent job scheduling (cron-style triggers, interval triggers) |
| `sqlalchemy` | Job store backend for persistence across restarts |

### Infrastructure

| Library | Purpose |
|---|---|
| `python-dotenv` | Loads `.env` secrets at startup |
| `gradio` | Web UI for user input and file downloads |
| `loguru` | Structured logging across all agents |

---

## End-to-End Data Lifecycle

Here is how a single user sentence moves through the entire system:

```
"Read data.xlsx, find the linear trend, and email results to rohan@example.com."
```

```
Step 1 — INGESTION (Gradio UI → Planner)
  gradio_app.py captures the NLP string and POSTs it to:
  POST http://localhost:8001/tasks/send

Step 2 — DECOMPOSITION (Planner + LLM)
  planner_agent.py feeds the prompt to Llama 3.
  LLM returns a JSON task graph:

  {
    "tasks": [
      { "id": "T1", "agent": "doc",  "action": "read_excel", "file": "data.xlsx", "depends_on": [] },
      { "id": "T2", "agent": "data", "action": "run_regression", "depends_on": ["T1"] },
      { "id": "T3", "agent": "comms","action": "send_email", "to": "rohan@example.com", "depends_on": ["T2"] }
    ]
  }

Step 3 — DISPATCH (A2A: Planner → Document Agent)
  Planner posts T1 to port 8002:
  POST http://localhost:8002/tasks/send
  { "id": "T1", "message": { "parts": [{ "type": "data", "data": { "file": "data.xlsx" } }] } }

Step 4 — TOOL EXECUTION (MCP: Document Agent → mcp_file_tools.py)
  document_agent.py's llm_loop.py decides to call read_excel.
  Writes to mcp_file_tools.py stdin:
  { "method": "tools/call", "params": { "name": "read_excel", "arguments": { "path": "data.xlsx" } } }
  Python executes: openpyxl reads the file → returns a JSON table.
  Result written to stdout → observed by LLM.

Step 5 — ARTIFACT STORAGE
  Document Agent wraps the table in an Artifact object and stores it in task_store.py:
  { "task_id": "T1", "status": "completed", "artifacts": [{ "type": "table", "content": {...} }] }

Step 6 — CONTEXT CASCADING (A2A: Planner polls → Data Agent)
  Planner polls GET http://localhost:8002/tasks/T1 → receives "completed" + artifact.
  Planner embeds the artifact as a data part in T2 and dispatches to port 8005.

Step 7 — REGRESSION (MCP: Data Agent → mcp_data_tools.py)
  data_agent.py's llm_loop.py calls run_regression with the table data.
  scikit-learn fits a LinearRegression model and returns slope, intercept, r².
  Result observed by LLM; artifact stored.

Step 8 — EMAIL (MCP: Comms Agent → mcp_comms_tools.py)
  comms_agent.py receives T3 with the regression result artifact.
  llm_loop.py calls send_email_smtp(to="rohan@example.com", body="Linear trend: slope=1.4, r²=0.97...").
  smtplib sends the email. Returns { "status": "sent" }.

Step 9 — FINAL SYNTHESIS (Planner)
  Planner receives "completed" from all three tasks.
  LLM synthesizes a human-readable summary of the entire lifecycle.
  Gradio UI displays the summary and offers any file artifacts for download.
```

---

## Worked Examples

### Example 1: Single-Agent Regulatory Search

**User prompt:** `"Find EUDAMED safety notices for 'IntelliVue' devices."`

**What happens:**

```
Planner receives prompt
  → LLM determines only one agent is needed: Research
  → Dispatches single task over A2A to port 8003

Research Agent (llm_loop.py) receives task
  → LLM decides to call: fetch_eudamed_registry
  → MCP call sent to mcp_research_tools.py:
    { "method": "tools/call", "params": { "name": "fetch_eudamed_registry",
      "arguments": { "device_category": "IntelliVue" } } }
  → Python function makes HTTP GET to EUDAMED public API
  → Returns list of EU device certificates as JSON

LLM observes the real data
  → Formats it into a markdown table artifact

Planner retrieves artifact via A2A
  → Synthesizes response: "Found 7 safety notices for IntelliVue devices..."
```

**Output:** A formatted markdown table with EU device certificate IDs, issue dates, and status fields. No hallucinated record IDs — every row came from the live EUDAMED API.

---

### Example 2: Multi-Agent Clinical Loop

**User prompt:** `"Summarize this radiology report (scan.pdf) and check if the findings correlate with any known FDA heart monitor issues."`

**What happens:**

```
Planner decomposes into 2 tasks (T1 → T2):

T1: Document Agent reads scan.pdf
  A2A dispatch → port 8002
  MCP call: read_pdf(path="scan.pdf")
  pdfplumber extracts text → LLM summarizes → Artifact:
  { "type": "text", "content": "Findings: Atrial Fibrillation detected. QRS complex irregular." }

T2: Research Agent queries FDA MAUDE (depends on T1)
  Planner passes T1 artifact as context in T2 payload
  MCP call: search_fda_maude(device_category="heart monitor", query="atrial fibrillation")
  Requests library calls FDA open API → Returns 12 adverse event reports

Planner receives both artifacts
  LLM merges patient findings with FDA data:
  "The patient's AF finding correlates with 4 FDA MAUDE reports filed for the Philips
   IntelliVue MX450 related to AF detection delays. Report IDs: MDR-2024-..."
```

**Output:** A structured clinical summary with direct references to FDA report IDs — grounded in real API data from both the PDF and the MAUDE database.

---

### Example 3: Document Generation with File Download

**User prompt:** `"Create test_report.docx with 3 paragraphs about AI agents."`

**What happens:**

```
Planner routes to Document Agent (single task)
  A2A dispatch → port 8002
  LLM inside Document Agent decides to call write_word

MCP call:
  { "method": "tools/call", "params": {
      "name": "write_word",
      "arguments": {
        "path": "output/test_report.docx",
        "text": "Paragraph 1: AI agents are autonomous systems...\nParagraph 2: ...\nParagraph 3: ..."
      }
    }
  }

python-docx executes, writes test_report.docx to output/
MCP returns: { "result": { "content": "File written to output/test_report.docx" } }

Artifact stored:
  { "type": "file_path", "content": "output/test_report.docx" }

Planner retrieves artifact, passes output path to Gradio UI
Gradio's whitelist regex validates path: r'^output/[a-zA-Z0-9_\-]+\.(docx|pdf|xlsx)$'
Download link rendered in UI
```

**Output:** A downloadable `test_report.docx` file, available directly in the Gradio "Download Reports" section.

---

### Example 4: Scheduled Recurring Safety Check

**User prompt:** `"Every Monday at 9am, check FDA MAUDE for new Philips heart monitor reports and email me a summary."`

**What happens:**

```
Planner routes to Scheduler Agent
  MCP call: create_job(
    cron="0 9 * * MON",
    task={
      "agent_chain": ["research", "comms"],
      "research_query": "Philips heart monitor FDA MAUDE",
      "email_to": "user@example.com"
    }
  )

APScheduler persists this job to SQLite via SQLAlchemy
Job ID returned as artifact

Every Monday at 9am, the Scheduler fires:
  → A2A dispatch to Research Agent (MAUDE query)
  → Research artifact passed to Comms Agent
  → Email sent with that week's findings
```

**Output:** A persistent recurring job that survives server restarts, running fully automatically.

---

## Deployment & Security

### Startup

```bash
# Launch all 9 FastAPI servers (ports 8001–8008 + Gradio on 7860)
./run_all.sh
```

Each agent runs as an independent `uvicorn` process. `run_all.sh` uses `&` to background each process and writes logs to `logs/<agent_name>.log`.

### Credentials (`.env`)

```
OPENROUTER_API_KEY=sk-or-...      # LLM inference via OpenRouter
TWILIO_ACCOUNT_SID=AC...          # SMS sending
TWILIO_AUTH_TOKEN=...
GMAIL_USER=you@gmail.com
GMAIL_APP_PASSWORD=...            # Gmail App Password (not account password)
GOOGLE_CLOUD_CREDENTIALS=...      # Google Calendar OAuth JSON
TAVILY_API_KEY=tvly-...           # Web search
```

### Inter-Agent Authentication

All A2A calls between agents include a shared `X-Agent-Token` header validated by the `auth.py` middleware. This prevents any external process from injecting fake tasks into the agent network.

### File Download Security

The Gradio UI uses a strict whitelist regex before serving any file path from artifacts:
```python
import re
SAFE_PATH = re.compile(r'^output/[a-zA-Z0-9_\-]+\.(docx|pdf|xlsx|csv|png)$')
```
Any artifact `file_path` that doesn't match is rejected, preventing path traversal attacks.

### MCP Process Isolation

Each MCP tool server runs as a **subprocess** of its agent, not a shared network service. If a tool crashes, it takes down only that tool call — not the agent, not the network, not other agents.
