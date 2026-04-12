#!/bin/bash

# Check if Redis is running
if ! command -v redis-cli &> /dev/null || ! redis-cli ping | grep -q "PONG"; then
    echo "Warning: Redis does not appear to be running or installed. Agents may fail to dispatch tasks."
fi

# Activate virtual environment
source venv/bin/activate

# Function to handle exit and kill background processes
cleanup() {
    echo "Stopping all services..."
    kill $(jobs -p)
    exit
}
trap cleanup SIGINT SIGTERM

echo "Starting Planner Agent..."
uvicorn agents.core.planner.planner_agent:app --host 0.0.0.0 --port 8001 &

echo "Starting Document Agent..."
uvicorn agents.core.document.document_agent:app --host 0.0.0.0 --port 8002 &

echo "Starting Research Agent..."
uvicorn agents.core.research.research_agent:app --host 0.0.0.0 --port 8003 &

echo "Starting Comms Agent..."
uvicorn agents.core.comms.comms_agent:app --host 0.0.0.0 --port 8004 &

echo "Starting Data Agent..."
uvicorn agents.core.data.data_agent:app --host 0.0.0.0 --port 8005 &

echo "Starting Memory Agent..."
uvicorn agents.core.memory.memory_agent:app --host 0.0.0.0 --port 8006 &

echo "Starting Browser Agent..."
uvicorn agents.core.browser.browser_agent:app --host 0.0.0.0 --port 8007 &

echo "Starting Scheduler Agent..."
uvicorn agents.core.scheduler.scheduler_agent:app --host 0.0.0.0 --port 8008 &

echo "Starting Monitoring Agent..."
uvicorn agents.medical.monitoring_agent.monitoring_agent:app --host 0.0.0.0 --port 8010 &

echo "Starting IntelliVue Polling Pipeline..."
python -m agents.medical.intellivue_pipeline.poller &

echo "Waiting for agents to start..."
sleep 3

echo "Starting UI..."
python app.py &

echo "All services started! Open UI at http://localhost:7860"
echo "Press Ctrl+C to stop all services."

# Wait indefinitely to keep the script running
wait
