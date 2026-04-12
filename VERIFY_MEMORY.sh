#!/bin/bash

# Port for Memory Agent is 8006
# Task send endpoint is http://localhost:8006/tasks/send

echo "🧠 Testing Memory Storage..."
STORE_RESP=$(curl -s -X POST http://localhost:8006/tasks/send \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "role": "user",
      "parts": [{"type": "text", "text": "Store this unique fact: The ICU backup generator is located in Block-B, Room 404."}]
    }
  }')

TASK_ID=$(echo $STORE_RESP | grep -oP '"task_id":"\K[^"]+')
echo "Stored Task ID: $TASK_ID"

# Poll for completion
sleep 3

echo "🔍 Testing Memory Recall..."
RECALL_RESP=$(curl -s -X POST http://localhost:8006/tasks/send \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "role": "user",
      "parts": [{"type": "text", "text": "Where is the ICU backup generator located?"}]
    }
  }')

TASK_ID_RECALL=$(echo $RECALL_RESP | grep -oP '"task_id":"\K[^"]+')
echo "Recall Task ID: $TASK_ID_RECALL"

sleep 3

RESULT=$(curl -s http://localhost:8006/tasks/$TASK_ID_RECALL)
echo "-----------------------------------"
echo "Memory Agent Output:"
echo $RESULT | python3 -m json.tool
echo "-----------------------------------"
