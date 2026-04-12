"""
MCP Server: File/Documentation Tools.
"""
import os
import json
import asyncio
from pathlib import Path
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import json
from datetime import datetime
from pathlib import Path
import fitz  # PyMuPDF
import pdfplumber
import openpyxl
from docx import Document
import pytesseract
from PIL import Image
from markitdown import MarkItDown

LOG_PATH = "logs/mcp_debug.log"
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

def _log_debug(msg: str):
    timestamp = datetime.now().isoformat()
    with open(LOG_PATH, "a") as f:
        f.write(f"[{timestamp}] [file_tools] {msg}\n")

app = Server("mcp-file-tools")

def _resolve_path(path: str) -> str:
    """Ensure we can find the file by checking root relative if needed."""
    p = Path(path)
    if p.is_absolute() and p.exists():
        return str(p)
    
    # Try relative to CWD
    if p.exists():
        return str(p)
        
    # Try relative to project root (in case we are in a subfolder)
    # Assuming the project root has mcp_servers/
    root = Path(os.getcwd())
    potential = root / path
    if potential.exists():
        return str(potential)
    
    return str(p) # Return original if not found, let it fail with error msg

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="read_pdf",
            description="Read PDF text and tables",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        ),
        types.Tool(
            name="read_excel",
            description="Read Excel sheet",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "sheet": {"type": "string"}
                },
                "required": ["path"]
            }
        ),
        types.Tool(
            name="read_word",
            description="Read Word document",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        ),
        types.Tool(
            name="ocr_image",
            description="OCR Image to string",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        ),
        types.Tool(
            name="write_excel",
            description="Write list of dicts to Excel",
            inputSchema={
                "type": "object",
                "properties": {
                    "data": {"type": "array", "items": {"type": "object"}},
                    "path": {"type": "string"},
                    "sheet_name": {"type": "string"}
                },
                "required": ["data", "path"]
            }
        ),
        types.Tool(
            name="write_word",
            description="Write text to Word file",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "path": {"type": "string"},
                    "title": {"type": "string"}
                },
                "required": ["content", "path"]
            }
        ),
        types.Tool(
            name="convert_to_markdown",
            description="Convert file to markdown via MarkItDown",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        )
    ]

def _read_pdf(path: str) -> dict:
    try:
        abs_path = _resolve_path(path)
        doc = fitz.open(abs_path)
        full_text = []
        for page in doc:
            full_text.append(page.get_text())
        
        tables = []
        try:
            with pdfplumber.open(str(p)) as pdf:
                for page in pdf.pages:
                    extracts = page.extract_tables()
                    if extracts:
                        tables.extend(extracts)
        except Exception:
            pass # fallback to text only

        text_str = "\n".join(full_text)
        if len(text_str) > 400000:
            text_str = text_str[:400000] + "\n\n[WARNING: Document truncated to fit local LLM context limits. Summary based on partial content.]"
        return {"text": text_str, "pages": len(doc), "tables": tables, "word_count": len(text_str.split())}
    except Exception as e:
        return {"error": str(e)}

def _read_excel(path: str, sheet: str = None) -> dict:
    try:
        abs_path = _resolve_path(path)
        wb = openpyxl.load_workbook(abs_path, data_only=True)
        
        available_sheets = wb.sheetnames
        if sheet and sheet not in available_sheets:
            # Fallback to active sheet but warn
            ws = wb.active
            fallback_warning = f"Sheet '{sheet}' not found. Falling back to active sheet '{ws.title}'. Available: {available_sheets}"
        else:
            ws = wb[sheet] if sheet else wb.active
            fallback_warning = None
            
        rows = list(ws.values)
        if not rows:
            return {"headers": [], "rows": [], "row_count": 0, "sheet_name": ws.title, "warning": fallback_warning}
        
        headers = [str(x) if x is not None else "" for x in rows[0]]
        data_rows = []
        for r in rows[1:]:
            row_dict = {
                headers[i]: (r[i] if isinstance(r[i], (int, float, bool, type(None))) else str(r[i])) 
                for i in range(len(headers)) if i < len(r)
            }
            data_rows.append(row_dict)
            
        return {
            "headers": headers, 
            "rows": data_rows, 
            "row_count": len(data_rows), 
            "sheet_name": ws.title,
            "available_sheets": available_sheets,
            "warning": fallback_warning
        }
    except Exception as e:
        # If it's a sheet error, provide the list
        try:
            wb = openpyxl.load_workbook(abs_path)
            return {"error": str(e), "available_sheets": wb.sheetnames}
        except:
            return {"error": str(e)}

def _read_word(path: str) -> dict:
    try:
        abs_path = _resolve_path(path)
        doc = Document(abs_path)
        paras = [p.text for p in doc.paragraphs if p.text.strip()]
        
        tables_count = len(doc.tables)
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paras.append(cell.text.strip())
                        
        text_str = "\n".join(paras)
        return {"text": text_str, "paragraphs": len(doc.paragraphs), "tables": tables_count}
    except Exception as e:
        return {"error": str(e)}

def _ocr_image(path: str) -> dict:
    try:
        img = Image.open(str(Path(path)))
        text = pytesseract.image_to_string(img)
        return {"text": text, "chars": len(text)}
    except Exception as e:
        return {"error": str(e)}

def _write_excel(data: list, path: str, sheet_name: str = "Sheet1") -> dict:
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_name
        
        if not data:
            wb.save(str(Path(path)))
            return {"written": True, "rows": 0, "path": str(Path(path))}
            
        headers = list(data[0].keys())
        ws.append(headers)
        
        for row in data:
            ws.append([row.get(h, "") for h in headers])
            
        wb.save(str(Path(path)))
        return {"written": True, "rows": len(data), "path": str(Path(path))}
    except Exception as e:
        return {"error": str(e)}

def _write_word(content: str, path: str, title: str = "") -> dict:
    try:
        doc = Document()
        if title:
            doc.add_heading(title, 0)
            
        for para in content.split("\n\n"):
            if para.strip():
                doc.add_paragraph(para.strip())
                
        doc.save(str(Path(path)))
        return {"written": True, "path": str(Path(path))}
    except Exception as e:
        return {"error": str(e)}

def _convert_to_markdown(path: str) -> dict:
    try:
        md = MarkItDown()
        result = md.convert(str(Path(path)))
        return {"markdown": result.text_content, "chars": len(result.text_content)}
    except Exception as e:
        return {"error": str(e)}

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    loop = asyncio.get_event_loop()
    _log_debug(f"Tool called: {name} with args: {json.dumps(arguments)}")
    try:
        if name == "read_pdf":
            result = await loop.run_in_executor(None, _read_pdf, arguments["path"])
        elif name == "read_excel":
            result = await loop.run_in_executor(None, _read_excel, arguments["path"], arguments.get("sheet"))
        elif name == "read_word":
            result = await loop.run_in_executor(None, _read_word, arguments["path"])
        elif name == "ocr_image":
            result = await loop.run_in_executor(None, _ocr_image, arguments["path"])
        elif name == "write_excel":
            result = await loop.run_in_executor(None, _write_excel, arguments["data"], arguments["path"], arguments.get("sheet_name", "Sheet1"))
        elif name == "write_word":
            result = await loop.run_in_executor(None, _write_word, arguments["content"], arguments["path"], arguments.get("title", ""))
        elif name == "convert_to_markdown":
            result = await loop.run_in_executor(None, _convert_to_markdown, arguments["path"])
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        _log_debug(f"Tool {name} result status: {'error' if 'error' in result else 'success'}")
    except Exception as e:
        _log_debug(f"Tool {name} CRITICAL ERROR: {str(e)}")
        result = {"error": str(e)}
        
    return [types.TextContent(type="text", text=json.dumps(result))]

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
