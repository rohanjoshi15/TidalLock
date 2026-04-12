import sqlite3
import json
import os
import logging
from datetime import datetime, timezone
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_PATH = os.getenv("VITALS_DB_PATH", "data/patient_vitals.db")
ALERT_COOLDOWN_MINUTES = int(os.getenv("ALERT_COOLDOWN_MINUTES", "10"))

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS patient_vitals (
                id                      INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id              TEXT NOT NULL,
                patient_name            TEXT,
                room_number             TEXT,
                assigned_nurse          TEXT,
                timestamp               TEXT,
                processed_at            TEXT,
                heart_rate              REAL,
                spo2                    REAL,
                bp_systolic             REAL,
                bp_diastolic            REAL,
                mean_arterial_pressure  REAL,
                pulse_pressure          REAL,
                temperature_celsius     REAL,
                temperature_fahrenheit  REAL,
                respiration_rate        REAL,
                etco2                   REAL,
                clinical_status         TEXT,
                alert_level             TEXT,
                clinical_alerts         TEXT,
                device_id               TEXT,
                system_status           TEXT
            );

            CREATE TABLE IF NOT EXISTS alerts_log (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id      TEXT,
                room_number     TEXT,
                alert_level     TEXT,
                alerts_detail   TEXT,
                nurse_notified  TEXT,
                channel         TEXT DEFAULT 'EMAIL',
                sent_at         TEXT,
                status          TEXT
            );

            CREATE TABLE IF NOT EXISTS alert_cooldowns (
                patient_id      TEXT PRIMARY KEY,
                last_alert_at   TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS nurse_assignments (
                room_number     TEXT PRIMARY KEY,
                nurse_email     TEXT NOT NULL,
                nurse_name      TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_vitals_patient_time
                ON patient_vitals (patient_id, timestamp);
            CREATE INDEX IF NOT EXISTS idx_vitals_alert_level
                ON patient_vitals (alert_level, timestamp);
        """)

def write_vitals(v: dict):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO patient_vitals (
                patient_id, patient_name, room_number, assigned_nurse,
                timestamp, processed_at,
                heart_rate, spo2, bp_systolic, bp_diastolic,
                mean_arterial_pressure, pulse_pressure,
                temperature_celsius, temperature_fahrenheit,
                respiration_rate, etco2,
                clinical_status, alert_level, clinical_alerts,
                device_id, system_status
            ) VALUES (
                :patient_id, :patient_name, :room_number, :assigned_nurse,
                :timestamp, :processed_at,
                :heart_rate, :spo2, :bp_systolic, :bp_diastolic,
                :mean_arterial_pressure, :pulse_pressure,
                :temperature_celsius, :temperature_fahrenheit,
                :respiration_rate, :etco2,
                :clinical_status, :alert_level, :clinical_alerts,
                :device_id, :system_status
            )
        """, {
            **v,
            "clinical_alerts": json.dumps(v.get("clinical_alerts", [])),
            "mean_arterial_pressure":  v.get("mean_arterial_pressure"),
            "pulse_pressure":          v.get("pulse_pressure"),
            "temperature_celsius":     v.get("temperature_celsius"),
            "temperature_fahrenheit":  v.get("temperature_fahrenheit"),
            "assigned_nurse":          v.get("assigned_nurse", ""),
        })

def is_alert_suppressed(patient_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT last_alert_at FROM alert_cooldowns WHERE patient_id = ?",
            (patient_id,)
        ).fetchone()
        if not row:
            return False
        last = datetime.fromisoformat(row["last_alert_at"])
        return (datetime.now(timezone.utc) - last).total_seconds() < ALERT_COOLDOWN_MINUTES * 60

def set_alert_cooldown(patient_id: str):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO alert_cooldowns (patient_id, last_alert_at)
            VALUES (?, ?)
            ON CONFLICT(patient_id) DO UPDATE SET last_alert_at = excluded.last_alert_at
        """, (patient_id, datetime.now(timezone.utc).isoformat()))

def log_alert(patient_id: str, room: str, level: str, alerts: list, nurse_email: str, status: str):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO alerts_log
                (patient_id, room_number, alert_level, alerts_detail,
                 nurse_notified, sent_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_id, room, level, ", ".join(alerts),
            nurse_email, datetime.now(timezone.utc).isoformat(), status
        ))

def get_nurse_for_room(room_number: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT nurse_email, nurse_name FROM nurse_assignments WHERE room_number = ?",
            (room_number,)
        ).fetchone()
        if row:
            return {"nurse_email": row["nurse_email"], "nurse_name": row["nurse_name"]}
        return {}
