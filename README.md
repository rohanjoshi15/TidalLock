# 🌊 TidalLock: Universal MCP Multi-Agent Framework

**TidalLock** is an advanced, fully distributed, asynchronous multi-agent orchestration framework. It utilizes the **Model Context Protocol (MCP)** to tightly bind distinct capabilities—ranging from live clinical hardware telemetry to automated web research and asynchronous email routing—into a seamless mesh network of intelligent agents.

## 🎯 Project Overview
TidalLock is designed to eliminate context-window dilution. Instead of relying on one massive LLM with hundreds of tools, the system employs a **Core Planner** which accepts a human request, decomposes the logical requirements, builds a Directed Acyclic Graph (DAG) of explicit subtasks, and dynamically dispatches payloads over an HTTP Agent-to-Agent (A2A) REST API to highly specialized micro-workers.

### 🌟 Key Ecosystem Features
- **Deterministic Clinical Intelligence:** Natively intercepts mock `HL7`/`Gateway JSON` network packets from simulated Philips IntelliVue patient monitors natively, mathematically evaluating critical vitals and pushing live notifications.
- **Model Context Protocol (MCP):** Dynamic schema loading via the Anthropic `mcp` library bridging Llama-3.3 70B directly to OS-level python functions.
- **Pure Async Architecture:** Every single agent instance runs securely in parallel as a completely detached FastAPI+Uvicorn Docker/Microservice pod. 
- **Central Event Queue:** Leverages **Redis** for stateful multi-threaded pub/sub UI-stream injection.
- **Graphical Interactivity:** Ships with a monolithic **Gradio** web interface offering real-time streaming telemetry and execution graph visualizers.

## 🏗️ Directory Map & Code Structure
To maintain absolute modular isolation, the repository uses strict boundary context subdirectories. Delve into the specific folders below for their detailed `README.md` implementations:

* 📁 **[`agents/`](agents/README.md)**: The standard REST API agent wrappers (`base_agent.py`, `llm_loop.py`).
  * 📁 **[`core/`](agents/core/README.md)**: Standard multi-modal intelligence agents (`planner`, `document`, `research`, `data`, `comms`).
  * 📁 **[`medical/`](agents/medical/README.md)**: Highly specialized healthcare intelligence wing.
    * 💉 **[`intellivue_pipeline/`](agents/medical/intellivue_pipeline/README.md)**: Deterministic 6-stage telemetry processing loop.
    * 🔌 **[`intellivue_simulator/`](agents/medical/intellivue_simulator/README.md)**: Standalone FastAPI hardware simulator endpoint generating dummy HL7 data.
    * 🤖 **[`monitoring_agent/`](agents/medical/monitoring_agent/README.md)**: LLM bridge accessing to the telemetry database.
* 🛠️ **[`mcp_servers/`](mcp_servers/README.md)**: The functional Python sandbox for all the `call_tool` implementations powering the MCP mesh.

## 🚀 Getting Started

### 1. Prerequisites
Ensure you are running on an environment that supports Linux POSIX signals and Redis caching.
* **Python 3.10+**
* **Redis Queue:** `$ sudo apt install redis-server && sudo systemctl start redis-server`

### 2. Environment Configurations
TidalLock bridges directly with external APIs (LLM orchestration, Email dispatch, Medical Web lookups). Generate a `.env` file at the root.

```env
# ── LLM Authentication ────────────────────────────────────────────────────────
USE_OPENROUTER=true
LLM_PLANNER=meta-llama/llama-3.3-70b-instruct
OPENROUTER_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_claude_fallback_here

# ── General Microservice Overheads ──────────────────────────────────────────
AGENT_API_KEY=your_random_64_bit_key # Secures internal A2A POST requests
REDIS_URL=redis://localhost:6379/0

# ── Comms / Web APIs ────────────────────────────────────────────────────────
GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_google_app_password
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_google_app_password
TAVILY_API_KEY=your_tavily_key
```

### 3. Firing up the Cluster
The most efficient baseline evaluation is simply booting up the comprehensive master script. Operations include booting 10 isolated Uvicorn microservices in parallel against detached threads.
```bash
./run_all.sh
```

Navigate to the locally hosted instance: `http://localhost:7860`

## 🔮 Future Scope & Improvements
1. **Docker Compose & Swarm Migration:** Eliminate the `run_all.sh` shell loop in favor of a rigid `docker-compose` topology.
2. **Dynamic Semantic Routing:** Swap the `task_decomposition.txt` deterministic mapping for a fully trained classification Vectorstore.
3. **Enterprise HL7 Production Streaming:** Detach from the `intellivue_simulator` towards a real-world MLLP TCP listener queue using active Philips proprietary network decoders.
