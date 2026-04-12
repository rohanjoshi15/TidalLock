# Agents Operations Framework

The `agents/` root directory contains the foundational, structural abstraction classes mandatory for wrapping massive LLMs in a deterministic, HTTP A2A (Agent-to-Agent) microservice protocol.

## 🧱 The Architecture Concept
Instead of running a single python program with functional imports, TidalLock leverages heavily independent agents. This enables horizontal scaling. If the document agent is heavily loaded spinning up PDF parsers, it will not bottleneck the Planner or the local Monitoring agent. 

Each agent exists purely to process `POST /tasks/send` and respond sequentially to `GET /tasks/{task_id}` via the standard `base_agent.py` FastAPI endpoint logic.

## 📂 Core Utility Mappings
* **`utils/base_agent.py`**: Exports the standard `create_agent_app()` abstract factory function. It establishes the global Pydantic data models (`Message`, `Artifact`, `TaskStatus`) enforcing strict type safety on data pushed between varying nodes.
* **`utils/llm_loop.py`**: The underlying Model Context Protocol execution engine. Handles the `run_llm_with_mcp_openai` function which manages the while-loop of fetching dynamic tools via HTTP `list_tools`, interpreting execution boundaries, and passing natural language variables into structured JSON API triggers.

## 🔗 Sub-Divisions
* [**`core/`**](core/README.md): Contains general-purpose system intelligence (e.g. Planning, Web Browsing, Internet Research).
* [**`medical/`**](medical/README.md): Contains the highly specialized local physical intelligence (e.g. Hardware interceptors, clinical evaluations).

## 🔮 Future Scope
* **P2P Agent Autiscovery:** Implement a native handshake protocol so newly spun-up hardware agents can dynamically register themselves onto the `planner` node via semantic capabilities without hardcoded port lookups.
* **Rate-Limit Chokes:** Augment `base_agent.py` with Token Bucket limit algorithms to prevent the planner from infinitely spinning a loop against the LLM if a child agent permanently errors during A2A HTTP requests.
