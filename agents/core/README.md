# Core Platform Agents

The `core/` directory contains the generalized orchestration and intelligence microservices that handle the "cognitive load" of TidalLock. These agents act independently of hardware integrations to facilitate generic data retrieval, synthesis, and workflow logic.

## 🧠 Components & Features

### 1. The Planner Agent (`planner/planner_agent.py`)
The ultimate decision-making node. 
- **Feature:** It receives a natural language query, bridges to the LLM loaded with `task_decomposition.txt`, and generates an array of dependencies dynamically determining which worker agent is suited for the payload.
- **API Flow:** Automatically uses `httpx` and `asyncio.gather` for non-blocking HTTP dispatching, continuously polling child APIs to update the Gradio interactive flow logging system.

### 2. The Data Agent (`data/data_agent.py`)
The empirical validation system.
- **Feature:** Tied explicitly to `mcp_data_tools.py` SQLite parsing hooks. Used to fetch logs from `audit.db` or run mathematical python expressions natively.

### 3. The Document Agent (`document/document_agent.py`)
The semantic reader module. 
- **Feature:** When a user uploads a PDF or DOCX file, the planner tasks this node to ingest the buffer streams, clean structural formatting issues, and run high-latency summarisation techniques against it without blocking standard operations.

### 4. The Comm & Research Agents
Outbound integration workers linking internal cognitive results towards the external internet layer using tools like `tavily` web search APIs or `aiosmtplib`.

## 📦 Imported Libraries
- `httpx` (Asynchronous HTTP polling)
- `sqlite3` (Audit persistence)
- `asyncio` (Task pooling)
- `json` & `re` (Syntactical parsing)

## 🔮 Future Scope
- **Streaming Handlers:** Migrate the HTTP polling structure inside the planner (`while True: sleep(0.5)`) to Server Sent Events (SSE) or WebSockets to instantly trigger upstream completions saving arbitrary idle loops across the A2A network.
