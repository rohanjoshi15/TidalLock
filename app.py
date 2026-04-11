"""
Application UI for UC3 Multi-Agent framework.
"""
import asyncio
import json
import httpx
import gradio as gr
from config import AGENT_API_KEY, AGENTS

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
    
    log = []
    
    def log_msg(m: str):
        log.append(f"• {m}")
        return "\n".join(log)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{planner_url}/tasks/send", json=task_request, headers=headers)
            resp.raise_for_status()
            task_id = resp.json()["id"]
    except Exception as e:
        yield "Final Output: Error", log_msg(f"Failed to submit task to Planner: {str(e)}"), "{}", None
        return

    yield "Wait...", log_msg(f"Task {task_id} submitted to Planner. Polling for updates..."), "{}", None

    while True:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{planner_url}/tasks/{task_id}", headers=headers)
                resp.raise_for_status()
                data = resp.json()
                
                state = data["status"]["state"]
                artifacts = data.get("artifacts", [])
                
                if state == "completed":
                    final_text = artifacts[0]["parts"][0]["text"] if artifacts else "No text returned."
                    import re
                    paths = re.findall(r'[a-zA-Z0-9_\-\./\\]+\.(?:pdf|docx|xlsx|xls|csv)', final_text)
                    download_files = [p for p in set(paths) if __import__('os').path.exists(p)]
                    if not download_files: download_files = None
                    yield final_text, log_msg(f"Task completed successfully."), json.dumps(data, indent=2), download_files
                    break
                elif state == "failed":
                    err = data["status"].get("message", "Unknown error")
                    yield f"Task Failed:\n{err}", log_msg(f"Task failed: {err}"), json.dumps(data, indent=2), None
                    break
                else:
                    msg = data["status"].get("message", "Working...")
                    yield f"Processing... State: {state}", log_msg(f"State: {state} - {msg}"), json.dumps(data, indent=2), None
                    
        except Exception as e:
            yield "Polling Error", log_msg(f"Error fetching status: {str(e)}"), "{}", None
            
        await asyncio.sleep(0.5)

with gr.Blocks(theme=gr.themes.Soft(), title="PHAROS — Post-market Health And Regulatory Oversight System") as demo:
    gr.Markdown("# PHAROS — Post-market Health And Regulatory Oversight System")
    gr.Markdown("Submit a regulatory query, or upload a radiology report for AI diagnostic context.")
    
    with gr.Row():
        with gr.Column(scale=2):
            goal_input = gr.Textbox(label="Natural Language Query", lines=3, placeholder="e.g. give me a safety report on Philips patient monitors")
            file_upload = gr.File(label="Upload Radiology PDF (Mode B)", type="filepath")
            pdf_download = gr.File(label="Download Generated Reports")
            
            with gr.Row():
                btn_preset_1 = gr.Button("Analyse document")
                btn_preset_2 = gr.Button("Research topic")
                btn_preset_3 = gr.Button("Send report")
                
            submit_btn = gr.Button("Submit Task", variant="primary")
            
        with gr.Column(scale=3):
            agent_output = gr.Textbox(label="Agent Output", lines=20, interactive=False)
            task_log = gr.Textbox(label="Live Task Log", lines=10, interactive=False)
            task_graph = gr.JSON(label="Task Decomposition Graph")
            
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

if __name__ == "__main__":
    import os
    port = int(os.getenv("UI_PORT", "7860"))
    demo.launch(server_name="0.0.0.0", server_port=port)
