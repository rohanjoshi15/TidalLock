
"""
Browser Agent (Refactored - No Redundant Loop).
Worker: MCP-driven web interactions via Playwright.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.base_agent import create_agent_app, Message
from agents.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Browser Agent",
    "description": "Worker agent for performing web browser interactions via tools.",
    "url": "http://localhost:8007",
    "version": "1.1.0",
    "capabilities": {},
    "skills": [{"id": "browser", "name": "Web Automator", "description": "Can browse websites, fill forms, and take screenshots."}]
}

async def run_browser_agent(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Browser Agent. Your ONLY job is to perform web browser interactions using the provided tools.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task and any 'REQUIRED CONTEXT FROM PREVIOUS TASKS'.\n"
            "2. Execute the appropriate tool immediately to fulfil the goal.\n"
            "3. If a tool reports [[SUCCESS]], proceed to the next step or explicitly finish.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"goto\",\n"
            "  \"arguments\": {\"url\": \"<url>\"}\n"
            "}\n"
            "```"
        )

        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["browser"],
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

app = create_agent_app(run_browser_agent, AGENT_CARD)
