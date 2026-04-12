import random
from fastapi import FastAPI
from datetime import datetime, timezone

app = FastAPI(title="Philips IntelliVue Simulator")

PATIENTS = [
    {"patient_id": "PT-001", "name": "Aarav Patel", "room": "ICU-1"},
    {"patient_id": "PT-002", "name": "Priya Sharma", "room": "ICU-2"},
    {"patient_id": "PT-003", "name": "Rohan Joshi", "room": "ICU-3"}
]

def generate_vitals():
    # Regular noise with 5% chance of severe anomaly
    is_anomaly = (random.random() < 0.05)
    
    hr = random.randint(60, 90)
    if is_anomaly:
        hr = random.choice([random.randint(30, 48), random.randint(125, 150)])
        
    spo2 = random.randint(95, 100)
    if is_anomaly:
        spo2 = random.randint(80, 89)

    sys_bp = random.randint(110, 130)
    dia_bp = random.randint(70, 85)
    if is_anomaly:
        sys_bp = random.randint(185, 210)
        
    temp = round(random.uniform(36.1, 37.5), 1)
    if is_anomaly:
        temp = round(random.uniform(39.1, 40.5), 1)

    resp = random.randint(12, 18)
    if is_anomaly:
        resp = random.randint(32, 40)

    etco2 = random.randint(35, 45)

    return {
        "heartRate": hr,
        "spo2": spo2,
        "systolicBP": sys_bp,
        "diastolicBP": dia_bp,
        "temperature": temp,
        "respirationRate": resp,
        "etco2": etco2,
    }

@app.get("/patients")
async def get_patients():
    data = []
    for p in PATIENTS:
        vitals = generate_vitals()
        data.append({
            "patientId": p["patient_id"],
            "patientName": p["name"],
            "room": p["room"],
            "deviceId": f"MON-{p['room']}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **vitals
        })
    return {"patients": data}

@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "Philips IntelliVue Patient Simulator",
        "documentation": "/docs",
        "endpoints": {
            "vitals_stream": "/patients"
        }
    }

if __name__ == "__main__":
    import uvicorn
    # Make sure this runs on port 8765 as expected by the pipeline
    uvicorn.run(app, host="0.0.0.0", port=8765)
