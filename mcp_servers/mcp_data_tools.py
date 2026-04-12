"""
MCP Server: Data Tools (SQL, Python, Chroma, Redis).
"""
import os
import json
import asyncio
import sqlite3
import subprocess
import tempfile
import datetime
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
from dotenv import load_dotenv

load_dotenv()

LOG_PATH = "logs/mcp_debug.log"
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

def _log_debug(msg: str):
    timestamp = datetime.datetime.now().isoformat()
    with open(LOG_PATH, "a") as f:
        f.write(f"[{timestamp}] [data_tools] {msg}\n")

app = Server("mcp-data-tools")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="run_sql",
            description="Run an SQLite query against the Audit DB",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "params": {"type": "array"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="run_python",
            description="Execute Python code in a temp file",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "timeout_seconds": {"type": "integer"}
                },
                "required": ["code"]
            }
        ),
        types.Tool(
            name="store_memory",
            description="Store content in ChromaDB semantic memory",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "metadata": {"type": "object"},
                    "memory_id": {"type": "string"}
                },
                "required": ["content"]
            }
        ),
        types.Tool(
            name="recall_memory",
            description="Query ChromaDB semantic memory",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "top_k": {"type": "integer"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="log_task",
            description="Log task execution into Audit DB",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "agent": {"type": "string"},
                    "goal": {"type": "string"},
                    "status": {"type": "string"},
                    "tokens_in": {"type": "integer"},
                    "tokens_out": {"type": "integer"},
                    "cost_rs": {"type": "number"},
                    "elapsed_s": {"type": "number"}
                },
                "required": ["task_id", "agent", "goal", "status"]
            }
        ),
        types.Tool(
            name="redis_set",
            description="Set a key in Redis",
            inputSchema={
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "value": {"type": "string"},
                    "ttl": {"type": "integer"}
                },
                "required": ["key", "value"]
            }
        ),
        types.Tool(
            name="redis_get",
            description="Get a key from Redis",
            inputSchema={
                "type": "object",
                "properties": {
                    "key": {"type": "string"}
                },
                "required": ["key"]
            }
        )
    ]

def _run_sql(query: str, params: list = None) -> dict:
    if params is None:
        params = []
    try:
        db_path = os.getenv("AUDIT_DB_PATH", "db/audit.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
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
        
        cur.execute(query, params)
        clean_q = query.strip().upper()
        if clean_q.startswith("SELECT") or clean_q.startswith("PRAGMA") or "RETURNING" in clean_q:
            rows = [dict(r) for r in cur.fetchall()]
            conn.close()
            return {"rows": rows, "count": len(rows)}
        else:
            affected = cur.rowcount
            conn.commit()
            conn.close()
            return {"affected": affected}
    except Exception as e:
        return {"error": str(e)}

def _run_python(code: str, timeout_seconds: int = 30) -> dict:
    import sys
    try:
        # Cast timeout to int in case it comes as a string
        timeout_seconds = int(timeout_seconds)
        tmp_path = Path(tempfile.gettempdir()) / "_uc3_exec.py"
        with open(tmp_path, "w") as f:
            f.write(code)
            
        res = subprocess.run(
            [sys.executable, str(tmp_path)], 
            capture_output=True, 
            text=True, 
            timeout=timeout_seconds,
            cwd=os.getcwd() # Force execution from project root
        )
        return {"stdout": res.stdout, "stderr": res.stderr, "returncode": res.returncode, "timed_out": False}
    except subprocess.TimeoutExpired:
        return {"error": "timed out", "timed_out": True}
    except Exception as e:
        return {"error": str(e)}

def _store_memory(content: str, metadata: dict = None, memory_id: str = None) -> dict:
    try:
        import chromadb
        from chromadb.utils import embedding_functions
        
        if metadata is None: metadata = {}
        if memory_id is None: memory_id = datetime.datetime.now().isoformat()
        
        path = os.getenv("CHROMA_PATH", "db/memory")
        client = chromadb.PersistentClient(path=path)
        emb_fn = embedding_functions.DefaultEmbeddingFunction()
        coll = client.get_or_create_collection("agent_memory", embedding_function=emb_fn)
        
        coll.add(documents=[content], metadatas=[metadata], ids=[memory_id])
        return {"stored": True, "id": memory_id, "chars": len(content)}
    except ImportError:
        return {"error": "chromadb package not installed"}
    except Exception as e:
        return {"error": str(e)}

def _recall_memory(query: str, top_k: int = 5) -> dict:
    try:
        import chromadb
        from chromadb.utils import embedding_functions
        
        # Defensive casting
        try:
            top_k = int(top_k)
        except:
            top_k = 5
            
        path = os.getenv("CHROMA_PATH", "db/memory")
        client = chromadb.PersistentClient(path=path)
        emb_fn = embedding_functions.DefaultEmbeddingFunction()
        coll = client.get_or_create_collection("agent_memory", embedding_function=emb_fn)
        
        count = coll.count()
        n_res = min(top_k, count if count > 0 else 1)
        if count == 0:
            return {"memories": [], "count": 0}
            
        res = coll.query(query_texts=[query], n_results=n_res)
        
        memories = []
        for i in range(len(res["documents"][0])):
            dist = res["distances"][0][i] if "distances" in res and res["distances"] else 0.5
            # ChromaDB default distance is L2, so similarity = 1 / (1 + distance)
            # Or if it's cosine similarity = 1 - distance
            # Let's assume cosine for now as it's more intuitive 0-1
            sim = max(0.0, min(1.0, 1.0 - dist))
            
            memories.append({
                "content": res["documents"][0][i],
                "metadata": res["metadatas"][0][i],
                "id": res["ids"][0][i],
                "similarity": round(sim, 4)
            })
            
        return {"memories": memories, "count": len(memories), "query": query}
    except ImportError:
        return {"error": "chromadb package not installed"}
    except Exception as e:
        return {"error": str(e)}

def _log_task(task_id: str, agent: str, goal: str, status: str, tokens_in: int = 0, tokens_out: int = 0, cost_rs: float = 0.0, elapsed_s: float = 0.0) -> dict:
    q = '''INSERT INTO audit_log (task_id, agent, goal, status, tokens_in, tokens_out, cost_rs, elapsed_s)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)'''
    res = _run_sql(q, [task_id, agent, goal, status, tokens_in, tokens_out, cost_rs, elapsed_s])
    if "error" in res:
        return res
    return {"logged": True, "task_id": task_id}

def _redis_set(key: str, value: str, ttl: int = None) -> dict:
    try:
        import redis
        url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        r = redis.from_url(url)
        if ttl:
            r.setex(key, ttl, value)
        else:
            r.set(key, value)
        return {"ok": True, "key": key}
    except ImportError:
        return {"error": "redis package not installed"}
    except Exception as e:
        return {"error": str(e)}

def _redis_get(key: str) -> dict:
    try:
        import redis
        url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        r = redis.from_url(url)
        val = r.get(key)
        if val is not None:
            val = val.decode("utf-8")
        return {"key": key, "value": val, "exists": val is not None}
    except ImportError:
        return {"error": "redis package not installed"}
    except Exception as e:
        return {"error": str(e)}

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    loop = asyncio.get_event_loop()
    args_json = json.dumps(arguments)
    _log_debug(f"Tool called: {name} with args: {args_json}")
    try:
        if name == "run_sql":
            res = await loop.run_in_executor(None, _run_sql, arguments["query"], arguments.get("params", []))
        elif name == "run_python":
            res = await loop.run_in_executor(None, _run_python, arguments["code"], arguments.get("timeout_seconds", 30))
        elif name == "store_memory":
            res = await loop.run_in_executor(None, _store_memory, arguments["content"], arguments.get("metadata", {}), arguments.get("memory_id"))
        elif name == "recall_memory":
            res = await loop.run_in_executor(None, _recall_memory, arguments["query"], arguments.get("top_k", 5))
        elif name == "log_task":
            res = await loop.run_in_executor(None, _log_task, arguments["task_id"], arguments["agent"], arguments["goal"], arguments["status"], arguments.get("tokens_in", 0), arguments.get("tokens_out", 0), arguments.get("cost_rs", 0.0), arguments.get("elapsed_s", 0.0))
        elif name == "redis_set":
            res = await loop.run_in_executor(None, _redis_set, arguments["key"], arguments["value"], arguments.get("ttl"))
        elif name == "redis_get":
            res = await loop.run_in_executor(None, _redis_get, arguments["key"])
        else:
            res = {"error": f"Unknown tool: {name}"}
            
        _log_debug(f"Tool {name} result: {json.dumps(res)[:200]}...")
    except Exception as e:
        _log_debug(f"Tool {name} CRITICAL ERROR: {str(e)}")
        res = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(res))]

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
