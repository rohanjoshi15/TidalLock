import asyncio
import logging
import httpx
import os
from dotenv import load_dotenv
load_dotenv()

import redis
from agents.medical.intellivue_pipeline.processor import process_patient
from agents.medical.intellivue_pipeline.enricher import enrich_vitals
from agents.medical.intellivue_pipeline.database import write_vitals, init_db
from agents.medical.intellivue_pipeline.alerter import route_alert

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SIMULATOR_URL = os.getenv("EINSTEIN_URL", "http://localhost:8765")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "30"))

try:
    redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)
except Exception as e:
    redis_client = None
    logger.warning(f"Could not connect to Redis: {e}")

async def fetch_patients() -> list[dict]:
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{SIMULATOR_URL}/patients")
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list):
            return data
        return data.get("patients", data.get("data", []))

def push_log(msg: str):
    if redis_client:
        try:
            redis_client.lpush("INTELLIVUE_LOGS", msg)
            redis_client.ltrim("INTELLIVUE_LOGS", 0, 49) # Keep last 50
        except:
            pass

async def run_pipeline(raw_patient: dict):
    try:
        vitals = process_patient(raw_patient)
        if not vitals: return
        vitals = enrich_vitals(vitals)
        write_vitals(vitals)
        await route_alert(vitals)
        log_msg = f"[{vitals['patient_id']}] {vitals['room_number']} stored. Alert={vitals['alert_level']}"
        logger.info(log_msg)
        push_log(log_msg)
    except Exception as e:
        logger.error(f"Pipeline error for patient {raw_patient}: {e}", exc_info=True)
        push_log(f"Error processing {raw_patient.get('patientId', 'Unknown')}: {e}")

async def polling_loop():
    init_db()
    logger.info(f"IntelliVue Poller Started. Waiting for UI connection...")
    
    while True:
        try:
            # Check Redis State
            connected = False
            if redis_client:
                state = redis_client.get("INTELLIVUE_CONNECTED")
                connected = (state == "True")
            
            if connected:
                try:
                    patients = await fetch_patients()
                    await asyncio.gather(*[run_pipeline(p) for p in patients])
                except httpx.ConnectError:
                    logger.warning(f"Connected in UI, but Simulator offline at {SIMULATOR_URL}")
            else:
                pass # Sleeping because UI state is disconnected. Database space secured!
                
        except Exception as e:
            logger.error(f"Polling error: {e}")
            
        await asyncio.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    asyncio.run(polling_loop())
