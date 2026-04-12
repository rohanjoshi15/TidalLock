# Standalone IntelliVue Gateway Simulator

This is a totally decoupled, standalone FastAPI application that mathematically simulates telemetry produced by a Philips IntelliVue Patient Monitoring device.

It exists to transparently replace the translation layer previously offered by the **Einstein Gateway** over proprietary hardware UDP. It perfectly mocks Einstein's HTTP JSON schema.

## Run Anywhere
Because it strictly communicates using normal HTTP requests on Port `8765`, **you can safely move this entire folder to anywhere on your computer.** The main `TidalLock-MCP-A2A-Agents` application will securely reach out locally to pull its telemetry matrix.

## Setup

1. (Optional) Create a standalone python virtual environment:
   `python -m venv venv`
   `source venv/bin/activate`

2. Install the micro-dependencies:
   `pip install -r requirements.txt`

3. Start the simulated telemetry loop:
   `uvicorn app:app --port 8765`

*Your simulated Intellivue devices are now live!*
