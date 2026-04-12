#!/bin/bash

# Test the File Tools MCP server locally if possible, or via a task
# Since File Tools doesn't have an HTTP API (it's MCP), we'll use a python scratch script

echo "🧪 Verifying Excel Sheet Fallback..."
cat << 'EOF' > scratch/test_excel_fallback.py
import asyncio
import json
import sys
import os

# Append the project root to sys.path
sys.path.append(os.getcwd())

from mcp_servers.mcp_file_tools import _read_excel

def test():
    # Attempt to read 'inventory_master.xlsx' with a FAKE sheet name
    res = _read_excel("test_docs/inventory_master.xlsx", sheet="InvalidSheet")
    
    print(f"Status: {'Success' if 'rows' in res else 'Failed'}")
    if 'warning' in res:
        print(f"Warning received: {res['warning']}")
    if 'sheet_name' in res:
        print(f"Actual sheet read: {res['sheet_name']}")
    if 'available_sheets' in res:
        print(f"Available sheets: {res['available_sheets']}")

if __name__ == "__main__":
    test()
EOF

./venv/bin/python3 scratch/test_excel_fallback.py
