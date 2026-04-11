
"""
Scheduler Agent (Refactored - No Hardcoding).
Worker: MCP-driven task scheduling.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.base_agent import create_agent_app, Message
from agents.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Scheduler Agent",
    "description": "Agent for scheduling regular recurring tasks via MCP tools.",
    "url": "http://localhost:8008",
    "version": "1.1.0",
    "capabilities": {},
    "skills": [{"id": "scheduler", "name": "Task Scheduler", "description": "Schedules cron and interval repeating tasks via tools."}]
}

async def run_scheduler_agent(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Scheduler Agent. Your ONLY job is to manage the scheduling of recurring tasks.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task and any 'REQUIRED CONTEXT FROM PREVIOUS TASKS'.\n"
            "2. Ensure you strictly identify the required trigger type and goal from the input.\n"
            "3. Execute the appropriate tool immediately. Output the JSON exact tool call only.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"list_jobs\",\n"
            "  \"arguments\": {}\n"
            "}\n"
            "```"
        )

        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["scheduler"],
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

app = create_agent_app(run_scheduler_agent, AGENT_CARD)
