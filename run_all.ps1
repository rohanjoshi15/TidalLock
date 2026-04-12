try {
    $redisPing = redis-cli ping
    if ($redisPing -ne "PONG") { throw "redis fail" }
} catch {
    try {
        $memuraiPing = memurai-cli ping
        if ($memuraiPing -ne "PONG") { throw "memurai fail" }
    } catch {
        Write-Warning "Redis does not appear to be running. Agents may fail to dispatch tasks."
    }
}

.\venv\Scripts\Activate.ps1

$agents = @(
    @{name="Planner"; cmd="uvicorn agents.core.planner.planner_agent:app --host 0.0.0.0 --port 8001"},
    @{name="Document"; cmd="uvicorn agents.core.document.document_agent:app --host 0.0.0.0 --port 8002"},
    @{name="Research"; cmd="uvicorn agents.core.research.research_agent:app --host 0.0.0.0 --port 8003"},
    @{name="Comms"; cmd="uvicorn agents.core.comms.comms_agent:app --host 0.0.0.0 --port 8004"},
    @{name="Data"; cmd="uvicorn agents.core.data.data_agent:app --host 0.0.0.0 --port 8005"},
    @{name="Memory"; cmd="uvicorn agents.core.memory.memory_agent:app --host 0.0.0.0 --port 8006"},
    @{name="Browser"; cmd="uvicorn agents.core.browser.browser_agent:app --host 0.0.0.0 --port 8007"},
    @{name="Scheduler"; cmd="uvicorn agents.core.scheduler.scheduler_agent:app --host 0.0.0.0 --port 8008"},
    @{name="Monitoring"; cmd="uvicorn agents.medical.monitoring_agent.monitoring_agent:app --host 0.0.0.0 --port 8010"},
    @{name="IntelliVue Pipeline"; cmd="python -m agents.medical.intellivue_pipeline.poller"}
)

foreach ($agent in $agents) {
    Write-Host "Starting $($agent.name) Agent..."
    Start-Process powershell -NoExit -ArgumentList "-Command `".\venv\Scripts\Activate.ps1; $($agent.cmd)`""
    Start-Sleep -Seconds 3
}

Write-Host "Starting UI..."
Start-Process powershell -NoExit -ArgumentList "-Command `".\venv\Scripts\Activate.ps1; python app.py`""

Write-Host "All services started! Open UI at http://localhost:7860"
