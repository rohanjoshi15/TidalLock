# TidalLock Agent & Tool Test Protocol

This document provides a rigorous manual testing suite to verify every agent and tool in the TidalLock platform. Use these prompts in the **Tasks** terminal.

## 1. Document Agent & File Tools
Testing PDF, Word, Excel, CSV, and OCR extraction.

### [PDF] Regulatory Framework
- **Prompt**: "Read `test_docs/regulatory_framework.pdf`. What is the primary risk factor mentioned in Section 1, and what is the status of CTRL-003 in the compliance table?"
- **Expected**: Mentions mechanical failure/software bugs/UI errors. Identifies CTRL-003 as "Active".

### [Word] Standard Operating Procedures
- **Prompt**: "Examine the SOP in `test_docs/standard_operating_procedures.docx`. List the steps for ventilator calibration and the tidal volume tolerance."
- **Expected**: Lists Step 1 (Pressure Check) and Step 2 (Sensor Sync). Identifies tolerance as "+/- 5%".

### [Excel] Inventory & Metadata
- **Prompt**: "Analyze `test_docs/inventory_master.xlsx`. Which devices are manufactured by 'BioHeart Inc.' and what is the support level for 'AeroMed' on the second sheet?"
- **Expected**: Lists PaceMaster Pro and PaceMaster Lite. Identifies AeroMed support as "Tier 2".

### [CSV] Telemetry Analysis
- **Prompt**: "Open the CSV file located at `test_docs/telemetry_snapshot.csv`. Use Python to calculate the average HeartRate and RespRate across all 10 rows."
- **Expected**: Correct mathematical average calculation (HeartRate ~76.5, RespRate ~20.5).

### [OCR] Scanned Alert
- **Prompt**: "Perform OCR on the image `test_docs/scanned_alert.png`. What is the exact text written for 'VENTILATOR PRESSURE'?"
- **Expected**: "VENTILATOR PRESSURE: 48 PSI".

---

## 2. Research Agent
Testing external intelligence retrieval.

- **Prompt**: "Research the latest FDA safety alerts for surgical robotic systems from 2024. Compare these with the risks listed in the file `test_docs/regulatory_framework.pdf`."
- **Expected**: Real-time search results (via Tavily/MAUDE) synthesized with the local mock PDF content.

---

## 3. Data Agent (SQL)
Testing database interaction.

- **Prompt**: "Query the internal audit database to show the last 5 tasks where the agent name is 'planner'. Format the result as a clean table."
- **Expected**: A table showing recent task history from `db/audit.db`.

---

## 4. Scheduler Agent
Testing recurring task orchestration.

- **Prompt**: "Schedule a recurring task called 'daily_pulse_check' that runs every 60 seconds. It should research 'latest AI healthcare news' and save the result to a new Word file."
- **Expected**: Success message with Job ID. Run "List all active jobs" afterwards to verify.

---

## 5. Memory Agent
Testing long-term context retention.

- **Prompt**: "The master override code for the TidalLock system is 'VANGUARD-77'. Save this fact into my long-term memory."
- **Follow-up**: "What is my master override code?"
- **Expected**: Successful retrieval of "VANGUARD-77" from ChromaDB.

---

## 6. Complex Orchestration (Planner)
Testing multi-agent collaboration.

- **Prompt**: "Read the device inventory in `test_docs/inventory_master.xlsx`. For any device that requires service, research the manufacturer's contact details online and draft a formal support request email for each."
- **Expected**: 
  1. **Document Agent** finds devices needing service.
  2. **Research Agent** finds manufacturer emails.
  3. **Comms Agent** (or Planner) drafts the email bodies.

---

## 🚀 Phase 4: Extraordinary Domain Orchestration
*Advanced scenarios for panellists to demonstrate industrial-grade clinical reasoning.*

### [Autonomous Audit] Compliance vs. Live Reality
- **Prompt**: "Read the ventilator SOP in `test_docs/standard_operating_procedures.docx` to find the exact pressure tolerances. Then, check the live vitals for all patients in the ICU. If any patient's respiration or EtCO2 exceeds the SOP limits, trigger a Nurse Alert and log the compliance deviation in the Audit DB."
- **Focus**: Demonstrates **Document Agent + Monitoring Agent + Data Agent** cross-referencing.

### [Predictive Insight] History + Research
- **Prompt**: "Identify which patient has shown the most 'CRITICAL' alerts in the last 2 hours. Retrieve their full vital history, research potential complications for these specific anomalies on PubMed, and synthesize a diagnostic briefing for the attending physician."
- **Focus**: Demonstrates **Deep Monitoring History + Research Agent (Tavily/PubMed)** reasoning.

### [Regulatory Mapping] Vitals vs. FDA Guidelines
- **Prompt**: "Analyze the live ICU ward status using the Monitoring Agent. Map the current patient risks to the FDA risk factors listed in `test_docs/regulatory_framework.pdf`. Generate a Word document report that evaluates our current ward safety posture based on real-time data versus regulatory requirements."
- **Focus**: Demonstrates **Real-time Telemetry + Regulatory PDF Synthesis + Word Generation**.

### [Long-term Memory] Memory + Excel + Comms
- **Prompt**: "Based on our hospital's policy (previously saved in memory), evaluate if the current vitals of PT-001 require a long-term care transfer. If yes, search for the manufacturer's support contact in `test_docs/inventory_master.xlsx` and draft a formal transfer request email."
- **Focus**: Demonstrates **Memory Agent + Monitoring + Excel + Comms** orchestration.
