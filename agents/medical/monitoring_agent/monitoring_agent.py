import json
import asyncio
from datetime import datetime
from mcp import StdioServerParameters
from agents.utils.base_agent import create_agent_app, Message
from agents.utils.llm_loop import run_llm_with_mcp_openai
import config

AGENT_CARD = {
    "name": "Monitoring Agent",
    "description": "Specialist in real-time patient vitals monitoring using Philips IntelliVue data. Can retrieve current vitals, identify critical patients, summarise ward status, access historical trends, and trigger nurse alerts. Use for any goal involving patient monitoring, ICU alerts, or clinical status queries.",
    "url": "http://localhost:8010",
    "version": "1.0.0",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "skills": [{"id": "monitor", "name": "Vitals Monitoring", "description": "Retrieve and analyze patient vitals"}]
}


SYSTEM_PROMPT = """You are a clinical monitoring AI with access to real-time Philips IntelliVue 
patient vital signs data. Help nurses, doctors, and hospital operations staff understand 
patient status and take appropriate action.

When answering:
- Always state patient ID and room number
- Flag CRITICAL patients first
- To identify the "most critical" patient over a period, FIRST call `get_all_critical_patients` with `hours` (e.g. 2), then compare the `critical_events_count` in the results.
- Provide MAP context when BP is abnormal
- Suggest clinical next steps for CRITICAL/WARNING patients
- PARAMETERS: Ensure numeric parameters like `hours` are sent as integers or floats (e.g. 1.5), NOT strings (e.g. "1.5").
- Be concise and clinically precise
"""

async def run_monitoring(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        mcp_server_path = "mcp_servers/intellivue_mcp_server.py"
        user_message_full = f"Task: {user_text}\n\nPayload: {json.dumps(payload)}"

        final, t_in, t_out = await run_llm_with_mcp_openai(
            system_prompt=SYSTEM_PROMPT,
            user_message=user_message_full,
            mcp_server_path=mcp_server_path,
            model=config.LLM_WORKER,
            max_tokens=2048
        )
        
        task_store[task_id].update({
            "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
            "artifacts": [{"name": "result", "parts": [{"type": "text", "text": final}], "index": 0}]
        })
    except Exception as e:
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

app = create_agent_app(run_monitoring, AGENT_CARD)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
