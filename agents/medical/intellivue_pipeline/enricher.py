from datetime import datetime, timezone

def enrich_vitals(v: dict) -> dict:
    if v.get("bp_systolic") and v.get("bp_diastolic"):
        v["pulse_pressure"] = v["bp_systolic"] - v["bp_diastolic"]
        v["mean_arterial_pressure"] = round(
            v["bp_diastolic"] + (v["pulse_pressure"] / 3)
        )

    if v.get("temperature"):
        v["temperature_celsius"]    = v["temperature"]
        v["temperature_fahrenheit"] = round(
            (v["temperature"] * 9 / 5 + 32), 1
        )

    v["clinical_status"]  = _determine_clinical_status(v)
    v["alert_level"]      = _determine_alert_level(v)
    v["clinical_alerts"]  = _generate_clinical_alerts(v)
    v["processed_at"]     = datetime.now(timezone.utc).isoformat()
    v["system_status"]    = "PROCESSED"

    return v

def _determine_clinical_status(v: dict) -> str:
    abnormal = [
        v.get("heart_rate")       and (v["heart_rate"] < 60 or v["heart_rate"] > 100),
        v.get("spo2")             and v["spo2"] < 95,
        v.get("bp_systolic")      and (v["bp_systolic"] > 140 or v["bp_systolic"] < 90),
        v.get("temperature")      and (v["temperature"] > 38.0 or v["temperature"] < 36.0),
        v.get("respiration_rate") and (v["respiration_rate"] < 12 or v["respiration_rate"] > 20),
    ]
    return "ABNORMAL" if any(abnormal) else "NORMAL"

def _determine_alert_level(v: dict) -> str:
    critical = [
        v.get("heart_rate")       and (v["heart_rate"] < 50 or v["heart_rate"] > 120),
        v.get("spo2")             and v["spo2"] < 90,
        v.get("bp_systolic")      and (v["bp_systolic"] > 180 or v["bp_systolic"] < 80),
        v.get("temperature")      and (v["temperature"] > 39.0 or v["temperature"] < 35.0),
        v.get("respiration_rate") and (v["respiration_rate"] < 8 or v["respiration_rate"] > 30),
    ]
    if any(critical):
        return "CRITICAL"
    if v.get("clinical_status") == "ABNORMAL":
        return "WARNING"
    return "NORMAL"

def _generate_clinical_alerts(v: dict) -> list[str]:
    alerts = []

    hr = v.get("heart_rate")
    if hr:
        if hr < 50:        alerts.append("Severe Bradycardia")
        elif hr > 120:     alerts.append("Severe Tachycardia")
        elif hr < 60:      alerts.append("Bradycardia")
        elif hr > 100:     alerts.append("Tachycardia")

    spo2 = v.get("spo2")
    if spo2:
        if spo2 < 90:      alerts.append("Severe Hypoxemia")
        elif spo2 < 95:    alerts.append("Hypoxemia")

    sys_bp = v.get("bp_systolic")
    if sys_bp:
        if sys_bp > 180:   alerts.append("Hypertensive Crisis")
        elif sys_bp < 80:  alerts.append("Severe Hypotension")
        elif sys_bp > 140: alerts.append("Hypertension")
        elif sys_bp < 90:  alerts.append("Hypotension")

    temp = v.get("temperature")
    if temp:
        if temp > 39.0:    alerts.append("High Fever")
        elif temp < 35.0:  alerts.append("Hypothermia")
        elif temp > 38.0:  alerts.append("Fever")

    rr = v.get("respiration_rate")
    if rr:
        if rr < 8:         alerts.append("Severe Bradypnea")
        elif rr > 30:      alerts.append("Severe Tachypnea")

    etco2 = v.get("etco2")
    if etco2:
        if etco2 < 25:     alerts.append("Severe Hypocapnia")
        elif etco2 > 50:   alerts.append("Hypercapnia")
        elif etco2 < 30:   alerts.append("Hypocapnia")

    return alerts
