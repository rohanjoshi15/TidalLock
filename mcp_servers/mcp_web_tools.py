"""
MCP Server: Web/Search Tools.
"""
import os
import json
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import httpx
from bs4 import BeautifulSoup
from tavily import TavilyClient
from newspaper import Article
from dotenv import load_dotenv

load_dotenv()

app = Server("mcp-web-tools")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="web_search",
            description="Search the web using Tavily",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "max_results": {"type": "integer"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="fetch_page",
            description="Fetch a web page and parse HTML",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {"type": "string"}
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="extract_article",
            description="Extract article metadata and content",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {"type": "string"}
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="search_and_summarise",
            description="Search the web and summarise top pages",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "num_sources": {"type": "integer"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="check_url",
            description="Check URL accessibility",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {"type": "string"}
                },
                "required": ["url"]
            }
        ),
        types.Tool(
            name="search_live_flights",
            description="Search for live flight options between two airports on a given date using Google Flights via RapidAPI. Returns both top flights and other available flights with prices, durations, airlines, and carbon emissions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "origin_code": {
                        "type": "string",
                        "description": "IATA airport code for the origin, e.g. JFK"
                    },
                    "destination_code": {
                        "type": "string",
                        "description": "IATA airport code for the destination, e.g. LHR"
                    },
                    "date": {
                        "type": "string",
                        "description": "Departure date in YYYY-MM-DD format, e.g. 2025-02-01"
                    }
                },
                "required": ["origin_code", "destination_code", "date"]
            }
        )
    ]

async def _web_search(query: str, max_results: int = 5) -> dict:
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return {"error": "TAVILY_API_KEY not set in .env"}
    try:
        client = TavilyClient(api_key=key)
        res = client.search(query, max_results=max_results)
        return {"results": res.get("results", []), "count": len(res.get("results", []))}
    except Exception as e:
        return {"error": str(e)}

async def _fetch_page(url: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.title.string if soup.title else ""
            paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]
            headings = [h.get_text(strip=True) for h in soup.find_all(["h1","h2","h3"])]
            text = "\n".join(paragraphs)
            return {"url": url, "title": title, "headings": headings, "paragraphs": paragraphs, "text": text}
    except Exception as e:
        return {"error": str(e)}

async def _extract_article(url: str) -> dict:
    try:
        def do_extract():
            article = Article(url)
            article.download()
            article.parse()
            return {
                "title": article.title,
                "text": article.text,
                "authors": article.authors,
                "publish_date": str(article.publish_date),
                "summary": article.summary
            }
        # Run blocking code in executor
        return await asyncio.get_event_loop().run_in_executor(None, do_extract)
    except Exception as e:
        return {"error": str(e)}

async def _search_and_summarise(query: str, num_sources: int = 3) -> dict:
    try:
        search_res = await _web_search(query, max_results=num_sources)
        if "error" in search_res:
            return search_res
        
        sources = []
        combined_text = ""
        for r in search_res.get("results", []):
            url = r.get("url")
            if url:
                sources.append(url)
                page_data = await _fetch_page(url)
                if "error" not in page_data:
                    combined_text += f"\n\nSource: {url}\n{page_data['text']}"
        return {"query": query, "sources": sources, "combined_text": combined_text.strip(), "total_chars": len(combined_text)}
    except Exception as e:
        return {"error": str(e)}

async def _check_url(url: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            res = await client.head(url)
            return {"url": url, "status_code": res.status_code, "accessible": res.status_code < 400, "content_type": res.headers.get("content-type", "")}
    except Exception as e:
        return {"error": str(e), "accessible": False}

def _format_flight_entry(flight: dict, label: str) -> str:
    lines = []
    flights = flight.get("flights", [])
    layovers = flight.get("layovers") or []

    airline_names = ", ".join(f.get("airline", "Unknown") for f in flights)
    flight_numbers = ", ".join(f.get("flight_number", "?") for f in flights)
    aircrafts = ", ".join(f.get("aircraft", "?") for f in flights)
    seats = ", ".join(f.get("seat", "?") for f in flights)

    dep = flight.get("departure_time", "?")
    arr = flight.get("arrival_time", "?")
    duration = flight.get("duration", {}).get("text", "?")
    price = flight.get("price", "?")
    stops = len(layovers)

    co2 = flight.get("carbon_emissions", {})
    co2e_kg = co2.get("CO2e", 0) // 1000
    co2_diff = co2.get("difference_percent", 0)
    co2_label = f"{co2_diff:+d}% vs typical" if co2_diff else "typical"

    lines.append(f"[{label}]")
    lines.append(f"  Airline(s)     : {airline_names}")
    lines.append(f"  Flight No(s)   : {flight_numbers}")
    lines.append(f"  Aircraft       : {aircrafts}")
    lines.append(f"  Departure      : {dep}")
    lines.append(f"  Arrival        : {arr}")
    lines.append(f"  Duration       : {duration}")
    lines.append(f"  Stops          : {stops} stop(s)")
    lines.append(f"  Seat           : {seats}")
    lines.append(f"  Price          : ${price}")
    lines.append(f"  CO2 Emissions  : {co2e_kg} kg ({co2_label})")

    if layovers:
        for lv in layovers:
            lines.append(f"  Layover        : {lv.get('airport_name', '?')} ({lv.get('airport_code', '?')}) — {lv.get('duration_label', '?')}")

    return "\n".join(lines)

async def _search_live_flights(origin_code: str, destination_code: str, date: str) -> dict:
    api_key = os.getenv("RAPIDAPI_KEY")
    api_host = os.getenv("RAPIDAPI_HOST", "google-flights2.p.rapidapi.com")

    if not api_key:
        return {"error": "RAPIDAPI_KEY not set in .env"}

    url = f"https://{api_host}/api/v1/searchFlights"
    headers = {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": api_host
    }
    params = {
        "origin": origin_code.upper(),
        "destination": destination_code.upper(),
        "date": date
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers=headers, params=params)
            resp.raise_for_status()
            raw = resp.json()
    except Exception as e:
        return {"error": str(e)}

    if not raw.get("status"):
        return {"error": raw.get("message", "API returned failure status")}

    data = raw.get("data", {})
    top_flights = data.get("topFlights", [])
    other_flights = data.get("otherFlights", [])

    formatted_lines = []
    formatted_lines.append(f"LIVE FLIGHTS: {origin_code.upper()} → {destination_code.upper()} on {date}")
    formatted_lines.append("=" * 60)

    if top_flights:
        formatted_lines.append("\n--- TOP FLIGHTS ---")
        for i, f in enumerate(top_flights, 1):
            formatted_lines.append(_format_flight_entry(f, f"Top Flight {i}"))

    if other_flights:
        formatted_lines.append("\n--- OTHER FLIGHTS ---")
        for i, f in enumerate(other_flights, 1):
            formatted_lines.append(_format_flight_entry(f, f"Other Flight {i}"))

    if not top_flights and not other_flights:
        return {"error": "No flights found for this route and date."}

    return {
        "summary": "\n".join(formatted_lines),
        "top_flights_count": len(top_flights),
        "other_flights_count": len(other_flights)
    }


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "web_search":
            result = await _web_search(**arguments)
        elif name == "fetch_page":
            result = await _fetch_page(**arguments)
        elif name == "extract_article":
            result = await _extract_article(**arguments)
        elif name == "search_and_summarise":
            result = await _search_and_summarise(**arguments)
        elif name == "check_url":
            result = await _check_url(**arguments)
        elif name == "search_live_flights":
            result = await _search_live_flights(**arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}
    except Exception as e:
        result = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(result))]

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())