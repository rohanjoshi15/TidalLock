
"""
MCP Server: Scheduler Tools (APScheduler).
"""
import os
import json
import asyncio
import httpx
from datetime import datetime
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
from dotenv import load_dotenv

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.redis import RedisJobStore
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import redis

load_dotenv()

app = Server("mcp-scheduler-tools")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
AGENT_API_KEY = os.getenv("AGENT_API_KEY", "dev-secret")
PLANNER_URL = os.getenv("PLANNER_URL", "http://localhost:8001")

# Initialize Scheduler
redis_conn = redis.from_url(REDIS_URL)
jobstores = {
    'default': RedisJobStore(
        host=redis_conn.connection_pool.connection_kwargs.get('host', 'localhost'),
        port=redis_conn.connection_pool.connection_kwargs.get('port', 6379),
        db=redis_conn.connection_pool.connection_kwargs.get('db', 0),
        password=redis_conn.connection_pool.connection_kwargs.get('password')
    )
}
scheduler = AsyncIOScheduler(jobstores=jobstores)

async def execute_scheduled_job(goal: str):
    """Hits the planner agent implicitly with the goal."""
    task_request = {
        "message": {
            "role": "user",
            "parts": [{"type": "text", "text": goal}]
        }
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            headers = {"X-Agent-Key": AGENT_API_KEY}
            await client.post(f"{PLANNER_URL}/tasks/send", json=task_request, headers=headers)
    except Exception as e:
        print(f"Failed to trigger planner from scheduler: {e}")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="schedule_job",
            description="Schedule a recurring task to be executed by the Planner.",
            inputSchema={
                "type": "object",
                "properties": {
                    "goal": {"type": "string", "description": "The goal/task for the planner to execute."},
                    "trigger_type": {"type": "string", "enum": ["cron", "interval"]},
                    "cron_expr": {"type": "string", "description": "Standard crontab expression (e.g. '0 0 * * *' for daily midnight)."},
                    "interval_seconds": {"type": "integer", "description": "Seconds between executions if trigger_type is interval."},
                    "job_id": {"type": "string"}
                },
                "required": ["goal", "trigger_type"]
            }
        ),
        types.Tool(
            name="remove_job",
            description="Remove a previously scheduled job.",
            inputSchema={
                "type": "object",
                "properties": {
                    "job_id": {"type": "string"}
                },
                "required": ["job_id"]
            }
        ),
        types.Tool(
            name="list_jobs",
            description="List all currently scheduled jobs.",
            inputSchema={"type": "object", "properties": {}}
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "schedule_job":
            goal = arguments["goal"]
            ttype = arguments["trigger_type"]
            job_id = arguments.get("job_id", f"job_{datetime.utcnow().timestamp()}")
            
            if ttype == "cron":
                trigger = CronTrigger.from_crontab(arguments.get("cron_expr", "0 0 * * *"))
            else:
                trigger = IntervalTrigger(seconds=arguments.get("interval_seconds", 300))
                
            scheduler.add_job(execute_scheduled_job, trigger, args=[goal], id=job_id, replace_existing=True)
            res = {"status": f"[[SUCCESS]]: Scheduled job '{job_id}' successfully.", "job_id": job_id}
            
        elif name == "remove_job":
            job_id = arguments["job_id"]
            scheduler.remove_job(job_id)
            res = {"status": f"[[SUCCESS]]: Removed job '{job_id}'."}
            
        elif name == "list_jobs":
            jobs = scheduler.get_jobs()
            job_list = [{"id": j.id, "next_run": str(j.next_run_time)} for j in jobs]
            res = {"jobs": job_list, "count": len(job_list)}
            
        else:
            res = {"error": f"Unknown tool: {name}"}
    except Exception as e:
        res = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(res))]

async def main():
    scheduler.start()
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
