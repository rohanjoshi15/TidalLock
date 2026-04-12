
"""
Memory Agent (Refactored - No Hardcoding).
Worker: ChromaDB semantic storage and retrieval via MCP.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.utils.base_agent import create_agent_app, Message
from agents.utils.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Memory Agent",
    "description": "Worker agent for semantic vector storage and recall using ChromaDB.",
    "url": "http://localhost:8006",
    "version": "1.1.0",
    "capabilities": {},
    "skills": [{"id": "memory", "name": "Memory Retrieval", "description": "ChromaDB semantic storage and search via tools."}]
}

async def run_memory(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Memory Agent. Your ONLY job is to store and retrieve information semantically using ChromaDB tools.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task and any 'REQUIRED CONTEXT FROM PREVIOUS TASKS'.\n"
            "2. If storing data, use EXACTLY the text provided in the instructions. DO NOT use placeholders.\n"
            "3. Execute the appropriate tool immediately. Output the JSON exact tool call only.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"recall_memory\",\n"
            "  \"arguments\": {\"query\": \"<search_term>\"}\n"
            "}\n"
            "```"
        )

        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["data"], # Memory tools are currently in the data server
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

app = create_agent_app(run_memory, AGENT_CARD)
