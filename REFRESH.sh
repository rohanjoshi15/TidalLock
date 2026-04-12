#!/bin/bash

echo "🔄 Starting TidalLock System REFRESH..."

# 1. Aggressively kill background processes
echo "🛑 Stopping existing agents, pollers, and simulators..."
pkill -f uvicorn
pkill -f "python -m agents.medical.intellivue_pipeline.poller"
pkill -f "python agents.medical.intellivue_pipeline.poller"

# Give it a second to release ports
sleep 2

# 2. Verify cleanup
STILL_RUNNING=$(pgrep -f "uvicorn")
if [ ! -z "$STILL_RUNNING" ]; then
    echo "⚠️ Warning: Some processes didn't stop. Forcing clear..."
    pkill -9 -f uvicorn
fi

# 3. Running the standard startup script
echo "🚀 Booting all services via run_all.sh..."
chmod +x run_all.sh
./run_all.sh
