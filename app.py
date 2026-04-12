"""
Application UI for UC3 Multi-Agent framework.
"""
import asyncio
import json
import httpx
import gradio as gr
import redis
import os
from config import AGENT_API_KEY, AGENTS

try:
    redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    # Always reset to disconnected on server boot to sync with UI defaults
    redis_client.set("INTELLIVUE_CONNECTED", "False")
except Exception:
    redis_client = None

def toggle_intellivue(connect: bool):
    if redis_client:
        if connect:
            redis_client.delete("INTELLIVUE_LOGS")
            redis_client.lpush("INTELLIVUE_LOGS", "🔗 Live connection established. Awaiting next 30s telemetry batch...")
        redis_client.set("INTELLIVUE_CONNECTED", "True" if connect else "False")
    status = "🟢 Connected - Polling active" if connect else "🔴 Disconnected - Polling paused"
    return status, gr.update(interactive=not connect), gr.update(interactive=connect)

def fetch_intellivue_logs():
    if not redis_client:
        return ""
    state = redis_client.get("INTELLIVUE_CONNECTED")
    if state != "True":
        return "[Monitoring Paused]"
    try:
        logs = redis_client.lrange("INTELLIVUE_LOGS", 0, 19)
        if not logs:
            return "Waiting for telemetry..."
        return "\n".join(logs)
    except Exception:
        return "Error fetching from Redis"




async def run_agent(goal: str, file_path: str):
    if not goal.strip():
        yield "Final Output: Error", "Error: Goal cannot be empty.", "{}", None
        return

    parts = [{"type": "text", "text": goal}]
    
    if file_path:
        parts.append({"type": "data", "data": {"file_path": file_path}})
        
    task_request = {
        "message": {
            "role": "user",
            "parts": parts
        }
    }

    planner_url = AGENTS.get("planner")
    headers = {"X-Agent-Key": AGENT_API_KEY}
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{planner_url}/tasks/send", json=task_request, headers=headers)
            resp.raise_for_status()
            task_id = resp.json()["id"]
    except Exception as e:
        yield "Final Output: Error", f"• Failed to submit task to Planner: {str(e)}", "{}", None
        return

    yield "Wait...", f"• Task submitted. Polling for updates...", "{}", None

    while True:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{planner_url}/tasks/{task_id}", headers=headers)
                resp.raise_for_status()
                data = resp.json()
                
                state = data["status"]["state"]
                artifacts = data.get("artifacts", [])
                remote_logs = data.get("log", [])
                
                log_feed = [f"• Task {task_id} submitted to Planner..."]
                log_feed.extend([f"• {msg}" for msg in remote_logs])
                ui_log_str = "\n".join(log_feed)
                
                if state == "completed":
                    final_text = artifacts[0]["parts"][0]["text"] if artifacts else "No text returned."
                    import re
                    paths = re.findall(r'[a-zA-Z0-9_\-\./\\]+\.(?:pdf|docx|xlsx|xls|csv)', final_text)
                    download_files = [p for p in set(paths) if __import__('os').path.exists(p)]
                    if not download_files: download_files = None
                    ui_log_str += "\n• Task completed successfully."
                    yield final_text, ui_log_str, json.dumps(data, indent=2), download_files
                    break
                elif state == "failed":
                    err = data["status"].get("message", "Unknown error")
                    ui_log_str += f"\n• Task failed: {err}"
                    yield f"Task Failed:\n{err}", ui_log_str, json.dumps(data, indent=2), None
                    break
                else:
                    yield f"Processing... State: {state}", ui_log_str, json.dumps(data, indent=2), None
                    
        except Exception as e:
            yield "Polling Error", f"• Error fetching status: {str(e)}", "{}", None
            
        await asyncio.sleep(0.5)

CSS = """
/* 🌌 Background */
body {
    background: linear-gradient(135deg, #020617, #0f172a, #1e293b);
    color: white;
    font-family: 'Inter', sans-serif;
}

/* 🌊 HERO */
.hero {
    text-align: center;
    padding: 100px 20px 60px;
}

.title {
    font-size: clamp(60px, 10vw, 120px);  /* responsive */
    font-weight: 900;
    letter-spacing: -2px;

    background: linear-gradient(90deg, #38bdf8, #818cf8, #38bdf8);
    background-size: 200% auto;
    color: transparent;
    -webkit-background-clip: text;

    animation: shine 3s linear infinite;

    text-shadow: 
        0 0 20px rgba(56, 189, 248, 0.4),
        0 0 40px rgba(129, 140, 248, 0.3);
}

@keyframes shine {
    to {
        background-position: 200% center;
    }
}

.subtitle {
    font-size: 22px;
    color: #94a3b8;
    margin-top: 10px;
}

/* Sections */
.section {
    margin-top: 50px;
}

/* Card */
.input-card {
    background: rgba(15, 23, 42, 0.8);
    padding: 25px;
    border-radius: 14px;
    border: 1px solid rgba(148, 163, 184, 0.2);
}

/* Buttons */
.gr-button {
    border-radius: 10px;
    font-size: 16px;
}

/* Output */
.output textarea {
    background: #020617 !important;
    color: #22c55e !important;
    font-size: 15px;
}

/* Logs */
.logs textarea {
    height: 260px !important;
    overflow-y: scroll !important;
    background: #020617 !important;
    color: #38bdf8 !important;
    font-family: monospace;
}
"""

with gr.Blocks(title="TideLock") as demo:


    # 🌊 HERO
    gr.Markdown("""
    <div class="hero">
        <div class="title">TidalLock</div>
        <div class="subtitle">Multiagent Workflow</div>
    </div>
    """)
    gr.Markdown("Submit a regulatory query, or upload a radiology report for AI diagnostic context.")
    
    # 🧠 INPUT SECTION
    with gr.Column(elem_classes="section input-card"):
        gr.Markdown("## Submit Task")
        goal_input = gr.Textbox(label="Natural Language Query", lines=3, placeholder="e.g. give me a safety report on Philips patient monitors", show_label=False)
        file_upload = gr.File(label="Upload Radiology PDF (Mode B)", type="filepath")
        
        with gr.Row():
            btn_preset_1 = gr.Button("Analyse document")
            btn_preset_2 = gr.Button("Research topic")
            btn_preset_3 = gr.Button("Send report")
            
        submit_btn = gr.Button("Submit Task", variant="primary")
        
    # 🏥 INTELLIVUE CONTROL SECTION
    with gr.Column(elem_classes="section input-card"):
        gr.Markdown("## 🏥 IntelliVue Patient Monitor")
        gr.Markdown("Toggle the real-time polling pipeline. Leave disconnected to save DB space when not querying live data.")
        
        status_text = gr.Markdown("🔴 Disconnected - Polling paused")
        with gr.Row():
            btn_connect = gr.Button("🔗 Connect Monitor", variant="primary")
            btn_disconnect = gr.Button("🛑 Disconnect Monitor", variant="stop", interactive=False)
            
        gr.Markdown("### Live Telemetry Stream")
        intellivue_logs = gr.Textbox(lines=6, interactive=False, elem_classes="logs", show_label=False)


    # 📤 OUTPUT
    with gr.Column(elem_classes="section"):
        gr.Markdown("## Agent Output")
        agent_output = gr.Textbox(lines=15, interactive=False, elem_classes="output", show_label=False)
        pdf_download = gr.File(label="Download Generated Reports")

    # 📡 LOGS
    with gr.Column(elem_classes="section"):
        gr.Markdown("## Live Task Logs")
        task_log = gr.Textbox(lines=10, interactive=False, elem_classes="logs", show_label=False)

    # 🧩 GRAPH
    with gr.Column(elem_classes="section"):
        gr.Markdown("## Task Decomposition Graph")
        task_graph = gr.JSON(label="")
            
    btn_preset_1.click(
        lambda: "Summarise the attached document and extract all key points and action items", 
        outputs=goal_input
    )
    btn_preset_2.click(
        lambda: "Research the latest developments in AI agent frameworks and provide a comprehensive summary", 
        outputs=goal_input
    )
    btn_preset_3.click(
        lambda: "Analyse the attached data and send an email summary to the team", 
        outputs=goal_input
    )

    submit_btn.click(
        fn=run_agent,
        inputs=[goal_input, file_upload],
        outputs=[agent_output, task_log, task_graph, pdf_download]
    )
    
    btn_connect.click(
        fn=lambda: toggle_intellivue(True),
        inputs=[],
        outputs=[status_text, btn_connect, btn_disconnect]
    )
    btn_disconnect.click(
        fn=lambda: toggle_intellivue(False),
        inputs=[],
        outputs=[status_text, btn_connect, btn_disconnect]
    )

    t = gr.Timer(2)
    t.tick(fetch_intellivue_logs, inputs=None, outputs=intellivue_logs)


if __name__ == "__main__":
    import os
    port = int(os.getenv("UI_PORT", "7860"))
    demo.launch(server_name="0.0.0.0", server_port=port, theme=gr.themes.Soft(), css=CSS)