import datetime
from langchain_core.tools import tool
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import os
import pickle

SCOPES = ['https://www.googleapis.com/auth/calendar']

# Resolve credential files next to this script so the agent works from any working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(BASE_DIR, 'token.pickle')
CREDENTIALS_FILE = os.path.join(BASE_DIR, 'credentials.json')

def get_calendar_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    return build('calendar', 'v3', credentials=creds)

def format_conflict(event):
    """Describes an existing event; all-day events carry 'date' instead of 'dateTime'."""
    start = event.get('start') or {}
    start_value = start.get('dateTime') or start.get('date') or 'unknown time'
    return f"{event.get('summary', '(no title)')} ({start_value})"

@tool
def check_availability(start_time: str, end_time: str) -> str:
    """
    Checks if a time slot is open on the Google Calendar.
    Args:
        start_time: ISO 8601 string format (e.g., '2026-08-10T14:00:00Z')
        end_time: ISO 8601 string format (e.g., '2026-08-10T15:00:00Z')
    """
    try:
        service = get_calendar_service()
        events_result = service.events().list(
            calendarId='primary',
            timeMin=start_time,
            timeMax=end_time,
            singleEvents=True
        ).execute()
        events = events_result.get('items', [])
        
        if not events:
            return f"STATUS: AVAILABLE. The slot from {start_time} to {end_time} is open. You must now invoke 'create_calendar_event' to book it."
        
        conflict_list = [format_conflict(e) for e in events]
        return f"STATUS: CONFLICT DETECTED! Existing meetings: {', '.join(conflict_list)}. Do not schedule here."
    except Exception as e:
        return f"Error checking calendar: {str(e)}"

@tool
def create_calendar_event(summary: str, start_time: str, end_time: str, description: str = "") -> str:
    """
    Books an event onto the primary Google Calendar.
    Args:
        summary: Title of the meeting.
        start_time: ISO 8601 string format.
        end_time: ISO 8601 string format.
        description: Optional longer description of the meeting.
    """
    try:
        service = get_calendar_service()
        event = {
            'summary': summary,
            'description': description,
            'start': {'dateTime': start_time, 'timeZone': 'UTC'},
            'end': {'dateTime': end_time, 'timeZone': 'UTC'},
        }
        created_event = service.events().insert(calendarId='primary', body=event).execute()
        return f"Successfully created event: {created_event.get('htmlLink')}"
    except Exception as e:
        return f"Failed to book event: {str(e)}"

ALL_TOOLS = [check_availability, create_calendar_event]
