import os
from dotenv import load_dotenv
load_dotenv()
import logging
import aiosmtplib
from email.message import EmailMessage
from agents.medical.intellivue_pipeline.database import (
    is_alert_suppressed, set_alert_cooldown,
    log_alert, get_nurse_for_room
)

logger = logging.getLogger(__name__)

SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
ALERT_FROM    = os.getenv("ALERT_FROM_EMAIL", "icu-alerts@hospital.com")

async def route_alert(v: dict):
    level = v.get("alert_level", "NORMAL")
    if level == "NORMAL":
        return 

    patient_id = v["patient_id"]

    if is_alert_suppressed(patient_id):
        log_alert(
            patient_id, v.get("room_number", ""), level,
            v.get("clinical_alerts", []), "", "SUPPRESSED"
        )
        return

    nurse = get_nurse_for_room(v.get("room_number", ""))
    nurse_email = nurse.get("nurse_email") or os.getenv("FALLBACK_NURSE_EMAIL", "fallback@hospital.com")
    nurse_name  = nurse.get("nurse_name", "Nurse")

    if level == "CRITICAL":
        subject, body = _build_critical_email(v, nurse_name)
    else:
        subject, body = _build_warning_email(v, nurse_name)

    if not SMTP_USER or not SMTP_PASSWORD:
        logger.warning(f"Simulating alert send to {nurse_email}: {subject}")
        success = True
    else:
        success = await _send_email(nurse_email, subject, body)

    if success:
        set_alert_cooldown(patient_id)
        log_alert(
            patient_id, v.get("room_number", ""), level,
            v.get("clinical_alerts", []), nurse_email, "SENT"
        )
    else:
        log_alert(
            patient_id, v.get("room_number", ""), level,
            v.get("clinical_alerts", []), nurse_email, "FAILED"
        )

def _build_critical_email(v: dict, nurse_name: str) -> tuple[str, str]:
    alerts_str = ", ".join(v.get("clinical_alerts", [])) or "None"
    subject = f"🚨 CRITICAL ALERT — {v.get('patient_name')} | Room {v.get('room_number')}"
    body = f"""PHILIPS INTELLIVUE — CRITICAL PATIENT ALERT
{'=' * 50}

Dear {nurse_name},

Patient:  {v.get('patient_name')} (ID: {v.get('patient_id')})
Room:     {v.get('room_number')}
Time:     {v.get('processed_at')}

CRITICAL VITALS:
  Heart Rate:    {v.get('heart_rate', 'N/A')} bpm
  SpO₂:          {v.get('spo2', 'N/A')}%
  BP:            {v.get('bp_systolic', 'N/A')}/{v.get('bp_diastolic', 'N/A')} mmHg
  MAP:           {v.get('mean_arterial_pressure', 'N/A')} mmHg

ACTIVE ALERTS:  {alerts_str}
"""
    return subject, body

def _build_warning_email(v: dict, nurse_name: str) -> tuple[str, str]:
    alerts_str = ", ".join(v.get("clinical_alerts", [])) or "None"
    subject = f"⚠️ WARNING — {v.get('patient_name')} | Room {v.get('room_number')}"
    body = f"WARNING ALERT for {v.get('patient_name')}.\nAlerts: {alerts_str}\nStatus: {v.get('clinical_status')}"
    return subject, body

async def _send_email(to: str, subject: str, body: str) -> bool:
    try:
        msg = EmailMessage()
        msg["From"]    = ALERT_FROM
        msg["To"]      = to
        msg["Subject"] = subject
        msg.set_content(body)

        await aiosmtplib.send(
            msg,
            hostname=SMTP_HOST,
            port=SMTP_PORT,
            username=SMTP_USER,
            password=SMTP_PASSWORD,
            start_tls=True,
        )
        return True
    except Exception as e:
        logger.error(f"Email send failed to {to}: {e}")
        return False
