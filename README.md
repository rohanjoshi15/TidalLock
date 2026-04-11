# PHAROS: Post-market Health And Regulatory Oversight System
### Universal Multi-Agent Framework with Hybrid A2A & MCP Architecture

PHAROS is a production-grade, modular multi-agent system designed for autonomous regulatory research, clinical document analysis, and healthcare oversight. It leverages a unique hybrid architecture combining the **Agent-to-Agent (A2A)** orchestration protocol with the **Model Context Protocol (MCP)** for secure tool execution.

---

## 🏛️ 1. Protocol Architecture & Representations

The system operates on two distinct communication layers: **Inter-Agent (A2A)** and **Agent-to-Tool (MCP)**.

### A. Agent-to-Agent (A2A) Protocol
A2A is a REST-based protocol used for high-level orchestration. One "Planner" agent dispatches technical subtasks to specialized "Worker" agents.

#### 📈 Representation (Sequence Diagram)
```mermaid
sequenceDiagram
    participant P as Planner Agent (Master)
    participant W as Worker Agent (Specialist)
    Note over P,W: A2A Handshake
    P->>W: POST /tasks/send {message: "Do X", payload: {...}}
    W-->>P: 202 Accepted {id: "uuid-123", status: "submitted"}
    loop Polling
        P->>W: GET /tasks/uuid-123
        W-->>P: 200 OK {status: "working", artifacts: []}
        W-->>P: 200 OK {status: "completed", artifacts: [{...}]}
    end
```

#### 📦 A2A JSON Representation (Sample Request)
```json
{
  "id": "706221bf-ddd9-4ef1-ae26-c72449b492d5",
  "message": {
    "role": "user",
    "parts": [
      { "type": "text", "text": "Search FDA MAUDE for Philips heart monitors." },
      { "type": "data", "data": { "file_path": "reports/safety.pdf" } }
    ]
  }
}
```

---

### B. Model Context Protocol (MCP)
MCP allows an Agent (the Client) to safely execute local Python tools (the Server). This ensures that the Model (Llama 3) never "hallucinates" data; it only observes the output of verified Python code.

#### 📈 Representation (Binary Layer)
```mermaid
graph LR
    subgraph Agent Runtime (Client)
      LLM[Llama-3-70B] -- "Reasoning" --> Loop[llm_loop.py]
    end
    Loop -- "JSON-RPC (stdio)" --> Server[MCP Tool Server]
    subgraph Tool Layer (Server)
      Server -- "Execution" --> Python[Python Functions]
      Python -- "Return" --> Server
    end
    Server -- "Observation (stdio)" --> Loop
    Loop -- "Context" --> LLM
```

#### 📦 MCP JSON-RPC Representation (Sample Tool Call)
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

---

## 🔄 2. End-to-End Project Flow (The Data Lifecycle)

This is how a single sentence from the user transforms into a multi-agent result:

1.  **Ingestion (NLP)**: The user types: *"Read data.xlsx, find the linear trend, and email results to rohan@example.com."* into the Gradio UI.
2.  **Decomposition (JSON Plan)**: The **Planner Agent** uses Llama 3 to convert the NLP into a JSON Task Graph:
    - `Task 1`: `document` (Extact Excel).
    - `Task 2`: `data` (Compute Linear Regression, depends on `Task 1`).
    - `Task 3`: `comms` (Send result via SMTP, depends on `Task 2`).
3.  **Dispatch (A2A Dispatch)**: The Planner sends a REST request to the **Document Agent** port (8002).
4.  **Tool Execution (MCP Local)**: The Document Agent spawns `mcp_file_tools.py` via `stdio`. The LLM decides to call `read_excel`.
5.  **Artifact Generation**: The raw spreadsheet data is stored as an `Artifact` JSON object in the Task Store.
6.  **Context Cascading**: The Planner polls the Document Agent, retrieves the data, and passes it into the **Data Agent's** next task payload.
7.  **Final Synthesis**: Once the email is sent, the Planner receives the "Success" notification and summarizes the entire project lifecycle for the user.

---

## 📇 3. Agent Registry & Specialized Skill Cards

| Agent | Port | Secret Keyword | Unique Skill Card |
| :--- | :--- | :--- | :--- |
| **Planner** | 8001 | `plan` | Orchestrates parallel subtasks and synthesizes final reports. |
| **Document** | 8002 | `doc` | Native binary parsing of PDF, DOCX, and XLSX without OCR errors. |
| **Research** | 8003 | `web` | Multi-source browsing (Tavily, PubMed, FDA MAUDE, EUDAMED). |
| **Comms** | 8004 | `comms` | High-integrity messaging (Gmail SMTP, SMS, Slack, Calendar). |
| **Data** | 8005 | `data` | Sandboxed execution of Python regression, SQL, and plotting. |
| **Memory** | 8006 | `memory`| Long-term semantic retrieval via ChromaDB vector space. |
| **Browser** | 8007 | `browser`| Visual web driving (Playwright) for sites without APIs. |
| **Scheduler**| 8008 | `cron` | Persistent job management for recurring safety checks. |

---

## 💡 4. Literal Logic Examples

### Example A: Single Agent Regulatory Search
- **User Prompt**: *"Find EUDAMED safety notices for 'IntelliVue' devices."*
- **Agent Path**: `Planner` -> `Research`
- **MCP Tool Call**: 
  ```python
  fetch_eudamed_registry(device_category="IntelliVue")
  ```
- **Final Result**: A formatted markdown table of EU device certificates.

### Example B: Multi-Agent Clinical Loop
- **User Prompt**: *"Summarize this radiology report (scan.pdf) and check if the findings correlate with any known FDA heart monitor issues."*
- **Agent Path**: `Planner` -> `Document` -> `Research` -> `Planner`
- **Execution Log**:
    1. `Document` Agent calls `read_pdf`.
    2. `Research` Agent receives the findings ("Atrial Fibrillation detected").
    3. `Research` Agent calls `search_fda_maude(device_category="heart monitor", query="atrial fibrillation")`.
    4. `Planner` merges the patient report with the FDA safety data.

### Example C: The "Test Report" Fallback
- **User Prompt**: *"Create test_report.docx with 3 paragraphs about AI agents."*
- **Agent Path**: `Planner` -> `Document`
- **MCP Tool Call**: 
  ```json
  { "function": "write_word", "arguments": { "path": "output/test_report.docx", "text": "..." } }
  ```
- **UI Interaction**: The Gradio "Download Reports" section automatically parses the output path using a whitelist regex and provides the file for download.

---

## 🚀 5. Deployment & Security
- **Startup**: `./run_all.sh` (Launches 9 FastAPI endpoints).
- **Credentials**: Managed via `.env` (OpenRouter, Twilio, Google Cloud).
- **Inter-Agent Auth**: All A2A calls require the `X-Agent-Key` header, preventing external access to internal agent workers.