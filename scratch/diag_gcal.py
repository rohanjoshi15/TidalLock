
import os
import json
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

def diagnostic_test():
    creds_path = "secrets/google_calendar_sa.json"
    calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
    
    if not os.path.exists(creds_path):
        print(f"Error: Credentials file not found at {creds_path}")
        return

    scopes = ['https://www.googleapis.com/auth/calendar']
    creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
    service = build('calendar', 'v3', credentials=creds)

    start_time = (datetime.datetime.utcnow() + datetime.timedelta(days=1)).isoformat() + 'Z'
    end_time = (datetime.datetime.utcnow() + datetime.timedelta(days=1, hours=1)).isoformat() + 'Z'

    event = {
        'summary': 'Diagnostic Test Event',
        'start': {'dateTime': start_time, 'timeZone': 'UTC'},
        'end': {'dateTime': end_time, 'timeZone': 'UTC'},
        'attendees': [{'email': 'neuron.110505@gmail.com'}]
    }

    print(f"Attempting to create event in calendar: {calendar_id}")
    try:
        # Testing WITHOUT sendUpdates to see if invitations are allowed then
        created_event = service.events().insert(
            calendarId=calendar_id, 
            body=event
        ).execute()
        print(f"Success! Event created: {created_event.get('htmlLink')}")
    except Exception as e:
        print(f"DIAGNOSTIC FAILURE: {type(e).__name__}: {str(e)}")

if __name__ == "__main__":
    diagnostic_test()
