import asyncio
import sys
import os
from mcp import ClientSession, stdio_client
from mcp.client.stdio import StdioServerParameters

async def verify_mcp_env():
    # Path to the mcp server
    mcp_path = "/home/rajoshi/UseCase3/mcp_servers/mcp_web_tools.py"
    
    # Parameters for starting the server
    server_params = StdioServerParameters(
        command="venv/bin/python",
        args=[mcp_path]
    )
    
    print(f"Starting MCP server: {mcp_path}")
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("Session initialized.")
                
                # Call the web_search tool with a simple query
                # This will trigger the os.getenv("TAVILY_API_KEY") check
                print("Calling web_search tool...")
                result = await session.call_tool("web_search", {"query": "test", "max_results": 1})
                
                # Parse result
                import json
                res_data = json.loads(result.content[0].text)
                
                if "error" in res_data:
                    print(f"Verification FAILED: {res_data['error']}")
                else:
                    print("Verification SUCCESSAL! Web search returned results.")
                    print(f"Result count: {res_data.get('count')}")
                    
    except Exception as e:
        print(f"Error during verification: {e}")

if __name__ == "__main__":
    asyncio.run(verify_mcp_env())
