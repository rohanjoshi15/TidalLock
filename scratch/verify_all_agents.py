import asyncio
import httpx
import json
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

AGENT_API_KEY = os.getenv("AGENT_API_KEY")
HEADERS = {"X-Agent-Key": AGENT_API_KEY}

AGENTS = {
    "planner": "http://localhost:8001",
    "document": "http://localhost:8002",
    "research": "http://localhost:8003",
    "comms": "http://localhost:8004",
    "data": "http://localhost:8005",
    "memory": "http://localhost:8006",
    "browser": "http://localhost:8007",
    "scheduler": "http://localhost:8008"
}

async def poll_task(agent_url, task_id):
    print(f"Polling task {task_id} on {agent_url}...")
    async with httpx.AsyncClient(timeout=120.0) as client:
        while True:
            resp = await client.get(f"{agent_url}/tasks/{task_id}", headers=HEADERS)
            data = resp.json()
            state = data["status"]["state"]
            if state == "completed":
                return data
            elif state == "failed":
                raise Exception(f"Task failed: {data['status'].get('message')}")
            await asyncio.sleep(1)

async def test_agent(agent_name, description, payload=None):
    print(f"\n--- Testing {agent_name.upper()} Agent ---")
    url = AGENTS[agent_name]
    task_request = {
        "message": {
            "role": "user",
            "parts": [
                {"type": "text", "text": description},
                {"type": "data", "data": payload or {}}
            ]
        }
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{url}/tasks/send", json=task_request, headers=HEADERS)
        if resp.status_code != 202:
            print(f"FAILED to submit: {resp.text}")
            return False
        task_id = resp.json()["id"]
    
    try:
        result = await poll_task(url, task_id)
        artifact = result.get("artifacts", [{}])[0]
        text = artifact.get("parts", [{}])[0].get("text", "No text")
        print(f"SUCCESS: {text[:200]}...")
        return True
    except Exception as e:
        print(f"FAILED: {e}")
        return False

async def main():
    results = {}
    
    # 1. Document
    results["document"] = await test_agent("document", "Summarise this PDF", {"file_path": "sample_files/test.pdf"})
    
    # 2. Research
    results["research"] = await test_agent("research", "Search for 'Philips AI healthcare innovations 2026'")
    
    # 3. Comms
    results["comms"] = await test_agent("comms", "Draft a professional summary email", {"template": "summary", "recipient_name": "Rohan", "key_content": "Verification success"})
    
    # 4. Data
    results["data"] = await test_agent("data", "Run a SQL query", {"query": "SELECT count(*) FROM audit_log"})
    
    # 5. Memory
    results["memory"] = await test_agent("memory", "Store verification_test_content into memory", {"content": "UC3 System verified on April 2026", "metadata": {"test": True}})
    
    # 6. Browser
    results["browser"] = await test_agent("browser", "Navigate to example.com and take a screenshot", {"url": "https://example.com", "filename": "verify_browser.png"})
    
    # 7. Scheduler
    results["scheduler"] = await test_agent("scheduler", "Schedule a test job", {"action": "add", "goal": "System heartbeat", "trigger": "interval", "seconds": 60, "job_id": "test_verification_job"})
    
    # 8. Planner (Integration)
    results["planner"] = await test_agent("planner", "Research the latest news about Philips and then summarize it into a short report.")

    print("\n" + "="*30)
    print("VERIFICATION SUMMARY")
    print("="*30)
    for agent, success in results.items():
        print(f"{agent.upper():<12}: {'PASS' if success else 'FAIL'}")
    print("="*30)

if __name__ == "__main__":
    asyncio.run(main())
