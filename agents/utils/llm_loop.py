"""
Shared Claude agentic tool-use loop with MCP dynamically resolving tools.
"""

import json
import asyncio
import sys
from typing import List, Dict, Any, Tuple
import anthropic
from anthropic import AsyncAnthropic
import mcp
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters
import os
import re

from config import USE_OPENROUTER, OPENROUTER_BASE_URL, LLM_WORKER, LLM_PLANNER

def extract_tool_calls_from_text(text: str) -> List[Dict[str, Any]]:
    """ Fallback parser for LLMs that output JSON tool calls in text blocks. """
    results = []

    def clean_json(s: str) -> str:
        # Remove single-line comments starting with //
        s = re.sub(r'//.*$', '', s, flags=re.MULTILINE)
        # Remove trailing commas in objects/arrays (very basic fix)
        s = re.sub(r',\s*([\}\]])', r'\1', s)
        return s.strip()

    # Regex to find JSON blocks - more robustly captures nested structures
    # We look for anything that starts with { and has "function" or "name"
    # and ends with }. We'll try to find the largest matching block if multiple are nested.
    pattern = r'(\{.*?\})'
    # First, try to find blocks in code fences
    fence_blocks = re.findall(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
    
    # If no fences, try finding raw { } structures
    if not fence_blocks:
        # This is a bit risky but we'll try to find blocks that look like tool calls
        fence_blocks = re.findall(r'(\{.*?\})', text, re.DOTALL)

    for block in fence_blocks:
        cleaned = clean_json(block)
        try:
            # First try parsing the entire block as a list directly
            data_objs = []
            try:
                candidate = json.loads(cleaned)
                if isinstance(candidate, list):
                    data_objs = candidate
                elif isinstance(candidate, dict):
                    data_objs = [candidate]
            except json.JSONDecodeError:
                # If that fails, try to aggressively find a single dict
                start_idx = cleaned.find('{')
                end_idx = cleaned.rfind('}')
                if start_idx != -1 and end_idx != -1:
                    try:
                        data_objs = [json.loads(cleaned[start_idx:end_idx+1])]
                    except json.JSONDecodeError:
                        pass
                        
            for data in data_objs:
                if not isinstance(data, dict):
                    continue
                # Normalize to OpenAI-like tool call structure
                name = data.get("function") or data.get("name")
                args = data.get("arguments")
                
                if name and args is not None:
                    # If args is a string that looks like JSON, try to parse it
                    if isinstance(args, str) and args.strip().startswith('{'):
                        try:
                            args = json.loads(args)
                        except:
                            pass
                            
                    results.append({
                        "id": f"call_{os.urandom(4).hex()}",
                        "type": "function",
                        "function": {
                            "name": str(name).strip(),
                            "arguments": json.dumps(args) if isinstance(args, (dict, list)) else str(args)
                        }
                    })
        except Exception:
            continue
    return results

async def call_llm_simple(system_prompt: str, user_message: str, model: str, max_tokens: int, require_json: bool = False) -> Tuple[str, int, int]:
    """Simple Claude call with no tools. Used by Planner for decomposition and synthesis."""
    print(f"[LLM] Calling {model} (Simple) - System Prompt Length: {len(system_prompt)}")
    if USE_OPENROUTER:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(base_url=OPENROUTER_BASE_URL, api_key=os.getenv("OPENROUTER_API_KEY", "dummy"))
        kwargs = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "max_tokens": max_tokens
        }
        if require_json:
            kwargs["response_format"] = {"type": "json_object"}
            
        response = await client.chat.completions.create(**kwargs)
        final_text = response.choices[0].message.content or ""
        in_tokens = response.usage.prompt_tokens if response.usage else 0
        out_tokens = response.usage.completion_tokens if response.usage else 0
        print(f"[LLM] {model} Response received ({out_tokens} tokens)")
        return (final_text, in_tokens, out_tokens)

    client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = await client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}]
    )
    final_text = response.content[0].text if response.content else ""
    return (final_text, response.usage.input_tokens, response.usage.output_tokens)

async def run_llm_with_mcp_openai(
    system_prompt: str,
    user_message: str,
    mcp_server_path: str,
    model: str = None,
    max_tokens: int = 2048,
    max_iterations: int = 10,
) -> Tuple[str, int, int]:
    from openai import AsyncOpenAI
    if not model:
        model = LLM_WORKER
        
    print(f"[MCP-LLM] Starting Loop with {model} and server {mcp_server_path}")
    client = AsyncOpenAI(base_url=OPENROUTER_BASE_URL, api_key=os.getenv("OPENROUTER_API_KEY", "dummy"))
    
    # Use sys.executable to ensure we use the same virtual environment
    server_params = StdioServerParameters(command=sys.executable, args=[mcp_server_path])

    input_tokens = 0
    output_tokens = 0

    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                print(f"[MCP] Initializing session...")
                await session.initialize()
                print(f"[MCP] Session initialized. Listing tools...")
                mcp_tools_res = await session.list_tools()
                
                openai_tools = []
                if mcp_tools_res and hasattr(mcp_tools_res, 'tools'):
                    for t in mcp_tools_res.tools:
                        openai_tools.append({
                            "type": "function",
                            "function": {
                                "name": t.name,
                                "description": t.description,
                                "parameters": t.inputSchema
                            }
                        })
                print(f"[MCP] Found {len(openai_tools)} tools.")

                if openai_tools:
                    tool_names = ", ".join([t["function"]["name"] for t in openai_tools])
                    system_prompt += (
                        f"\n\nCRITICAL: You have access to the following tools: {tool_names}.\n"
                        "To gather necessary information, output a single JSON dictionary or use the native tool calling feature.\n"
                        "Once you obtain the required result from the tool, STOP calling tools and directly output your final plain-text response."
                    )

                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ]
                iterations = 0

                while iterations < max_iterations:
                    iterations += 1
                    print(f"[MCP-LLM] Iteration {iterations}...")
                    
                    # Dynamic reminder for the iteration, not appended permanently.
                    prompt_messages = list(messages)
                    if iterations > 1:
                        prompt_messages.append({
                            "role": "user",
                            "content": "Review the tool results above. If you have the data you need or if the tool was successful, do NOT call any more tools. Output your final text summary."
                        })

                    kwargs = {
                        "model": model,
                        "max_tokens": max_tokens,
                        "messages": prompt_messages
                    }
                    if openai_tools:
                        kwargs["tools"] = openai_tools
                        
                    response = await client.chat.completions.create(**kwargs)
                    if response.usage:
                        input_tokens += response.usage.prompt_tokens
                        output_tokens += response.usage.completion_tokens
                    
                    message = response.choices[0].message
                    print(f"[MCP-LLM] Received message. Tool calls: {bool(message.tool_calls)}")
                    
                    tool_calls = message.tool_calls
                    if not tool_calls and message.content:
                        # FALLBACK: Try to parse tool calls from text
                        extracted = extract_tool_calls_from_text(message.content)
                        if extracted:
                            print(f"[MCP-LLM] Fallback parser found {len(extracted)} tool calls in text.")
                            from types import SimpleNamespace
                            # Mock the tool_calls structure expected by the loop
                            tool_calls = [SimpleNamespace(**tc) for tc in extracted]
                            for tc in tool_calls:
                                tc.function = SimpleNamespace(**tc.function)
                            
                            # CRITICAL: Strip the extracted JSON from the content to prevent re-extraction
                            # This stops the 10-iteration infinite loop issue.
                            for block in re.findall(r'```(?:json)?\s*.*?\s*```', message.content, re.DOTALL):
                                message.content = message.content.replace(block, f"[Executed Tool Call: {len(extracted)} calls]")
                    
                    if not tool_calls:
                        final_text = message.content or ""
                        print(f"[MCP-LLM] Final answer received.")
                        return (final_text, input_tokens, output_tokens)
                    
                    messages.append(message)
                    
                    for tool_call in tool_calls:
                        print(f"[MCP-LLM] Calling tool: {tool_call.function.name}")
                        try:
                            args = json.loads(tool_call.function.arguments)
                            result = await session.call_tool(tool_call.function.name, args)
                            result_text = result.content[0].text if result.content else ""
                            print(f"[MCP-LLM] Tool {tool_call.function.name} returned {len(result_text)} chars.")
                        except Exception as e:
                            print(f"[MCP-LLM] Tool call error: {e}")
                            result_text = json.dumps({"error": str(e)})
                            
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "name": tool_call.function.name,
                            "content": result_text
                        })

                print(f"[MCP-LLM] Hit Max Iterations ({max_iterations})")
                return ("Error: Max iterations reached without final answer.", input_tokens, output_tokens)
    except Exception as e:
        print(f"[MCP-LLM] Critical Failure: {e}")
        raise

async def run_llm_with_mcp(
    system_prompt: str,
    user_message: str,
    mcp_server_path: str,
    model: str = None,
    max_tokens: int = 2048,
    max_iterations: int = 10,
) -> Tuple[str, int, int]:
    """
    Runs the full Claude agentic loop with MCP tool access.
    """
    if USE_OPENROUTER:
        return await run_llm_with_mcp_openai(system_prompt, user_message, mcp_server_path, model, max_tokens, max_iterations)

    if not model:
        model = LLM_WORKER
        
    client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    server_params = StdioServerParameters(command=sys.executable, args=[mcp_server_path])

    input_tokens = 0
    output_tokens = 0

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            mcp_tools_res = await session.list_tools()
            
            anthropic_tools = []
            if mcp_tools_res and hasattr(mcp_tools_res, 'tools'):
                for t in mcp_tools_res.tools:
                    anthropic_tools.append({
                        "name": t.name,
                        "description": t.description,
                        "input_schema": t.inputSchema
                    })

            messages = [{"role": "user", "content": user_message}]
            iterations = 0

            while iterations < max_iterations:
                iterations += 1
                kwargs = {
                    "model": model,
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": messages
                }
                if anthropic_tools:
                    kwargs["tools"] = anthropic_tools
                    
                response = await client.messages.create(**kwargs)
                input_tokens += response.usage.input_tokens
                output_tokens += response.usage.output_tokens
                
                if response.stop_reason == "end_turn" or not response.content:
                    final_text = " ".join(block.text for block in response.content if block.type == "text")
                    return (final_text, input_tokens, output_tokens)

                if response.stop_reason == "tool_use":
                    messages.append({"role": "assistant", "content": response.content})
                    tool_results = []
                    
                    for block in response.content:
                        if block.type == "tool_use":
                            try:
                                result = await session.call_tool(block.name, block.input)
                                result_text = result.content[0].text if result.content else ""
                            except Exception as e:
                                result_text = json.dumps({"error": str(e)})
                                
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result_text
                            })
                            
                    if tool_results:
                        messages.append({"role": "user", "content": tool_results})
                    else:
                        messages.append({"role": "user", "content": [{"type": "text", "text": "No tools successfully called."}]})
                else:
                    break

            final_text = " ".join(block.text for block in response.content if block.type == "text")
            return (final_text, input_tokens, output_tokens)
