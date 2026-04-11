"""
Planner Agent.
Orchestrates multi-agent workflows. Decomposes goals, dispatches tasks, synthesises results.
"""

import json
import asyncio
import httpx
from datetime import datetime
from typing import Dict, Any, List
import sqlite3
import re
import os

from config import AGENTS, AGENT_API_KEY, LLM_PLANNER, MAX_TOKENS_PLANNER, AUDIT_DB_PATH, SIMPLE_QUERY_WORD_LIMIT
from agents.base_agent import create_agent_app, Message, TaskResponse, TaskStatus, Artifact
from agents.llm_loop import call_llm_simple

AGENT_CARD = {
  "name": "Planner Agent",
  "description": "Orchestrates multi-agent workflows. Decomposes goals, dispatches tasks, synthesises results.",
  "url": "http://localhost:8001",
  "version": "1.0.0",
  "capabilities": {"streaming": False, "pushNotifications": False},
  "skills": [{"id": "plan", "name": "Goal Planning", "description": "Decompose any goal into agent tasks", "tags": ["planning", "orchestration"]}]
}

def clean_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"^```\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Basic trailing comma fix before } or ]
    text = re.sub(r',\s*([}\]])', r'\1', text)
    return text

def log_audit(task_id: str, agent: str, goal: str, status: str, tokens_in: int, tokens_out: int, cost_rs: float, elapsed_s: float = 0.0):
    # Call run_sql directly via sqlite3 (avoids circular dependency)
    os.makedirs(os.path.dirname(AUDIT_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(AUDIT_DB_PATH)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        task_id TEXT, 
        agent TEXT, 
        goal TEXT, 
        status TEXT, 
        tokens_in INTEGER DEFAULT 0, 
        tokens_out INTEGER DEFAULT 0, 
        cost_rs REAL DEFAULT 0.0, 
        elapsed_s REAL DEFAULT 0.0, 
        created_at TEXT DEFAULT (datetime('now'))
    )''')
    cur.execute('''INSERT INTO audit_log 
        (task_id, agent, goal, status, tokens_in, tokens_out, cost_rs, elapsed_s) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', 
        (task_id, agent, goal, status, tokens_in, tokens_out, cost_rs, elapsed_s))
    conn.commit()
    conn.commit()
    conn.close()

def append_log(task_store: dict, task_id: str, msg: str):
    print(msg)
    if "log" not in task_store[task_id]:
        task_store[task_id]["log"] = []
    task_store[task_id]["log"].append(msg)

def is_simple_query(user_text: str, payload: dict, word_limit: int) -> bool:
    """Identify if a query is simple enough to bypass full task decomposition."""
    if payload:
        return False
        
    words = user_text.split()
    if len(words) > word_limit:
        return False
        
    complex_keywords = {
        "analyze", "scan", "compare", "generate", "report", 
        "summarize", "research", "query", "database", "write",
        "email", "send"
    }
    
    user_text_lower = user_text.lower()
    if any(kw in user_text_lower for kw in complex_keywords):
        return False
        
    return True

async def _delegate_task(agent_name: str, description: str, payload: dict) -> dict:
    """POST to worker agent via A2A. Poll until terminal state. Return artifact dict."""
    base_url = AGENTS.get(agent_name)
    if not base_url:
        return {"error": f"Unknown agent: {agent_name}"}
        
    task_request = {
        "message": {
            "role": "user",
            "parts": [
                {"type": "text", "text": description},
                {"type": "data", "data": payload}
            ]
        }
    }
    
    async with httpx.AsyncClient(timeout=120.0) as http:
        headers = {"X-Agent-Key": AGENT_API_KEY}
        resp = await http.post(f"{base_url}/tasks/send", json=task_request, headers=headers)
        resp.raise_for_status()
        task_id_worker = resp.json()["id"]
        
        while True:
            status_resp = await http.get(f"{base_url}/tasks/{task_id_worker}", headers=headers)
            data = status_resp.json()
            state = data["status"]["state"]
            if state == "completed":
                artifacts = data.get("artifacts", [])
                if artifacts:
                    return {
                        "name": artifacts[0]["name"],
                        "parts": artifacts[0]["parts"]
                    }
                return {"result": "No artifacts returned"}
            elif state == "failed":
                return {"error": data["status"].get("message", "worker failed")}
            await asyncio.sleep(0.5)

async def run_planner_agent(task_id: str, message: Message, task_store: dict) -> None:
    start_time = datetime.utcnow()
    task_store[task_id]["status"] = {"state": "working", "timestamp": start_time.isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        # --- Fast-Path Routing ---
        if is_simple_query(user_text, payload, SIMPLE_QUERY_WORD_LIMIT):
            append_log(task_store, task_id, f"[ROUTER] Fast-path triggered for simple query: '{user_text}'")
            append_log(task_store, task_id, f"[LLM] Calling {LLM_PLANNER} (Simple Request) - System Prompt Length: ~140")
            fast_start = datetime.utcnow()
            text_out, intok, outtok = await call_llm_simple(
                system_prompt="You are a helpful assistant. Answer the user's question directly and concisely. Do NOT use markdown codeblock unless specifically requested.",
                user_message=user_text,
                model=LLM_PLANNER,
                max_tokens=MAX_TOKENS_PLANNER,
                require_json=False
            )
            elapsed_fast = (datetime.utcnow() - fast_start).total_seconds()
            append_log(task_store, task_id, f"[LLM] {LLM_PLANNER} Response received ({outtok} tokens)")
            append_log(task_store, task_id, f"[ROUTER] Fast-path completed in {elapsed_fast:.2f}s")
            
            task_store[task_id].update({
                "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
                "artifacts": [{"name": "fast_path_answer", "parts": [{"type": "text", "text": text_out}], "index": 0}]
            })
            log_audit(task_id, "planner-fastpath", user_text, "completed", intok, outtok, 0.0, elapsed_fast)
            return

        append_log(task_store, task_id, f"[ROUTER] Full workflow triggered for query: '{user_text}'")
        # Log false positives (queries that might have been simple but were routed to full workflow)
        if not payload and len(user_text.split()) <= SIMPLE_QUERY_WORD_LIMIT * 2:
            append_log(task_store, task_id, f"[ROUTER LOG] Potential false positive (routed to full workflow): '{user_text}'")
        # -------------------------

        with open("prompts/task_decomposition.txt", "r") as f:
            decomp_prompt = f.read()

        append_log(task_store, task_id, f"[LLM] Context decomposition via {LLM_PLANNER}...")
        text_out, decomp_tokens_in, decomp_tokens_out = await call_llm_simple(
            system_prompt=decomp_prompt,
            user_message=f"Goal: {user_text}\nPayload: {json.dumps(payload)}",
            model=LLM_PLANNER,
            max_tokens=MAX_TOKENS_PLANNER,
            require_json=True
        )
        append_log(task_store, task_id, f"[LLM] Decomposition plan received ({decomp_tokens_out} tokens).")
        
        try:
            task_graph = json.loads(clean_json(text_out))
        except Exception:
            text_out2, intok, outtok = await call_llm_simple(
                system_prompt=decomp_prompt + "\n\nRETURN ONLY VALID JSON. The previous attempt failed.",
                user_message=f"Goal: {user_text}\nPayload: {json.dumps(payload)}",
                model=LLM_PLANNER,
                max_tokens=MAX_TOKENS_PLANNER,
                require_json=True
            )
            decomp_tokens_in += intok
            decomp_tokens_out += outtok
            task_graph = json.loads(clean_json(text_out2))

        subtasks = task_graph.get("subtasks", [])
        if subtasks:
            append_log(task_store, task_id, f"[PLANNER] Goal decomposed into {len(subtasks)} task(s). Starting execution.")
        
        results = {}
        completed_tasks = set()
        pending_tasks = set(t["id"] for t in subtasks)

        while pending_tasks:
            ready_tasks = [t for t in subtasks if t["id"] in pending_tasks and all(dep in completed_tasks for dep in t.get("depends_on", []))]
            
            if not ready_tasks:
                raise Exception("Deadlock detected in task dependencies or cyclic graph.")
                
            async def run_sub(t):
                # Merge global payload with subtask-specific payload
                t_payload = payload.copy()
                t_payload.update(t.get("payload", {}))
                
                t_description = t["description"]
                if t.get("depends_on"):
                    t_description += "\n\n--- REQUIRED CONTEXT FROM PREVIOUS TASKS ---\n"
                    for dep in t["depends_on"]:
                        dep_res = results.get(dep, {})
                        if isinstance(dep_res, dict):
                            parts = dep_res.get("parts", [])
                            if parts:
                                t_description += "\n".join(p.get("text", str(p)) for p in parts) + "\n"
                            else:
                                t_description += json.dumps(dep_res) + "\n"
                        else:
                            t_description += str(dep_res) + "\n"
                    t_description += "--- END CONTEXT ---\n"
                else:
                    if results:
                        t_description += "\n\n--- REQUIRED CONTEXT FROM PREVIOUS TASKS ---\n"
                        for dep_id, dep_res in results.items():
                            if isinstance(dep_res, dict):
                                parts = dep_res.get("parts", [])
                                if parts:
                                    t_description += "\n".join(p.get("text", str(p)) for p in parts) + "\n"
                                else:
                                    t_description += json.dumps(dep_res) + "\n"
                            else:
                                t_description += str(dep_res) + "\n"
                        t_description += "--- END CONTEXT ---\n"
                
                res = await _delegate_task(t["agent"], t_description, t_payload)
                if "error" in res:
                    # Retry once
                    t_payload["_retry_notice"] = f"Previous attempt failed with error: {res['error']}. Please fix it."
                    res = await _delegate_task(t["agent"], t["description"], t_payload)
                    if "error" in res:
                        raise Exception(f"Task {t['id']} failed twice. Last error: {res['error']}")
                return t["id"], res

            batch_results = await asyncio.gather(*(run_sub(t) for t in ready_tasks))
            
            for tid, res in batch_results:
                results[tid] = res
                completed_tasks.add(tid)
                pending_tasks.remove(tid)
                append_log(task_store, task_id, f"[PLANNER] Subtask '{tid}' finished.")

        with open("prompts/synthesis.txt", "r") as f:
            synth_prompt = f.read()
            
        context = f"Goal: {user_text}\n\nWorker Artifacts:\n"
        for t_id, t_res in results.items():
            context += f"--- Result from task {t_id} ---\n"
            if isinstance(t_res, dict):
                parts = t_res.get("parts", [])
                if parts:
                    context += "\n".join(p.get("text", str(p)) for p in parts) + "\n"
                else:
                    context += json.dumps(t_res) + "\n"
            else:
                context += str(t_res) + "\n"
            context += "\n"

        append_log(task_store, task_id, f"[LLM] Starting final synthesis via {LLM_PLANNER}...")
        final_text, synth_tokens_in, synth_tokens_out = await call_llm_simple(
            system_prompt=synth_prompt,
            user_message=context,
            model=LLM_PLANNER,
            max_tokens=MAX_TOKENS_PLANNER
        )
        append_log(task_store, task_id, f"[LLM] Synthesis complete ({synth_tokens_out} tokens).")

        tot_in = decomp_tokens_in + synth_tokens_in
        tot_out = decomp_tokens_out + synth_tokens_out
        
        task_store[task_id].update({
            "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
            "artifacts": [{"name": "final_synthesis", "parts": [{"type": "text", "text": final_text}], "index": 0}]
        })
        
        elapsed = (datetime.utcnow() - start_time).total_seconds()
        log_audit(task_id, "planner", user_text, "completed", tot_in, tot_out, 0.0, elapsed)

    except Exception as e:
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
        elapsed = (datetime.utcnow() - start_time).total_seconds()
        log_audit(task_id, "planner", str(e), "failed", 0, 0, 0.0, elapsed)

app = create_agent_app(run_planner_agent, AGENT_CARD)
