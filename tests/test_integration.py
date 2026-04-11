"""
End-to-End integration test for the UC3 pipeline.
"""
import pytest
import os
import httpx
import asyncio

PLANNER_URL = os.getenv("PLANNER_URL", "http://localhost:8001")
AGENT_API_KEY = os.getenv("AGENT_API_KEY", "dev-secret-change-in-production")

async def check_planner_alive():
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(f"{PLANNER_URL}/.well-known/agent.json")
            return res.status_code == 200
    except Exception:
        return False

@pytest.mark.asyncio
@pytest.mark.skipif(not asyncio.run(check_planner_alive()), reason="Planner agent not reachable")
async def test_full_pipeline_document_goal():
    goal_text = "Summarise the following text: The quick brown fox jumps over the lazy dog. This is a test document with multiple sentences."
    
    task_request = {
        "message": {
            "role": "user",
            "parts": [
                {"type": "text", "text": goal_text}
            ]
        }
    }
    
    headers = {"X-Agent-Key": AGENT_API_KEY}
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{PLANNER_URL}/tasks/send", json=task_request, headers=headers)
        assert resp.status_code == 202
        task_id = resp.json()["id"]
        
    completed = False
    final_artifacts = None
    
    for _ in range(120): # poll up to 60 seconds
        async with httpx.AsyncClient(timeout=10.0) as client:
            status_resp = await client.get(f"{PLANNER_URL}/tasks/{task_id}", headers=headers)
            assert status_resp.status_code == 200
            data = status_resp.json()
            
            if data["status"]["state"] == "completed":
                completed = True
                final_artifacts = data.get("artifacts")
                break
            elif data["status"]["state"] == "failed":
                pytest.fail(f"Task failed: {data['status'].get('message')}")
                
        await asyncio.sleep(0.5)
        
    assert completed is True
    assert final_artifacts is not None
    assert len(final_artifacts) > 0
    assert len(final_artifacts[0]["parts"][0]["text"]) > 0
