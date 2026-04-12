from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

def process_patient(raw: dict) -> dict | None:
    try:
        patient_id = raw.get("patientId")
        if not patient_id:
            return None

        vitals = {
            "patient_id":   patient_id,
            "patient_name": raw.get("patientName", patient_id),
            "room_number":  raw.get("room", "N/A"),
            "device_id":    raw.get("deviceId", "UNKNOWN"),
            "heart_rate":   _safe_float(raw.get("heartRate")),
            "spo2":         _safe_float(raw.get("spo2")),
            "bp_systolic":  _safe_float(raw.get("systolicBP")),
            "bp_diastolic": _safe_float(raw.get("diastolicBP")),
            "temperature":  _safe_float(raw.get("temperature")),
            "respiration_rate": _safe_float(raw.get("respirationRate")),
            "etco2":        _safe_float(raw.get("etco2")),
            "data_source":  "IntelliVue_Simulator",
            "timestamp":    raw.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        }
        return vitals

    except Exception as e:
        logger.error(f"Processor error: {e}", exc_info=True)
        return None

def _safe_float(value) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
