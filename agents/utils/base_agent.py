"""
Base A2A Agent Template for UC3.
Provides FastAPI app factory, auth middleware, and Shared Pydantic models.
"""

from typing import Literal, Optional, List, Dict, Any, Callable
from pydantic import BaseModel, Field
from datetime import datetime
import uuid
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, BackgroundTasks, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader

from config import AGENT_API_KEY

class Part(BaseModel):
    type: Literal["text", "file", "data"]
    text: Optional[str] = None
    data: Optional[Any] = None

class Message(BaseModel):
    role: Literal["user", "agent"]
    parts: List[Part]

class TaskStatus(BaseModel):
    state: Literal["submitted", "working", "input-required", "completed", "failed", "cancelled"]
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class Artifact(BaseModel):
    name: str
    parts: List[Part]
    index: int = 0

class TaskSendRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    message: Message
    metadata: Optional[Dict[str, Any]] = None

class TaskResponse(BaseModel):
    id: str
    status: TaskStatus
    artifacts: Optional[List[Artifact]] = None
    log: Optional[List[str]] = Field(default_factory=list)

def create_agent_app(agent_fn: Callable, agent_card: dict) -> FastAPI:
    """
    Factory function to create a FastAPI A2A app.
    agent_fn signature: async def f(task_id: str, message: Message, task_store: dict)
    """

    task_store: Dict[str, dict] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(title=agent_card.get("name", "UC3 Agent"), lifespan=lifespan)
    header_scheme = APIKeyHeader(name="X-Agent-Key")

    async def verify_api_key(api_key: str = Depends(header_scheme)):
        if api_key != AGENT_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid Agent API Key")
        return api_key

    @app.post("/tasks/send", status_code=202, response_model=TaskResponse)
    async def send_task(request: TaskSendRequest, bg_tasks: BackgroundTasks, api_key: str = Depends(verify_api_key)):
        task_id = request.id
        status = TaskStatus(state="submitted")
        task_store[task_id] = {
            "id": task_id,
            "status": status.model_dump(),
            "artifacts": [],
            "log": []
        }
        bg_tasks.add_task(agent_fn, task_id, request.message, task_store)
        return TaskResponse(id=task_id, status=status)

    @app.get("/tasks/{task_id}", response_model=TaskResponse)
    async def get_task(task_id: str, api_key: str = Depends(verify_api_key)):
        if task_id not in task_store:
            raise HTTPException(status_code=404, detail="Task not found")
        task_data = task_store[task_id]
        return TaskResponse(**task_data)

    @app.get("/.well-known/agent.json")
    async def get_agent_card():
        return JSONResponse(content=agent_card)

    return app
