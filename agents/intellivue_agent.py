"""
IntelliVue Agent.
Processes and enriches clinical data from Philips IntelliVue monitors (HL7, CSV exports, Gateway JSON).
"""

import json
import os
from datetime import datetime
import re

from agents.base_agent import create_agent_app, Message

AGENT_CARD = {
    "name": "IntelliVue Agent",
    "description": "Processes clinical vitals from Philips IntelliVue (HL7, CSV, API).",
    "url": "http://localhost:8009",
    "version": "1.0.0",
    "capabilities": {},
    "skills": [{"id": "clinical_parse", "name": "Clinical Parsing", "description": "Extracts and enriches clinical vitals from raw medical device outputs."}]
}

def determine_clinical_status(v):
    abnormal = [
        v.get('heart_rate') and (v['heart_rate'] < 60 or v['heart_rate'] > 100),
        v.get('spo2') and v['spo2'] < 95,
        v.get('bp_systolic') and (v['bp_systolic'] > 140 or v['bp_systolic'] < 90),
        v.get('temperature') and (v['temperature'] > 38.0 or v['temperature'] < 36.0),
        v.get('respiration_rate') and (v['respiration_rate'] < 12 or v['respiration_rate'] > 20)
    ]
    return 'ABNORMAL' if any(abnormal) else 'NORMAL'

def determine_alert_level(v):
    critical = [
        v.get('heart_rate') and (v['heart_rate'] < 50 or v['heart_rate'] > 120),
        v.get('spo2') and v['spo2'] < 90,
        v.get('bp_systolic') and (v['bp_systolic'] > 180 or v['bp_systolic'] < 80),
        v.get('temperature') and (v['temperature'] > 39.0 or v['temperature'] < 35.0),
        v.get('respiration_rate') and (v['respiration_rate'] < 8 or v['respiration_rate'] > 30)
    ]
    if any(critical): return 'CRITICAL'
    if v.get('clinical_status') == 'ABNORMAL': return 'WARNING'
    return 'NORMAL'

def generate_clinical_alerts(v):
    alerts = []
    
    hr = v.get('heart_rate')
    if hr:
        if hr < 50: alerts.append('Severe Bradycardia')
        elif hr > 120: alerts.append('Severe Tachycardia')
        elif hr < 60: alerts.append('Bradycardia')
        elif hr > 100: alerts.append('Tachycardia')
        
    spo2 = v.get('spo2')
    if spo2:
        if spo2 < 90: alerts.append('Severe Hypoxemia')
        elif spo2 < 95: alerts.append('Hypoxemia')
        
    bp_sys = v.get('bp_systolic')
    if bp_sys:
        if bp_sys > 180: alerts.append('Hypertensive Crisis')
        elif bp_sys < 80: alerts.append('Severe Hypotension')
        elif bp_sys > 140: alerts.append('Hypertension')
        elif bp_sys < 90: alerts.append('Hypotension')
        
    temp = v.get('temperature')
    if temp:
        if temp > 39.0: alerts.append('High Fever')
        elif temp < 35.0: alerts.append('Hypothermia')
        elif temp > 38.0: alerts.append('Fever')
        
    return alerts

def enrich_vitals(vitals):
    if not vitals.get('patient_id') or vitals.get('patient_id') == 'UNKNOWN':
        pass # Allow anonymous patients for demo
        
    bp_sys = vitals.get('bp_systolic')
    bp_dia = vitals.get('bp_diastolic')
    if bp_sys and bp_dia:
        vitals['pulse_pressure'] = bp_sys - bp_dia
        vitals['mean_arterial_pressure'] = round(bp_dia + (vitals['pulse_pressure'] / 3))
        
    temp = vitals.get('temperature')
    if temp:
        vitals['temperature_celsius'] = temp
        vitals['temperature_fahrenheit'] = round((temp * 9/5 + 32) * 10) / 10
        
    vitals['clinical_status'] = determine_clinical_status(vitals)
    vitals['alert_level'] = determine_alert_level(vitals)
    vitals['clinical_alerts'] = generate_clinical_alerts(vitals)
    
    vitals['processed_at'] = datetime.utcnow().isoformat()
    vitals['system_status'] = 'PROCESSED'
    
    return vitals

def parse_hl7(text):
    segments = text.split('\n')
    vital_signs = {}
    patient_info = {}
    
    for segment in segments:
        segment = segment.strip()
        fields = segment.split('|')
        
        if segment.startswith('PID'):
            if len(fields) > 3: patient_info['patient_id'] = fields[3]
            if len(fields) > 5: patient_info['patient_name'] = fields[5]
            if len(fields) > 11: patient_info['room_number'] = fields[11]
            
        if segment.startswith('OBX'):
            if len(fields) > 5:
                observation_id = fields[3]
                try:
                    value = float(fields[5])
                except Exception:
                    value = 0
                
                if observation_id == 'MDC_ECG_HEART_RATE': vital_signs['heart_rate'] = value
                elif observation_id == 'MDC_PULS_OXIM_SAT_O2': vital_signs['spo2'] = value
                elif observation_id == 'MDC_PRESS_BLD_NONINV_SYS': vital_signs['bp_systolic'] = value
                elif observation_id == 'MDC_PRESS_BLD_NONINV_DIA': vital_signs['bp_diastolic'] = value
                elif observation_id == 'MDC_TEMP_BODY': vital_signs['temperature'] = value
                elif observation_id == 'MDC_RESP_RATE': vital_signs['respiration_rate'] = value
                elif observation_id == 'MDC_CO2_AWAY': vital_signs['etco2'] = value

    vitals = {**patient_info, **vital_signs}
    vitals.update({
        'data_source': 'HL7',
        'timestamp': datetime.utcnow().isoformat(),
        'device_type': 'Philips_IntelliVue'
    })
    return vitals

def parse_csv(text):
    lines = [L.strip() for L in text.strip().split('\n') if L.strip()]
    if len(lines) < 2: return None
    
    headers = lines[0].split(',')
    latest_record = lines[-1].split(',')
    
    vitals = {}
    for idx, header in enumerate(headers):
        clean_header = header.strip().replace('"', '').lower()
        val = latest_record[idx].strip().replace('"', '') if idx < len(latest_record) else ''
        
        try:
            num = float(val) if val else 0
        except ValueError:
            num = val
            
        if clean_header in ['patient_id', 'patientid']: vitals['patient_id'] = val
        elif clean_header in ['heart_rate', 'hr', 'ecg']: vitals['heart_rate'] = num
        elif clean_header in ['spo2', 'oxygen_saturation']: vitals['spo2'] = num
        elif clean_header in ['bp_sys', 'systolic']: vitals['bp_systolic'] = num
        elif clean_header in ['bp_dia', 'diastolic']: vitals['bp_diastolic'] = num
        elif clean_header in ['temp', 'temperature']: vitals['temperature'] = num
        elif clean_header in ['resp_rate', 'rr']: vitals['respiration_rate'] = num
        elif clean_header in ['etco2', 'co2']: vitals['etco2'] = num
        elif clean_header in ['room', 'location']: vitals['room_number'] = val

    if 'patient_id' not in vitals:
        vitals['patient_name'] = 'Unknown'
        
    vitals.update({
        'data_source': 'CSV_Export',
        'timestamp': datetime.utcnow().isoformat(),
        'device_type': 'Philips_IntelliVue'
    })
    return vitals

def parse_gateway_json(data):
    if "patients" in data:
        patient = data["patients"][0]
    else:
        patient = data
        
    vitals = {
        'patient_id': patient.get('patientId', patient.get('id', 'UNKNOWN')),
        'patient_name': patient.get('name', patient.get('patientName', 'Unknown')),
        'room_number': patient.get('room', patient.get('location', 'N/A')),
        'heart_rate': patient.get('heartRate', patient.get('hr', 0)),
        'spo2': patient.get('spo2', patient.get('oxygenSaturation', 0)),
        'bp_systolic': patient.get('systolicBP', patient.get('bpSys', 0)),
        'bp_diastolic': patient.get('diastolicBP', patient.get('bpDia', 0)),
        'temperature': patient.get('temperature', patient.get('temp', 0)),
        'respiration_rate': patient.get('respirationRate', patient.get('rr', 0)),
        'etco2': patient.get('etco2', patient.get('co2', 0)),
        'data_source': 'Gateway_API',
        'timestamp': patient.get('timestamp', datetime.utcnow().isoformat()),
        'device_type': 'Philips_IntelliVue',
        'device_id': patient.get('deviceId', data.get('deviceId', 'UNKNOWN'))
    }
    return vitals


async def run_intellivue_agent(task_id: str, message: Message, task_store: dict) -> None:
    start_time = datetime.utcnow()
    task_store[task_id]["status"] = {"state": "working", "timestamp": start_time.isoformat()}
    
    try:
        user_text = ""
        file_content = ""
        is_json = False
        is_hl7 = False
        is_csv = False
        data_obj = None
        
        for part in message.parts:
            if part.type == "text":
                user_text += part.text + "\n"
            elif part.type == "data" and "file_path" in part.data:
                fp = part.data["file_path"]
                if os.path.exists(fp):
                    with open(fp, "r", encoding="utf-8") as f:
                        file_content = f.read()
                        
                    if fp.endswith(".json"): is_json = True
                    elif fp.endswith(".csv"): is_csv = True
                    elif fp.endswith(".txt") or fp.endswith(".hl7"): is_hl7 = True
            elif part.type == "data":
                data_obj = part.data

        # Fallback detection
        if not (is_json or is_hl7 or is_csv):
            if file_content.startswith("MSH|"): is_hl7 = True
            elif "patient_id,heart_rate" in file_content.lower(): is_csv = True
            elif "{" in file_content and "}" in file_content: is_json = True
            else:
                # check user text
                if "MSH|" in user_text:
                    file_content = user_text
                    is_hl7 = True
                elif "{" in user_text:
                    try:
                        data_obj = json.loads(user_text)
                    except: pass
                
        # Parse based on detected format
        vitals = None
        if data_obj and isinstance(data_obj, dict) and ("patients" in data_obj or "deviceId" in data_obj):
            vitals = parse_gateway_json(data_obj)
        elif is_hl7 and file_content:
            vitals = parse_hl7(file_content)
        elif is_csv and file_content:
            vitals = parse_csv(file_content)
        elif file_content:
            try:
                js = json.loads(file_content)
                vitals = parse_gateway_json(js)
            except:
                pass
                
        if not vitals:
            final_text = "No compatible IntelliVue data source found (HL7, CSV, or Gateway JSON). Provide payload to extract vitals."
        else:
            enriched = enrich_vitals(vitals)
            report = f"## 📊 IntelliVue Clinical Report\n\n"
            report += f"**Patient:** {enriched.get('patient_name', 'Unknown')} ({enriched.get('patient_id', 'Unknown')})\n"
            report += f"**Status:** {enriched.get('clinical_status')} | **Alert Level:** {enriched.get('alert_level')}\n"
            if enriched.get('clinical_alerts'):
                report += f"🚨 **Active Alerts:** {', '.join(enriched['clinical_alerts'])}\n"
            
            report += "\n### Vitals\n"
            report += f"- Heart Rate: {enriched.get('heart_rate')} bpm\n"
            report += f"- SpO2: {enriched.get('spo2')}%\n"
            report += f"- Blood Pressure: {enriched.get('bp_systolic')}/{enriched.get('bp_diastolic')} mmHg (MAP: {enriched.get('mean_arterial_pressure', 'N/A')})\n"
            report += f"- Temperature: {enriched.get('temperature_celsius')} °C ({enriched.get('temperature_fahrenheit')} °F)\n"
            report += f"- Respiration Rate: {enriched.get('respiration_rate')} rpm\n"
            
            report += f"\n*Source: {enriched.get('data_source')}* at {enriched.get('processed_at')}"
            
            final_text = report
            
        task_store[task_id]["artifacts"] = [{"name": "intellivue_report", "parts": [{"type": "text", "text": final_text}], "index": 0}]
        task_store[task_id]["status"] = {"state": "completed", "timestamp": datetime.utcnow().isoformat()}

    except Exception as e:
        task_store[task_id]["status"] = {
            "state": "failed",
            "message": f"IntelliVue Error: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }

app = create_agent_app(run_intellivue_agent, AGENT_CARD)

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.getenv("PORT", "8009"))
    uvicorn.run(app, host="0.0.0.0", port=port)
