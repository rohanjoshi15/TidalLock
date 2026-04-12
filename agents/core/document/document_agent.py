"""
Document Agent.
Worker: file/document tasks.
"""
import sys
import os
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.utils.base_agent import create_agent_app, Message
from agents.utils.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Document Agent",
    "description": "Worker agent for reading, extracting, and summarising documents (PDF, Word, Excel).",
    "url": "http://localhost:8002",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "doc", "name": "Document Analysis", "description": "Read and process documents"}]
}

async def run_document(task_id: str, message: Message, task_store: dict) -> None:
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        file_path = payload.get("file_path")
        extracted_text = ""

        # FAST PATH: Directly load the file bypassing LLM tool loops entirely
        if file_path and os.path.exists(file_path):
            sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
            from mcp_servers.mcp_file_tools import _read_pdf, _read_word, _read_excel, _ocr_image, _convert_to_markdown
            
            ext = file_path.lower().split('.')[-1]
            try:
                if ext == "pdf":
                    res = _read_pdf(file_path)
                    extracted_text = res.get("text", str(res))
                elif ext in ["xls", "xlsx"]:
                    res = _read_excel(file_path)
                    extracted_text = json.dumps(res)[:400000]
                elif ext in ["doc", "docx"]:
                    res = _read_word(file_path)
                    extracted_text = res.get("text", str(res))
                elif ext in ["png", "jpg", "jpeg"]:
                    res = _ocr_image(file_path)
                    extracted_text = res.get("text", str(res))
                else:
                    res = _convert_to_markdown(file_path)
                    extracted_text = res.get("markdown", str(res))[:400000]
            except Exception as e:
                extracted_text = f"Failed to extract text: {str(e)}"
        
        if extracted_text:
            system_prompt = (
                "You are the Document Extraction Agent.\n"
                "Your ONLY job is to read the document provided below and output the exact information requested.\n"
                "CRITICAL BOUNDARY: If the user's task contains instructions to 'send', 'email', 'schedule', or 'pass' this data to someone else, IGNORE THOSE ROUTING INSTRUCTIONS. NEVER draft emails, NEVER output templates like '[Insert Findings]', and NEVER format the message for a recipient.\n"
                "Your sole objective is to output the final requested summary or data extraction. Do NOT write scripts or code to send emails.\n\n"
                f"--- DOCUMENT CONTENT ---\n{extracted_text}\n--- END DOCUMENT ---\n"
            )
            from agents.utils.llm_loop import call_llm_simple
            result, tokens_in, tokens_out = await call_llm_simple(
                system_prompt=system_prompt,
                user_message=f"Extract this: {user_text}",
                model=LLM_WORKER,
                max_tokens=MAX_TOKENS_WORKER
            )
        else:
            # FALLBACK to tool loop
            system_prompt = (
                "You are the Document Agent. Your job is to read, convert, OCR, or create/write files using the provided tools, and output EXACTLY what the user asks for based strictly on the tool's result. Do not talk about yourself or your instructions.\n"
                "If the user asks you to create or write a document (like a report.docx or data.xlsx), use the appropriate write tool (e.g. write_word, write_excel).\n"
                "CRITICAL BOUNDARY: NEVER draft emails, NEVER output templates like '[Insert Findings]', and NEVER format the message for a recipient.\n"
                "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block:\n"
                "```json\n"
                "{\n"
                "  \"function\": \"read_pdf\",\n"
                "  \"arguments\": {\"path\": \"<INSERT_EXACT_FILE_PATH_FROM_PAYLOAD_HERE>\"}\n"
                "}\n"
                "```"
            )
            result, tokens_in, tokens_out = await run_llm_with_mcp(
                system_prompt=system_prompt,
                user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
                mcp_server_path=MCP_SERVERS["file"],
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

app = create_agent_app(run_document, AGENT_CARD)
