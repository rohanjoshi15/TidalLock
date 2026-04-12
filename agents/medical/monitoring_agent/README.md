# IntelliVue Agent (Monitoring)

The `monitoring_agent.py` bridges the global TidalLock orchestration planner safely to the isolated clinical telemetry SQLite database. 

## 🩺 System Routing Flow & MCP Isolation
The `Monitoring Agent` acts dynamically exclusively through its specific binding inside `mcp_servers/intellivue_mcp_server.py`. 

**Prompt Restrictive Pathing:**
By explicitly intercepting constraints using `prompts/task_decomposition.txt` within the Core Planner mode settings (*"give me a list of the patients"*), TidalLock prevents user context commands from spinning into generalist tool handlers (`data_agent`) allowing simple queries against complex ICU endpoints perfectly.

## 📦 Libraries & Bindings
- Depends upon the root project abstraction wrappers (`create_agent_app`, `base_agent.py`, `llm_loop.py`).
- Consumes massive systemic bounds against the specific Anthropic/OpenRouter logic APIs (e.g., Llama 3.3). 

## 🔮 Future Scope
- **Streaming WebSockets:** Push automated critical data sets proactively back into the global pipeline stream automatically when a manual worker requests explicit status summaries minimizing local execution overheads dynamically.
