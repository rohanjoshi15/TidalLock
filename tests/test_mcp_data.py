"""
Tests for MCP Data Tools.
"""
import pytest
from pathlib import Path
import os
import sys
import uuid
import tempfile

sys.path.insert(0, str(Path(__file__).parent.parent))

# Must set these before importing data tools
os.environ["AUDIT_DB_PATH"] = str(Path(tempfile.gettempdir()) / f"test_audit_{uuid.uuid4()}.db")
os.environ["CHROMA_PATH"] = str(Path(tempfile.gettempdir()) / f"test_chroma_{uuid.uuid4()}")

from mcp_servers.mcp_data_tools import (
    _run_sql, _run_python, _log_task, _store_memory, _recall_memory, _redis_set, _redis_get
)

def test_run_sql_creates_table_and_inserts():
    res = _run_sql("INSERT INTO audit_log (task_id, agent, goal, status) VALUES (?, ?, ?, ?)", ["t1", "test", "mygoal", "completed"])
    assert "error" not in res
    assert res.get("affected") == 1

def test_run_sql_select_returns_rows():
    _run_sql("INSERT INTO audit_log (task_id, agent, goal, status) VALUES (?, ?, ?, ?)", ["t2", "test", "selectgoal", "working"])
    res = _run_sql("SELECT * FROM audit_log WHERE task_id=?", ["t2"])
    assert "rows" in res
    assert len(res["rows"]) > 0
    assert res["rows"][0]["goal"] == "selectgoal"

def test_run_python_simple_print():
    res = _run_python("print(42)")
    assert "error" not in res
    assert res["stdout"].strip() == "42"

def test_run_python_pandas():
    code = '''
import pandas as pd
df = pd.DataFrame({'a':[1,2,3]})
print(df['a'].sum())
'''
    res = _run_python(code)
    # Pandas may emit warnings so just check if 6 is in stdout
    assert "error" not in res
    assert "6" in res["stdout"]

def test_run_python_timeout():
    code = "import time; time.sleep(60)"
    res = _run_python(code, timeout_seconds=2)
    assert res.get("timed_out") is True
    assert "error" in res

def test_log_task_writes_record():
    res = _log_task("task_log_1", "planner", "mygoal", "completed")
    assert res.get("logged") is True
    
def test_store_and_recall_memory():
    store_res = _store_memory("Device XYZ needs regular maintenance on the pressure valve.", {"type": "maintenance"})
    assert "error" not in store_res
    assert store_res.get("stored") is True
    
    recall_res = _recall_memory("pressure valve maintenance")
    assert "error" not in recall_res
    assert recall_res.get("count", 0) > 0
    assert recall_res["memories"][0]["similarity"] > 0.4
    
@pytest.mark.skipif(not os.getenv("REDIS_URL"), reason="Redis not running")
def test_redis_set_get():
    # Only test if explicitly configured to connect to standard redis, else could hang
    k = f"test_{uuid.uuid4()}"
    res_set = _redis_set(k, "hello_world")
    assert "error" not in res_set
    
    res_get = _redis_get(k)
    assert res_get["value"] == "hello_world"
