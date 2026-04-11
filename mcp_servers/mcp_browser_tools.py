
"""
MCP Server: Browser Tools (Playwright).
"""
import os
import json
import asyncio
import base64
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
from playwright.async_api import async_playwright, Page, BrowserContext
from dotenv import load_dotenv

load_dotenv()

app = Server("mcp-browser-tools")

# Global state for browser persistence within a session if needed
# For now, we launch/close per call or managed by the agent
_playwright = None
_browser = None
_context = None
_page = None

async def get_page():
    global _playwright, _browser, _context, _page
    if not _playwright:
        _playwright = await async_playwright().start()
        _browser = await _playwright.chromium.launch(headless=True)
        _context = await _browser.new_context()
        _page = await _context.new_page()
    return _page

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="goto",
            description="Navigate to a URL.",
            inputSchema={
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"]
            }
        ),
        types.Tool(
            name="click",
            description="Click an element.",
            inputSchema={
                "type": "object",
                "properties": {"selector": {"type": "string"}},
                "required": ["selector"]
            }
        ),
        types.Tool(
            name="fill",
            description="Type text into a field.",
            inputSchema={
                "type": "object",
                "properties": {"selector": {"type": "string"}, "text": {"type": "string"}},
                "required": ["selector", "text"]
            }
        ),
        types.Tool(
            name="screenshot",
            description="Take a screenshot.",
            inputSchema={
                "type": "object",
                "properties": {"filename": {"type": "string"}},
                "required": []
            }
        ),
        types.Tool(
            name="read_page",
            description="Extracts all visible text from the current page.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    page = await get_page()
    try:
        if name == "goto":
            url = arguments["url"]
            if not url.startswith("http://") and not url.startswith("https://"):
                url = "https://" + url
            await page.goto(url, wait_until="load")
            # Wait a tiny bit extra for JS frameworks
            await page.wait_for_timeout(2000)
            res = {"status": f"[[SUCCESS]]: Navigated to {url}"}
        elif name == "click":
            await page.click(arguments["selector"])
            res = {"status": f"[[SUCCESS]]: Clicked {arguments['selector']}"}
        elif name == "fill":
            await page.fill(arguments["selector"], arguments["text"])
            res = {"status": f"[[SUCCESS]]: Filled {arguments['selector']}"}
        elif name == "screenshot":
            filename = arguments.get("filename", f"screenshot_{int(asyncio.get_event_loop().time())}.png")
            os.makedirs("sample_files", exist_ok=True)
            path = f"sample_files/{filename}"
            await page.screenshot(path=path)
            res = {"status": f"[[SUCCESS]]: Screenshot saved to {path}"}
        elif name == "read_page":
            body_text = await page.evaluate("() => document.body.innerText")
            # Truncate to save token context
            res = {"status": f"[[SUCCESS]]: Read page", "content": body_text[:8000]}
        else:
            res = {"error": f"Unknown tool: {name}"}
    except Exception as e:
        res = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(res))]

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
