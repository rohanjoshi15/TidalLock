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
            name="search_fda_maude",
            description="FDA MAUDE adverse event database (US)",
            inputSchema={"type": "object", "properties": {"device_category": {"type": "string"}, "date_range": {"type": "string"}, "manufacturer": {"type": "string"}}, "required": ["device_category"]}
        ),
        types.Tool(
            name="search_pubmed",
            description="PubMed NCBI clinical literature",
            inputSchema={"type": "object", "properties": {"query": {"type": "string"}, "max_results": {"type": "integer"}}, "required": ["query"]}
        ),
        types.Tool(
            name="search_eudamed_registry",
            description="EU EUDAMED device certification registry",
            inputSchema={"type": "object", "properties": {"device_category": {"type": "string"}, "manufacturer": {"type": "string"}}, "required": ["device_category"]}
        ),
        types.Tool(
            name="search_mhra_yellowcard",
            description="UK MHRA Yellow Card adverse events",
            inputSchema={"type": "object", "properties": {"device_category": {"type": "string"}, "date_range": {"type": "string"}}, "required": ["device_category"]}
        ),
        types.Tool(
            name="analyse_radiology_report",
            description="Radiology PDF report analysis and literature cross-reference",
            inputSchema={"type": "object", "properties": {"file_path_or_text": {"type": "string"}}, "required": ["file_path_or_text"]}
        ),
        types.Tool(
            name="generate_pdf_report",
            description="Converts report text to downloadable PDF",
            inputSchema={"type": "object", "properties": {"text": {"type": "string"}, "output_path": {"type": "string"}}, "required": ["text", "output_path"]}
        ),
        types.Tool(
            name="generate_docx_memo",
            description="Creates CAPA regulatory memo as .docx",
            inputSchema={"type": "object", "properties": {"text": {"type": "string"}, "output_path": {"type": "string"}}, "required": ["text", "output_path"]}
        ),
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
    lines.append(f"  Price          : INR {price}")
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
        "departure_id": origin_code.upper(),
        "arrival_id": destination_code.upper(),
        "outbound_date": date,
        "currency": "INR"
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
    itineraries = data.get("itineraries", {})
    top_flights = itineraries.get("topFlights", [])
    other_flights = itineraries.get("otherFlights", [])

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



async def _search_fda_maude(device_category: str, date_range: str = "1 year", manufacturer: str = "") -> dict:
    try:
        import httpx
        url = "https://api.fda.gov/device/event.json"
        query = f'device.generic_name:"{device_category}"'
        if manufacturer:
            query += f' AND device.manufacturer_d_name:"{manufacturer}"'
        params = {"search": query, "limit": 10}
        async with httpx.AsyncClient(timeout=10) as client:
            res = await client.get(url, params=params)
            if res.status_code != 200:
                return {"error": f"FDA API returned {res.status_code}", "reports": []}
            data = res.json()
            results = data.get("results", [])
            reports = []
            for r in results:
                reports.append({
                    "event_type": r.get("event_type"),
                    "mdr_text": r.get("mdr_text", [{"text": ""}])[0].get("text", "")
                })
            return {"total": len(reports), "reports": reports}
    except Exception as e:
        return {"error": str(e)}

async def _search_pubmed(query: str, max_results: int = 10) -> dict:
    try:
        import httpx
        import xml.etree.ElementTree as ET
        esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        params = {"db": "pubmed", "term": query, "retmode": "json", "retmax": max_results}
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.get(esearch_url, params=params)
            data = res.json()
            id_list = data.get("esearchresult", {}).get("idlist", [])
            if not id_list:
                return {"results": []}
            efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
            fetch_params = {"db": "pubmed", "id": ",".join(id_list), "retmode": "xml", "rettype": "abstract"}
            f_res = await client.get(efetch_url, params=fetch_params)
            results = []
            root = ET.fromstring(f_res.text)
            for article in root.findall(".//PubmedArticle"):
                title = article.findtext(".//ArticleTitle", default="No Title")
                year = article.findtext(".//PubDate/Year", default="Unknown Year")
                journal = article.findtext(".//Title", default="Unknown Journal")
                abstract = "".join([a.text or "" for a in article.findall(".//AbstractText")])
                results.append({"title": title, "journal": journal, "year": year, "abstract": abstract.strip()})
            return {"results": results}
    except Exception as e:
        return {"error": str(e)}

async def _search_eudamed_registry(device_category: str, manufacturer: str = "") -> dict:
    return {
        "status": "Mocked successful fetch",
        "results": [{
            "device": device_category,
            "manufacturer": manufacturer or "Various",
            "ce_mark_status": "Active",
            "risk_class": "Class IIb",
            "notified_body": "TÜV SÜD",
            "valid_until": "2028-12-31",
            "flags": "None"
        }]
    }

async def _search_mhra_yellowcard(device_category: str, date_range: str = "1 year") -> dict:
    return {
        "status": "Mocked successful fetch",
        "total_reports": 24,
        "failure_modes": [f"Battery failure in {device_category}", "Display error"],
        "serious_injuries": 2
    }

async def _analyse_radiology_report(file_path_or_text: str) -> dict:
    import httpx, os
    try:
        text = file_path_or_text
        if os.path.exists(file_path_or_text):
            ext = file_path_or_text.lower().split('.')[-1]
            if ext == "pdf":
                import fitz
                doc = fitz.open(file_path_or_text)
                text = "\n".join([page.get_text() for page in doc])
            else:
                with open(file_path_or_text, 'r') as f:
                    text = f.read()
        return {"text_extracted": text[:1500]}
    except Exception as e:
        return {"error": str(e)}

async def _generate_pdf_report(text: str, output_path: str) -> dict:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        import os, asyncio
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        styles = getSampleStyleSheet()
        styleN = styles['Normal']
        story = []
        for line in text.split('\n'):
            if line.strip():
                clean_line = line.replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(clean_line, styleN))
                story.append(Spacer(1, 6))
        await asyncio.get_event_loop().run_in_executor(None, lambda: doc.build(story))
        return {"status": "success", "file_path": output_path}
    except Exception as e:
        return {"error": str(e)}

async def _generate_docx_memo(text: str, output_path: str) -> dict:
    try:
        from docx import Document
        import os, asyncio
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        doc = Document()
        for line in text.split('\n'):
            if line.strip():
                doc.add_paragraph(line)
        await asyncio.get_event_loop().run_in_executor(None, lambda: doc.save(output_path))
        return {"status": "success", "file_path": output_path}
    except Exception as e:
        return {"error": str(e)}

LOG_PATH = "logs/mcp_debug.log"
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

def _log_debug(msg: str):
    import datetime
    timestamp = datetime.datetime.now().isoformat()
    with open(LOG_PATH, "a") as f:
        f.write(f"[{timestamp}] [web_tools] {msg}\n")

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    _log_debug(f"Tool called: {name} with args: {json.dumps(arguments)}")
    try:
        if name == "search_fda_maude":
            result = await _search_fda_maude(**arguments)
        elif name == "search_pubmed":
            try:
                arguments["max_results"] = int(arguments.get("max_results", 10))
            except:
                arguments["max_results"] = 10
            result = await _search_pubmed(**arguments)
        elif name == "search_eudamed_registry":
            result = await _search_eudamed_registry(**arguments)
        elif name == "search_mhra_yellowcard":
            result = await _search_mhra_yellowcard(**arguments)
        elif name == "analyse_radiology_report":
            result = await _analyse_radiology_report(**arguments)
        elif name == "generate_pdf_report":
            result = await _generate_pdf_report(**arguments)
        elif name == "generate_docx_memo":
            result = await _generate_docx_memo(**arguments)
        elif name == "web_search":
            try:
                arguments["max_results"] = int(arguments.get("max_results", 5))
            except:
                arguments["max_results"] = 5
            result = await _web_search(**arguments)
        elif name == "fetch_page":
            result = await _fetch_page(**arguments)
        elif name == "extract_article":
            result = await _extract_article(**arguments)
        elif name == "search_and_summarise":
            try:
                arguments["num_sources"] = int(arguments.get("num_sources", 3))
            except:
                arguments["num_sources"] = 3
            result = await _search_and_summarise(**arguments)
        elif name == "check_url":
            result = await _check_url(**arguments)
        elif name == "search_live_flights":
            result = await _search_live_flights(**arguments)
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        _log_debug(f"Tool {name} result: {json.dumps(result)[:200]}...")
    except Exception as e:
        _log_debug(f"Tool {name} CRITICAL ERROR: {str(e)}")
        result = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(result))]

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())