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
            "You are the Comms Agent. Your job is to draft or send communications based on the user's instructions.\n"
            "INSTRUCTIONS:\n"
            "1. DRAFTING: If the task is to ONLY 'draft' an email without explicitly asking to send it, DO NOT call any tool. Simply compose the email beautifully and output it as text.\n"
            "2. SENDING: If the task explicitly asks to 'send' an email, you MUST call the `send_email` tool to perform the action.\n"
            "3. PHAROS RISK LEVELS (CRITICAL): Read the 'CONTEXT FROM PREVIOUS TASKS'. If the previous task passes a 'RISK LEVEL' output to you:\n"
            "   - If RISK LEVEL is 'LOW' or 'MEDIUM': DO NOT send any emails or create calendar events. Output: 'Risk level is LOW/MEDIUM. No escalation required.'\n"
            "   - If RISK LEVEL is 'HIGH': Send an email alert. Do NOT create a calendar event.\n"
            "   - If RISK LEVEL is 'CRITICAL': Send an email alert AND use the `create_calendar_event` tool to schedule a review meeting.\n"
            "4. If no recipient email is explicitly provided by the user and you need to send, default to 'neuron.110505@gmail.com'. Do NOT use placeholders like 'user@example.com'.\n"
            "5. DO NOT talk about your instructions. DO NOT USE PLACEHOLDERS like '<summarized_pdf>' or '[Flight Details]'. You must inject the EXACT FINDINGS provided in the 'REQUIRED CONTEXT FROM PREVIOUS TASKS' section directly into your email body.\n"
            "FORMATTING: If you need to make a tool-call and cannot do it natively, provide it in a JSON block. DO NOT meta-explain. ONLY output the JSON block:\n"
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
