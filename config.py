import os
from dotenv import load_dotenv

load_dotenv()

LLM_PLANNER = os.getenv("LLM_PLANNER", "meta-llama/llama-3.3-70b-instruct")
LLM_WORKER  = os.getenv("LLM_WORKER",  "meta-llama/llama-3.3-70b-instruct")
USE_OPENROUTER = os.getenv("USE_OPENROUTER", "true").lower() == "true"
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
REDIS_URL   = os.getenv("REDIS_URL", "redis://localhost:6379/0")
AGENT_API_KEY = os.getenv("AGENT_API_KEY", "dev-secret-change-in-production")
AUDIT_DB_PATH = os.getenv("AUDIT_DB_PATH", "db/audit.db")
CHROMA_PATH   = os.getenv("CHROMA_PATH",   "db/memory")
UI_PORT = int(os.getenv("UI_PORT", "7860"))
MAX_TOKENS_PLANNER = 4096
MAX_TOKENS_WORKER  = 4096
SIMPLE_QUERY_WORD_LIMIT = int(os.getenv("SIMPLE_QUERY_WORD_LIMIT", "15"))

AGENTS = {
    "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
    "document": os.getenv("DOCUMENT_URL", "http://localhost:8002"),
    "research": os.getenv("RESEARCH_URL", "http://localhost:8003"),
    "comms": os.getenv("COMMS_URL", "http://localhost:8004"),
    "data": os.getenv("DATA_URL", "http://localhost:8005"),
    "memory": os.getenv("MEMORY_URL", "http://localhost:8006"),
    "browser": os.getenv("BROWSER_URL", "http://localhost:8007"),
    "scheduler": os.getenv("SCHEDULER_URL", "http://localhost:8008"),
    "intellivue": os.getenv("INTELLIVUE_URL", "http://localhost:8009")
}

MCP_SERVERS = {
    "file": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_file_tools.py"),
    "web": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_web_tools.py"),
    "data": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_data_tools.py"),
    "comms": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_comms_tools.py"),
    "browser": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_browser_tools.py"),
    "scheduler": os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_scheduler_tools.py")
}

COST_INPUT_RS = {
    "claude-sonnet-4-6": 250.0,
    "claude-haiku-4-5-20251001": 67.0
}

COST_OUTPUT_RS = {
    "claude-sonnet-4-6": 1250.0,
    "claude-haiku-4-5-20251001": 335.0
}

def cost_rs(model: str, tokens_in: int, tokens_out: int) -> float:
    in_cost = COST_INPUT_RS.get(model, 0.0) * (tokens_in / 1_000_000)
    out_cost = COST_OUTPUT_RS.get(model, 0.0) * (tokens_out / 1_000_000)
    return in_cost + out_cost
