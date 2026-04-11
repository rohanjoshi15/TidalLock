"""
Research Agent.
Worker: web research tasks.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.base_agent import create_agent_app, Message
from agents.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Research Agent",
    "description": "Worker agent for searching the web and pulling live information.",
    "url": "http://localhost:8003",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "web", "name": "Web Research", "description": "Search, scrape, and synthesise web info"}]
}

async def run_research_agent(task_id: str, message: Message, task_store: dict) -> None:
    print(f"[Research] Task {task_id} received: {message.parts[0].text if message.parts else 'No text'}")
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Research Agent. Your ONLY job is to search the web and pull live information.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task and any 'REQUIRED CONTEXT FROM PREVIOUS TASKS'.\n"
            "2. Synthesize findings strictly based on tool outputs.\n"
            "3. CRITICAL: If the tool output does NOT contain exact concrete numbers/prices, DO NOT invent variables like 'xxx.xxx'. State clearly that live prices are obscured.\n"
            "4. Execute the appropriate tool immediately. Output the JSON exact tool call only.\n\n"
            "TOOL SELECTION RULES:\n"
            "- If the task involves flights, airlines, airfare, booking, or travel between two cities/airports: "
            "you MUST use the `search_live_flights` tool. Extract the origin airport code, destination airport code, "
            "and date from the task. Do NOT use web_search or search_and_summarise for flight queries.\n"
            "- For all other web research tasks: use web_search, search_and_summarise, fetch_page, or extract_article as appropriate.\n\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"search_live_flights\",\n"
            "  \"arguments\": {\"origin_code\": \"JFK\", \"destination_code\": \"LHR\", \"date\": \"2025-02-01\"}\n"
            "}\n"
            "```"
        )

        print(f"[Research] Starting LLM loop with MCP...")
        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["web"],
            model=LLM_WORKER,
            max_tokens=MAX_TOKENS_WORKER,
        )
        print(f"[Research] LLM loop completed. Result length: {len(result)}")

        task_store[task_id].update({
            "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
            "artifacts": [{"name": "result", "parts": [{"type": "text", "text": result}], "index": 0}]
        })
    except Exception as e:
        print(f"[Research] Task failed: {e}")
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

app = create_agent_app(run_research_agent, AGENT_CARD)