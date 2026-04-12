import json
import asyncio
import sqlite3
import os
from datetime import datetime, timedelta, timezone
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

VITALS_DB = os.getenv("VITALS_DB_PATH", "data/patient_vitals.db")
LOG_PATH = "logs/mcp_debug.log"

os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

def _log_debug(msg: str):
    timestamp = datetime.now().isoformat()
    with open(LOG_PATH, "a") as f:
        f.write(f"[{timestamp}] [intellivue] {msg}\n")

app = Server("intellivue-monitoring")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_all_patients",
            description=(
                "Returns a list of all monitored patients, including their names, IDs, and rooms. "
                "Can optionally filter by ward. "
                "Use when asked to 'list patients', 'patient names in the icu', or 'who is being monitored'."
            ),
            inputSchema={
                "type": "object", 
                "properties": {
                    "ward": {
                        "type": "string",
                        "description": "Optional ward prefix (e.g., ICU, HD-1)"
                    }
                }
            }
        ),
        Tool(
            name="get_patient_vitals",
            description=(
                "Get the latest vital signs for a specific patient by patient ID. "
                "Returns HR, SpO2, BP, temperature, respiration rate, EtCO2, "
                "alert level, and clinical alerts."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "patient_id": {
                        "type": "string",
                        "description": "Patient ID e.g. PT-001"
                    }
                },
                "required": ["patient_id"]
            }
        ),
        Tool(
            name="get_all_critical_patients",
            description=(
                "Returns distinct patients who hit a CRITICAL alert level within the past N hours. "
                "Use when asked 'who needs immediate attention' or 'patients in critical state in the past hour'."
            ),
            inputSchema={
                "type": "object", 
                "properties": {
                    "hours": {
                        "type": "number",
                        "description": "Hours to look back (default 1)",
                        "default": 1
                    }
                }
            }
        ),
        Tool(
            name="get_patient_history",
            description=(
                "Returns vital signs history for a patient over the last N hours."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"},
                    "hours": {
                        "type": "number",
                        "description": "Hours of history to return (max 24)",
                        "default": 1
                    }
                },
                "required": ["patient_id"]
            }
        ),
        Tool(
            name="get_ward_summary",
            description=(
                "Returns a summary of all patients in a specific ward, "
                "including alert level counts. Pass ward prefix e.g. 'ICU'."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ward": {
                        "type": "string",
                        "description": "Ward prefix e.g. ICU, HD-1"
                    }
                },
                "required": ["ward"]
            }
        ),
        Tool(
            name="trigger_nurse_alert",
            description=(
                "Manually queue a clinical alert to the assigned nurse for a patient. "
                "Use for situations requiring immediate human escalation."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"},
                    "message":    {"type": "string"}
                },
                "required": ["patient_id", "message"]
            }
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    args = arguments or {}
    _log_debug(f"Tool called: {name} with args: {json.dumps(args)}")
    try:
        if name == "get_all_patients":
            res_content = _get_all_patients(args.get("ward"))
        elif name == "get_patient_vitals":
            res_content = _get_latest_vitals(args["patient_id"])
        elif name == "get_all_critical_patients":
            try:
                hours = float(args.get("hours", 1))
            except:
                hours = 1.0
            res_content = _get_critical_patients(hours)
        elif name == "get_patient_history":
            try:
                hours = float(args.get("hours", 1))
            except:
                hours = 1.0
            res_content = _get_history(args["patient_id"], hours)
        elif name == "get_ward_summary":
            res_content = _get_ward_summary(args["ward"])
        elif name == "trigger_nurse_alert":
            res_content = _queue_manual_alert(args["patient_id"], args["message"])
        else:
            res_content = [TextContent(type="text", text=f"Unknown tool: {name}")]
            
        _log_debug(f"Tool {name} result: {res_content[0].text[:200]}...")
        return res_content
    except Exception as e:
        _log_debug(f"Tool {name} CRITICAL ERROR: {str(e)}")
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]

def _db():
    conn = sqlite3.connect(VITALS_DB)
    conn.row_factory = sqlite3.Row
    return conn

def _get_all_patients(ward: str = None) -> list[TextContent]:
    try:
        since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        conn = _db()
        if ward:
            rows = conn.execute("""
                SELECT patient_id, patient_name, room_number, MAX(timestamp) as last_seen_time 
                FROM patient_vitals 
                WHERE timestamp > ? AND room_number LIKE ?
                GROUP BY patient_id 
                ORDER BY room_number
            """, (since, f"{ward}%")).fetchall()
        else:
            rows = conn.execute("""
                SELECT patient_id, patient_name, room_number, MAX(timestamp) as last_seen_time 
                FROM patient_vitals 
                WHERE timestamp > ? 
                GROUP BY patient_id 
                ORDER BY room_number
            """, (since,)).fetchall()
        conn.close()
        if not rows:
            return [TextContent(type="text", text=f"No patients monitored in the last hour{' in ' + ward if ward else ''}.")]
        return [TextContent(type="text", text=json.dumps([dict(r) for r in rows], indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

def _get_latest_vitals(patient_id: str) -> list[TextContent]:
    try:
        conn = _db()
        row = conn.execute("""
            SELECT * FROM patient_vitals
            WHERE patient_id = ?
            ORDER BY timestamp DESC LIMIT 1
        """, (patient_id,)).fetchone()
        conn.close()
        if not row:
            return [TextContent(type="text", text=f"No vitals found for {patient_id}")]
        return [TextContent(type="text", text=json.dumps(dict(row), indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

def _get_critical_patients(hours: float = 1) -> list[TextContent]:
    try:
        since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        conn = _db()
        rows = conn.execute("""
            SELECT patient_id, patient_name, room_number,
                   heart_rate, spo2, bp_systolic, bp_diastolic,
                   temperature_celsius, respiration_rate, etco2,
                   MAX(timestamp) as last_critical_time, Count(*) as critical_events_count
            FROM patient_vitals
            WHERE alert_level = 'CRITICAL' AND timestamp > ?
            GROUP BY patient_id
            ORDER BY last_critical_time DESC
        """, (since,)).fetchall()
        conn.close()
        if not rows:
            return [TextContent(type="text", text=f"No CRITICAL patients detected in the past {hours} hours.")]
        return [TextContent(type="text", text=json.dumps([dict(r) for r in rows], indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

def _get_history(patient_id: str, hours: float) -> list[TextContent]:
    try:
        since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        conn = _db()
        rows = conn.execute("""
            SELECT timestamp, heart_rate, spo2, bp_systolic, bp_diastolic,
                   temperature_celsius, respiration_rate, etco2, alert_level
            FROM patient_vitals
            WHERE patient_id = ? AND timestamp > ?
            ORDER BY timestamp DESC LIMIT 200
        """, (patient_id, since)).fetchall()
        conn.close()
        return [TextContent(type="text", text=json.dumps({
            "patient_id": patient_id,
            "hours": hours,
            "record_count": len(rows),
            "history": [dict(r) for r in rows]
        }, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

def _get_ward_summary(ward: str) -> list[TextContent]:
    try:
        since = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        conn = _db()
        rows = conn.execute("""
            SELECT patient_id, patient_name, room_number,
                   heart_rate, spo2, bp_systolic, bp_diastolic,
                   temperature_celsius, respiration_rate, etco2,
                   alert_level, clinical_alerts, MAX(timestamp) as timestamp
            FROM patient_vitals
            WHERE room_number LIKE ? AND timestamp > ?
            GROUP BY patient_id
            ORDER BY alert_level DESC, room_number
        """, (f"{ward}%", since)).fetchall()
        conn.close()
        result = [dict(r) for r in rows]
        return [TextContent(type="text", text=json.dumps({
            "ward":            ward,
            "total_patients":  len(result),
            "critical_count":  sum(1 for r in result if r["alert_level"] == "CRITICAL"),
            "warning_count":   sum(1 for r in result if r["alert_level"] == "WARNING"),
            "normal_count":    sum(1 for r in result if r["alert_level"] == "NORMAL"),
            "patients":        result
        }, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

def _queue_manual_alert(patient_id: str, message: str) -> list[TextContent]:
    try:
        conn = _db()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS manual_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT, message TEXT,
                triggered_at TEXT, status TEXT
            )
        """)
        conn.execute(
            "INSERT INTO manual_alerts VALUES (NULL,?,?,?,?)",
            (patient_id, message, datetime.now(timezone.utc).isoformat(), "QUEUED")
        )
        conn.commit()
        conn.close()
        return [TextContent(type="text", text=json.dumps({
            "status": "queued",
            "patient_id": patient_id,
            "message": message
        }))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]

async def main():
    if not os.path.exists(VITALS_DB):
        os.makedirs(os.path.dirname(VITALS_DB), exist_ok=True)
        conn = sqlite3.connect(VITALS_DB)
        conn.close()
        
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
