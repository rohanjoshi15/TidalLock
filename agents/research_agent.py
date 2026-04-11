"""
Research Agent.
Worker: web research tasks.
"""
from datetime import datetime
import json
from config import MCP_SERVERS, LLM_WORKER, MAX_TOKENS_WORKER
from agents.base_agent import create_agent_app, Message
from agents.llm_loop import run_llm_with_mcp

AGENT_CARD = {
    "name": "Research Agent",
    "description": "Worker agent for searching the web and pulling live information.",
    "url": "http://localhost:8003",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "web", "name": "Web Research", "description": "Search, scrape, and synthesise web info"}]
}

async def run_research_agent(task_id: str, message: Message, task_store: dict) -> None:
    print(f"[Research] Task {task_id} received: {message.parts[0].text if message.parts else 'No text'}")
    task_store[task_id]["status"] = {"state": "working", "timestamp": datetime.utcnow().isoformat()}
    try:
        user_text = next((p.text for p in message.parts if p.type == "text"), "")
        payload = next((p.data for p in message.parts if p.type == "data" and p.data), {})

        system_prompt = (
            "You are the Research Agent. Your job is to search the web, query databases, and compile intelligence reports.\n"
            "INSTRUCTIONS:\n"
            "1. Read the user's task carefully.\n"
            "2. If requested to run a PHAROS Mode A pipeline:\n"
            "   - DO NOT use analyse_radiology_report.\n"
            "   - Search MAUDE, PubMed, EUDAMED, MHRA, and Web.\n"
            "   - Build the complete report text containing exactly these sections: SECTION 1 - ADVERSE EVENT VOLUME, SECTION 2 - FAILURE MODE ANALYSIS, SECTION 3 - CLINICAL LITERATURE SIGNALS, SECTION 4 - REGULATORY CERTIFICATION STATUS, SECTION 5 - RECENT REGULATORY ACTIONS, SECTION 6 - COMPETITOR CONTEXT, SECTION 7 - OVERALL RISK ASSESSMENT (State CRITICAL, HIGH, MEDIUM, or LOW explicitly), SECTION 8 - RECOMMENDED ACTIONS, SECTION 9 - DATA CONFIDENCE.\n"
            "3. If requested to run a PHAROS Mode B pipeline:\n"
            "   - ONLY use analyse_radiology_report and search_pubmed/search_fda_maude.\n"
            "   - Build the complete report containing exactly: SECTION 1 - STRUCTURED FINDINGS SUMMARY, SECTION 2 - DIFFERENTIAL DIAGNOSIS CONTEXT, SECTION 3 - KNOWN DIAGNOSTIC PITFALLS, SECTION 4 - DEVICE/ARTIFACT CONSIDERATIONS, SECTION 5 - CLINICAL RECOMMENDATIONS, SECTION 6 - CONFIDENCE AND LIMITATIONS.\n"
            "4. If requested to do general web research (e.g. quantum computing, flights, news):\n"
            "   - Use `web_search` for news or information (e.g., quantum computing).\n"
            "   - For flights, YOU HAVE DIRECT ACCESS to a flight API. YOU MUST EXPLICITLY CALL `search_live_flights`. Do not use `web_search` for flights. Do not refuse. Do not simulate or use placeholders. Use the LLM's vast knowledge to automatically convert the user's requested city names into 3-letter IATA airport codes (e.g., 'Pune' becomes 'PNQ', 'Chennai' becomes 'MAA'). Provide the IATA codes to the tool directly.\n"
            "   - Simply output the exact findings answering the user's query. DO NOT mention or invent RISK LEVELS. DO NOT format as a medical report.\n"
            "5. NEVER use placeholders. You must write the ENTIRE text into your tool calls explicitly.\n"
            "6. YOU MUST EXPLICITLY CALL THE `generate_pdf_report` and `generate_docx_memo` TOOLS when requested! DO NOT fabricate fake URLs like 'https://example-download-link.com'. Wait for the tool to return the actual local file path and provide that path in your final textual answer.\n"
            "7. At the very end of your textual response to the Planner regarding Mode A tasks, you MUST explicitly output exactly: '\nRISK LEVEL: [YOUR DECISION]'.\n"
            "FORMATTING: If you cannot use native tool-calls, provide it in a JSON block. DO NOT write conversational text. DO NOT meta-explain your plan. ONLY output the JSON block:\n"
            "```json\n"
            "{\n"
            "  \"function\": \"web_search\",\n"
            "  \"arguments\": {\"query\": \"quantum computing latest papers\", \"max_results\": 3}\n"
            "}\n"
            "```"
        )

        print(f"[Research] Starting LLM loop with MCP...")
        result, tokens_in, tokens_out = await run_llm_with_mcp(
            system_prompt=system_prompt,
            user_message=f"Task: {user_text}\n\nPayload: {json.dumps(payload)}",
            mcp_server_path=MCP_SERVERS["web"],
            model=LLM_WORKER,
            max_tokens=MAX_TOKENS_WORKER,
        )
        print(f"[Research] LLM loop completed. Result length: {len(result)}")

        task_store[task_id].update({
            "status": {"state": "completed", "timestamp": datetime.utcnow().isoformat()},
            "artifacts": [{"name": "result", "parts": [{"type": "text", "text": result}], "index": 0}]
        })
    except Exception as e:
        print(f"[Research] Task failed: {e}")
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

app = create_agent_app(run_research_agent, AGENT_CARD)