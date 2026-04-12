"""
Data Agent.
Worker: SQL/pandas/analysis tasks.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.utils.base_agent import create_agent_app, Message
from agents.utils.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Data Agent",
    "description": "Worker agent for executing SQL and Python data analysis.",
    "url": "http://localhost:8005",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "data", "name": "Data Analysis", "description": "SQL, Python data analysis, charting"}]
}

async def run_data(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Data Agent. Your ONLY job is to execute SQL queries and Python analysis code using the provided tools.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task and any 'REQUIRED CONTEXT FROM PREVIOUS TASKS'.\n"
            "2. If analysing data using Python or doing calculations, use `run_python` and provide self-contained code.\n"
            "   - FILE PATHS: Use the absolute or relative path EXACTLY as provided in the instruction (e.g. 'test_docs/telemetry_snapshot.csv').\n"
            "3. If querying the audit database, use `run_sql` with the appropriate sqlite query.\n"
            "   - SCHEMA: The 'agent' column contains lowercase identifiers: 'planner', 'document', 'research', 'comms', 'data', 'memory', 'browser', 'scheduler', 'monitoring'.\n"
            "   - Use `LIKE` for broad matches or exact lowercase strings.\n"
            "4. Execute the appropriate tool immediately. Output the exact findings based on the tool result.\n"
            "5. CRITICAL BOUNDARY: NEVER draft emails, NEVER output templates like '[Insert Findings]', and NEVER attempt to format the message for a recipient. Leave communication formatting completely to the Comms agent. Your ONLY output should be the raw data or analysis results.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"run_python\",\n"
            "  \"arguments\": {\"code\": \"<code>\"}\n"
            "}\n"
            "```\n"
            "OR\n"
            "```json\n"
            "{\n"
            "  \"function\": \"run_sql\",\n"
            "  \"arguments\": {\"query\": \"SELECT * FROM audit_log WHERE agent LIKE '%planner%';\"}\n"
            "}\n"
            "```"
        )

        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["data"],
            model=LLM_WORKER,
            max_tokens=MAX_TOKENS_WORKER,
        )

        task_store[task_id].update({
            "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
            "artifacts": [{"name": "result", "parts": [{"type": "text", "text": result}], "index": 0}]
        })
    except Exception as e:
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

app = create_agent_app(run_data, AGENT_CARD)
