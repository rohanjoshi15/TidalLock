import asyncio
from agents.utils.llm_loop import run_llm_with_mcp_openai
import os

async def main():
    print("Testing Mistral Tool Use:")
    text, it, ot = await run_llm_with_mcp_openai(
        system_prompt="You have a web search tool. Search for the current war situations and return a summary.",
        user_message="Search for current war situations",
        mcp_server_path=os.path.join(os.path.dirname(__file__), "mcp_servers", "mcp_web_tools.py"),
        model="mistral",
        max_iterations=3
    )
    print("Result:")
    print(text)

if __name__ == "__main__":
    asyncio.run(main())
