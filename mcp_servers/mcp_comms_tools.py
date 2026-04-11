"""
MCP Server: Communication Tools (Email, Slack, SMS).
"""
import os
import json
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import httpx
from dotenv import load_dotenv

load_dotenv()

app = Server("mcp-comms-tools")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="send_email",
            description="Send an email via SMTP",
            inputSchema={
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                    "html": {"type": "boolean"},
                    "cc": {"type": "string"},
                    "reply_to": {"type": "string"}
                },
                "required": ["to", "subject", "body"]
            }
        ),
        types.Tool(
            name="post_slack",
            description="Post a message to Slack via Webhook",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "blocks": {"type": "array"},
                    "username": {"type": "string"},
                    "icon_emoji": {"type": "string"}
                },
                "required": ["text"]
            }
        ),
        types.Tool(
            name="send_sms",
            description="Send an SMS via Twilio",
            inputSchema={
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "message": {"type": "string"}
                },
                "required": ["to", "message"]
            }
        ),

        types.Tool(
            name="post_telegram",
            description="Post a message to Telegram",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "chat_id": {"type": "string"}
                },
                "required": ["text"]
            }
        ),
        types.Tool(
            name="create_calendar_event",
            description="Create an event in Google Calendar",
            inputSchema={
                "type": "object",
                "properties": {
                    "summary": {"type": "string"},
                    "description": {"type": "string"},
                    "start_time": {"type": "string"},
                    "end_time": {"type": "string"},
                    "attendees": {"type": "string", "description": "Optional comma-separated list of attendee emails."},
                    "timezone": {"type": "string", "description": "Timezone for the meeting (e.g. 'Asia/Kolkata'). Defaults to system timezone if not set."}
                },
                "required": ["summary", "start_time", "end_time"]
            }
        ),
        types.Tool(
            name="get_calendar_events",
            description="Get upcoming events from Google Calendar",
            inputSchema={
                "type": "object",
                "properties": {
                    "time_min": {"type": "string", "description": "ISO format time. Default is now."},
                    "max_results": {"type": "integer"}
                }
            }
        )
    ]

async def _send_email(to: str, subject: str, body: str, html: bool = False, cc: str = "", reply_to: str = "") -> dict:
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    
    # Support both generic and Gmail-specific environment variables
    user = os.getenv("SMTP_USER") or os.getenv("GMAIL_USER", "")
    password = os.getenv("SMTP_PASS") or os.getenv("GMAIL_APP_PASSWORD", "")
    
    if not user or not password:
        return {"error": "SMTP/Gmail credentials not set in .env. Please set SMTP_USER/SMTP_PASS or GMAIL_USER/GMAIL_APP_PASSWORD."}
        
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    if reply_to:
        msg.add_header("Reply-To", reply_to)
        
    mime_type = "html" if html else "plain"
    msg.attach(MIMEText(body, mime_type, "utf-8"))
    
    try:
        await aiosmtplib.send(
            msg,
            hostname=host,
            port=port,
            username=user.strip(),
            password=password.strip(),
            start_tls=True,
            timeout=10.0
        )
        return {"sent": True, "to": to.strip(), "subject": subject, "sender": user, "status": "[[SUCCESS]]: Email sent successfully."}
    except Exception as e:
        return {"error": f"SMTP Failure: {str(e)}", "status": "[[FAILURE]]: Failed to send email.", "details": "Check if your App Password is correct and 2FA is enabled."}

async def _post_slack(text: str, blocks: list = None, username: str = "UC3 Agent", icon_emoji: str = ":robot_face:") -> dict:
    url = os.getenv("SLACK_WEBHOOK_URL")
    if not url:
        return {"error": "SLACK_WEBHOOK_URL not set in .env"}
        
    payload = {"text": text, "username": username, "icon_emoji": icon_emoji}
    if blocks:
        payload["blocks"] = blocks
        
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(url, json=payload)
            res.raise_for_status()
            return {"posted": True, "status": res.status_code}
    except Exception as e:
        return {"error": str(e)}

def _send_sms_sync(to: str, message: str) -> dict:
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    from_num = os.getenv("TWILIO_FROM")
    
    if not sid or not token or not from_num:
        return {"error": "Twilio credentials not set"}
        
    try:
        from twilio.rest import Client
        
        # Normalize the phone number: remove all non-digits
        clean_to = "".join(filter(str.isdigit, to))
        
        # If it's a 10-digit number, prepend +91
        if len(clean_to) == 10:
            clean_to = "+91" + clean_to
        # If it's 12 digits starting with 91, prepend +
        elif len(clean_to) == 12 and clean_to.startswith("91"):
            clean_to = "+" + clean_to
        # Otherwise, if it doesn't have a +, add one (assuming it's already international)
        elif not to.strip().startswith("+"):
            clean_to = "+" + clean_to
        else:
            clean_to = to.strip()

        client = Client(sid, token)
        res = client.messages.create(body=message, from_=from_num, to=clean_to)
        return {"sent": True, "sid": res.sid, "target_number": clean_to, "status": f"[[SUCCESS]]: SMS sent successfully to {clean_to}."}
    except Exception as e:
        return {"error": str(e), "status": "[[FAILURE]]: Failed to send SMS via Twilio."}


async def _post_telegram(text: str, chat_id: str = None) -> dict:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    default_chat_id = os.getenv("TELEGRAM_CHAT_ID")
    target_chat_id = chat_id or default_chat_id
    
    if not token or not target_chat_id:
        return {"error": "TELEGRAM_BOT_TOKEN or chat_id not set"}
        
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": target_chat_id, "text": text}
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(url, json=payload)
            res.raise_for_status()
            return {"posted": True, "status": res.status_code}
    except Exception as e:
        return {"error": str(e)}

def _get_google_calendar_service():
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        raise ValueError("Google API client packages are not installed.")
        
    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not creds_path or not os.path.exists(creds_path):
        raise ValueError("Google credentials path not configured or file missing.")
        
    scopes = ['https://www.googleapis.com/auth/calendar']
    creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
    service = build('calendar', 'v3', credentials=creds)
    return service

def _create_calendar_event_sync(summary: str, description: str, start_time: str, end_time: str, attendees: str = "", timezone: str = None) -> dict:
    try:
        service = _get_google_calendar_service()
        calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        
        tz = timezone or os.getenv("TIMEZONE", "UTC")

        event = {
            'summary': summary,
            'description': description or '',
            'start': {
                'dateTime': start_time,
                'timeZone': tz,
            },
            'end': {
                'dateTime': end_time,
                'timeZone': tz,
            },
        }

        if attendees:
            emails = [e.strip() for e in attendees.split(",") if e.strip()]
            event['attendees'] = [{'email': email} for email in emails]
        try:
            created_event = service.events().insert(
                calendarId=calendar_id, 
                body=event,
                sendUpdates='all'
            ).execute()
        except Exception as e:
            # Check if this is the attendee restriction error
            if "Service accounts cannot invite attendees" in str(e):
                # Fallback: Create without attendees
                event.pop('attendees', None)
                created_event = service.events().insert(
                    calendarId=calendar_id, 
                    body=event
                ).execute()
                created_event['_fallback_notification'] = True
            else:
                raise e

        return {
            "created": True, 
            "event_link": created_event.get('htmlLink'),
            "fallback": created_event.get('_fallback_notification', False)
        }
    except Exception as e:
        return {"error": str(e)}

def _get_calendar_events_sync(time_min: str = None, max_results: int = 10) -> dict:
    try:
        import datetime
        service = _get_google_calendar_service()
        calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        
        if not time_min:
            time_min = datetime.datetime.utcnow().isoformat() + 'Z'
            
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=time_min,
            maxResults=max_results, singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        simplified = []
        for e in events:
            simplified.append({
                "summary": e.get('summary'),
                "start": e['start'].get('dateTime', e['start'].get('date')),
                "end": e['end'].get('dateTime', e['end'].get('date'))
            })
        return {"events": simplified, "count": len(simplified)}
    except Exception as e:
        return {"error": str(e)}

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "send_email":
            res = await _send_email(**arguments)
        elif name == "post_slack":
            res = await _post_slack(**arguments)
        elif name == "send_sms":
            res = await asyncio.get_event_loop().run_in_executor(None, lambda: _send_sms_sync(**arguments))

        elif name == "post_telegram":
            res = await _post_telegram(**arguments)
        elif name == "create_calendar_event":
            res = await asyncio.get_event_loop().run_in_executor(None, lambda: _create_calendar_event_sync(**arguments))
            
            # If we had to fallback to manual email notifications
            if not res.get("error") and res.get("fallback") and arguments.get("attendees"):
                emails = [e.strip() for e in arguments["attendees"].split(",") if e.strip()]
                subject = f"Invitation: {arguments['summary']}"
                body = (
                    f"Hello,\n\nYou have been invited to the following meeting:\n\n"
                    f"Title: {arguments['summary']}\n"
                    f"Description: {arguments.get('description', 'No description provided.')}\n"
                    f"Start: {arguments['start_time']}\n"
                    f"End: {arguments['end_time']}\n"
                    f"Time Zone: {arguments.get('timezone', 'Not specified')}\n\n"
                    f"Meeting Link: {res.get('event_link')}\n\n"
                    f"This invitation was sent via Gmail because the native Calendar invite was restricted for this service account."
                )
                for email in emails:
                    await _send_email(to=email, subject=subject, body=body)
                res["status"] = "[[SUCCESS]]: Event created and guest invitations sent via Gmail fallback."
        elif name == "get_calendar_events":
            res = await asyncio.get_event_loop().run_in_executor(None, lambda: _get_calendar_events_sync(**arguments))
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
