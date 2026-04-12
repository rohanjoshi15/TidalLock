# IntelliVue High-Throughput Pipeline

The `intellivue_pipeline/` fundamentally shifts local telemetry traffic off the heavy LLM API loops and into an entirely deterministic, high-throughput native Python computational background daemon. 

## ⚙️ Core Modules (The 6-Step Pipeline)

1. **`poller.py`**: The main executable process (`python -m agents.medical.intellivue_pipeline.poller`). Continually polls incoming JSON targets across an asynchronous Redis state loop. 
2. **`processor.py`**: Executes strict data homogenization against random inbound nested dictionaries normalizing the flat mappings ready for deterministic mathematical evaluations.
3. **`enricher.py`**: Performs vital sign arithmetic. Safely calculates `Mean Arterial Pressure (MAP) = (Systolic + 2*Diastolic)/3` and evaluates arbitrary thresholding rules `(SpO2 < 92%)` to logically cast the patient's state strictly to `NORMAL`, `WARNING`, or `CRITICAL`.
4. **`database.py`**: Handles persistent logging to SQLite (`patient_vitals.db`). Evaluates specific timestamp caching logic strictly to prevent redundant alarm fatiguing algorithms (a 3-minute hard suppress block). 
5. **`alerter.py`**: Ingests `CRITICAL` tag structures dynamically triggering fully formatted asynchronous HTML text alerts over global SMTP dispatch streams without waiting for external API delays.

## 📦 Imported Libraries
- `redis-py` (Poll state streaming caching)
- `httpx` (Telemetry fetching bounds)
- `python-dotenv` (Preloading secure SMTP payloads inside independent daemons)
- `aiosmtplib` (Non-blocking network email transmissions)

## 🔮 Future Scope
- **Kafka Log Queueing:** Replace the basic functional pipeline cascade with a robust Apache Kafka streams engine supporting guaranteed asynchronous dead-letter delivery loops if the local `sqlite` database layer encounters file concurrency locks.
