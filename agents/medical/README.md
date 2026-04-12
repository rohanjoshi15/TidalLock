# Medical Logistics Branch

The `medical/` directory serves as the tightly integrated intelligence wing responsible for parsing, querying, and routing raw, high-throughput healthcare telemetry logic into the TidalLock cognitive execution ring. 

It intentionally isolates deterministic clinical boundaries (math/equations) from probabilistic LLM operations (semantic evaluations) to strictly prevent medical hallucination events. 

## 🗺️ Subsystem Architecture

* **[`intellivue_simulator/`](intellivue_simulator/README.md)**: Physical-layer abstraction representing the physical bedside monitors pushing simulated `HL7`/JSON data over local networks.
* **[`intellivue_pipeline/`](intellivue_pipeline/README.md)**: The strict, deterministic translation daemon. Continually pulls from simulators, computes exact mathematical status flags (Mean Arterial Pressure math constraints), logs to database, and triggers asynchronous SMTP alerts without relying on any heavy AI/LLM token cost interactions. 
* **[`monitoring_agent/`](monitoring_agent/README.md)**: The standard TidalLock API worker. Functions directly on top of the established `intellivue_pipeline` telemetry tables leveraging highly restrictive subset abstractions inside its core MCP tooling block (`intellivue_mcp_server.py`) to process user questions securely.

## 🔮 Future Scope
- **FHIR Interoperability:** Extend the backend data structures out of specific Philips IntelliVue API wrappers directly into global HL7 FHIR (v4.0) compliant `Observation` models ensuring simple integration across disparate Epic/Cerner enterprise implementations.
