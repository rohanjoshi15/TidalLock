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
    
    print(f"Result: {res}\nStatus: {'Success' if 'rows' in res else 'Failed'}")
    if 'warning' in res:
        print(f"Warning received: {res['warning']}")
    if 'sheet_name' in res:
        print(f"Actual sheet read: {res['sheet_name']}")
    if 'available_sheets' in res:
        print(f"Available sheets: {res['available_sheets']}")

if __name__ == "__main__":
    test()
