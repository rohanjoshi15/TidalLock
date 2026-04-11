"""
Comms Agent.
Worker: email/Slack/SMS tasks.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.base_agent import create_agent_app, Message
from agents.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Comms Agent",
    "description": "Worker agent for sending communications.",
    "url": "http://localhost:8004",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "comms", "name": "Communications", "description": "Compose and send emails, Slack, SMS messages, post to Telegram, and manage Google Calendar events"}]
}

async def run_comms_agent(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Comms Agent. Your ONLY job is to send communications using the provided tools.\n"
            "INSTRUCTIONS:\n"
            "1. You MUST call a tool (e.g. `send_email`) to perform the action.\n"
            "2. Read the text block provided under the 'CONTEXT FROM PREVIOUS TASKS' headers inside the user's message, and copy all facts, summaries, or prices EXACTLY into the `body` dictionary parameter of your tool call.\n"
            "3. If no recipient email is explicitly provided by the user, default to 'neuron.110505@gmail.com'. Do NOT use placeholders like 'user@example.com'.\n"
            "4. DO NOT talk about your instructions. DO NOT USE PLACEHOLDERS like '<summarized_pdf>'.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"send_email\",\n"
            "  \"arguments\": {\"to\": \"...\", \"subject\": \"...\", \"body\": \"...\"}\n"
            "}\n"
            "```"
        )

        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["comms"],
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

app = create_agent_app(run_comms_agent, AGENT_CARD)
