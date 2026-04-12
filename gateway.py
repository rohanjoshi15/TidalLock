import asyncio
import os
import redis
import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="TidalLock API Gateway")

# Allow Vite React Frontend strictly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For dev, allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PLANNER_URL = os.getenv("PLANNER_URL", "http://localhost:8001")
AGENT_API_KEY = os.getenv("AGENT_API_KEY", "56198d538eed1c5b12342a98f419a49d6128d23506284a23781d644f037f3bf5")

@app.get("/")
async def root():
    return {"status": "online", "message": "TidalLock API Gateway is operational"}

try:
    redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    # Ensure default is disconnected on boot
    redis_client.set("INTELLIVUE_CONNECTED", "False")
except Exception as e:
    redis_client = None
    print(f"Gateway Redis Connection Error: {e}")

class ToggleRequest(BaseModel):
    connect: bool

@app.post("/api/monitor/toggle")
async def toggle_monitor(req: ToggleRequest):
    if not redis_client:
        raise HTTPException(status_code=500, detail="Redis unavailable")
    
    if req.connect:
        redis_client.delete("INTELLIVUE_LOGS")
        redis_client.lpush("INTELLIVUE_LOGS", "🔗 Live connection established. Awaiting next 30s telemetry batch...")
    
    redis_client.set("INTELLIVUE_CONNECTED", "True" if req.connect else "False")
    status = "🟢 Connected - Polling active" if req.connect else "🔴 Disconnected - Polling paused"
    return {"status": status, "connected": req.connect}

@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    last_log_state = ""
    try:
        while True:
            if not redis_client:
                await websocket.send_json({"connected": False, "logs": ["Redis unreachable"]})
                await asyncio.sleep(2)
                continue
            
            connected = redis_client.get("INTELLIVUE_CONNECTED") == "True"
            if not connected:
                await websocket.send_json({"connected": False, "logs": ["[Monitoring Paused]"]})
            else:
                logs = redis_client.lrange("INTELLIVUE_LOGS", 0, 19)
                current_state = "".join(logs)
                if current_state != last_log_state:
                    await websocket.send_json({"connected": True, "logs": logs})
                    last_log_state = current_state
            
            await asyncio.sleep(1) # poll redis at 1Hz
    except WebSocketDisconnect:
        pass

# Proxies to Planner
@app.post("/api/tasks/send")
async def proxy_send_task(request_body: dict):
    # The React app sends { message: { role: "user", parts: [{type:"text", text:"..."}] } }
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.post(
                f"{PLANNER_URL}/tasks/send",
                json=request_body,
                headers={"X-Agent-Key": AGENT_API_KEY}
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tasks/{task_id}")
async def proxy_get_task(task_id: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(
                f"{PLANNER_URL}/tasks/{task_id}",
                headers={"X-Agent-Key": AGENT_API_KEY}
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=500, detail=str(e))

from fastapi.responses import FileResponse
import os.path

@app.get("/api/download/{filename}")
async def download_file(filename: str):
    # Security: Ensure filename has no directory traversal characters
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    file_path = os.path.join(os.getcwd(), filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
        
    return FileResponse(path=file_path, filename=filename, media_type="application/octet-stream")

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Save safely to uploads directory
    target_path = os.path.join(UPLOAD_DIR, file.filename)
    
    with open(target_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            buffer.write(chunk)
            
    return {"filename": file.filename, "path": target_path}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("gateway:app", host="0.0.0.0", port=7860, reload=True)
