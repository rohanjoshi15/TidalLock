import re

with open("app.py", "r") as f:
    content = f.read()

# 1. Update yield signature in run_agent
# Currently: yield final_text, log_msg(...), json.dumps(data, indent=2)
# Change to yield 4 items
content = re.sub(
    r'yield "Final Output: Error", "Error: Goal cannot be empty.", "\{}"',
    r'yield "Final Output: Error", "Error: Goal cannot be empty.", "{}", None',
    content
)
content = re.sub(
    r'yield "Final Output: Error", log_msg\([^)]+\), "\{}"',
    r'\g<0>, None',
    content
)
content = re.sub(
    r'yield "Wait...", log_msg\(f"Task \{task_id\} submitted to Planner. Polling for updates..."\), "\{}"',
    r'yield "Wait...", log_msg(f"Task {task_id} submitted to Planner. Polling for updates..."), "{}", None',
    content
)
content = re.sub(
    r'yield f"Task Failed:\\nw{0,5}\{err\}", log_msg\(f"Task failed: \{err\}"\), json.dumps\(data, indent=2\)',
    r'yield f"Task Failed:\\n{err}", log_msg(f"Task failed: {err}"), json.dumps(data, indent=2), None',
    content
)
content = re.sub(
    r'yield f"Processing... State: \{state\}", log_msg\(f"State: \{state\} - \{msg\}"\), json.dumps\(data, indent=2\)',
    r'yield f"Processing... State: {state}", log_msg(f"State: {state} - {msg}"), json.dumps(data, indent=2), None',
    content
)
content = re.sub(
    r'yield "Polling Error", log_msg\(f"Error fetching status: \{str\(e\)\}"\), "\{}"',
    r'yield "Polling Error", log_msg(f"Error fetching status: {str(e)}"), "{}", None',
    content
)

# Update the completed yield with regex
find_block = """                if state == "completed":
                    final_text = artifacts[0]["parts"][0]["text"] if artifacts else "No text returned."
                    yield final_text, log_msg(f"Task completed successfully."), json.dumps(data, indent=2)
"""
replace_block = """                if state == "completed":
                    final_text = artifacts[0]["parts"][0]["text"] if artifacts else "No text returned."
                    import re
                    paths = re.findall(r'(?:/|\\\\)[a-zA-Z0-9_\-\./\\\\]+\.(?:pdf|docx)', final_text)
                    download_files = [p for p in set(paths) if __import__('os').path.exists(p)]
                    if not download_files: download_files = None
                    yield final_text, log_msg(f"Task completed successfully."), json.dumps(data, indent=2), download_files
"""
content = content.replace(find_block, replace_block)

# 2. Update UI Blocks
ui_find = """with gr.Blocks(theme=gr.themes.Soft(), title="UC3 — Universal Multi-Agent System") as demo:
    gr.Markdown("# UC3 — Universal Multi-Agent System")
    gr.Markdown("Submit a goal in plain English, and the Planner agent will decompose it and orchestrate the worker agents.")
    
    with gr.Row():
        with gr.Column(scale=2):
            goal_input = gr.Textbox(label="Enter your goal", lines=3)
            file_upload = gr.File(label="Attach a file (optional)", type="filepath")"""

ui_replace = """with gr.Blocks(theme=gr.themes.Soft(), title="PHAROS — Post-market Health And Regulatory Oversight System") as demo:
    gr.Markdown("# PHAROS — Post-market Health And Regulatory Oversight System")
    gr.Markdown("Submit a regulatory query, or upload a radiology report for AI diagnostic context.")
    
    with gr.Row():
        with gr.Column(scale=2):
            goal_input = gr.Textbox(label="Natural Language Query", lines=3, placeholder="e.g. give me a safety report on Philips patient monitors")
            file_upload = gr.File(label="Upload Radiology PDF (Mode B)", type="filepath")
            pdf_download = gr.File(label="Download Generated Reports")"""

content = content.replace(ui_find, ui_replace)

ui_outputs_find = """    submit_btn.click(
        fn=run_agent,
        inputs=[goal_input, file_upload],
        outputs=[agent_output, task_log, task_graph]
    )"""

ui_outputs_replace = """    submit_btn.click(
        fn=run_agent,
        inputs=[goal_input, file_upload],
        outputs=[agent_output, task_log, task_graph, pdf_download]
    )"""

content = content.replace(ui_outputs_find, ui_outputs_replace)

with open("app.py", "w") as f:
    f.write(content)

print("App updated!")
