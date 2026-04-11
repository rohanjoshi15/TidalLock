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
uvicorn agents.planner_agent:app --host 0.0.0.0 --port 8001 &

echo "Starting Document Agent..."
uvicorn agents.document_agent:app --host 0.0.0.0 --port 8002 &

echo "Starting Research Agent..."
uvicorn agents.research_agent:app --host 0.0.0.0 --port 8003 &

echo "Starting Comms Agent..."
uvicorn agents.comms_agent:app --host 0.0.0.0 --port 8004 &

echo "Starting Data Agent..."
uvicorn agents.data_agent:app --host 0.0.0.0 --port 8005 &

echo "Starting Memory Agent..."
uvicorn agents.memory_agent:app --host 0.0.0.0 --port 8006 &

echo "Starting Browser Agent..."
uvicorn agents.browser_agent:app --host 0.0.0.0 --port 8007 &

echo "Starting Scheduler Agent..."
uvicorn agents.scheduler_agent:app --host 0.0.0.0 --port 8008 &

echo "Starting IntelliVue Agent..."
uvicorn agents.intellivue_agent:app --host 0.0.0.0 --port 8009 &

echo "Waiting for agents to start..."
sleep 3

echo "Starting UI..."
python app.py &

echo "All services started! Open UI at http://localhost:7860"
echo "Press Ctrl+C to stop all services."

# Wait indefinitely to keep the script running
wait
