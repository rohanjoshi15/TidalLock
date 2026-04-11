"""
Tests for MCP File Tools.
"""
import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys

# Ensure imports work from parent dir
sys.path.insert(0, str(Path(__file__).parent.parent))

from generate_samples import generate_pdf, generate_excel
from mcp_servers.mcp_file_tools import (
    _read_pdf, _read_excel, _write_excel, _write_word, _convert_to_markdown
)

@pytest.fixture(scope="session")
def sample_files(tmp_path_factory):
    d = tmp_path_factory.mktemp("sample_files")
    pdf_path = d / "test.pdf"
    excel_path = d / "test.xlsx"
    generate_pdf(pdf_path)
    generate_excel(excel_path)
    return {"pdf": str(pdf_path), "excel": str(excel_path)}

def test_read_pdf_returns_text(sample_files):
    res = _read_pdf(sample_files["pdf"])
    assert "text" in res
    assert isinstance(res["text"], str)
    assert len(res["text"]) > 0
    assert "UC3 Sample Report" in res["text"]

def test_read_pdf_returns_page_count(sample_files):
    res = _read_pdf(sample_files["pdf"])
    assert "pages" in res
    assert res["pages"] >= 1

def test_read_excel_returns_rows(sample_files):
    res = _read_excel(sample_files["excel"], "Employees")
    assert "rows" in res
    assert isinstance(res["rows"], list)
    assert len(res["rows"]) > 0

def test_read_excel_headers_correct(sample_files):
    res = _read_excel(sample_files["excel"], "Employees")
    assert "headers" in res
    assert res["headers"] == ["Name", "Department", "Score", "Status"]

def test_write_excel_creates_file(tmp_path):
    path = tmp_path / "out.xlsx"
    data = [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
    res = _write_excel(data, str(path), "Sheet1")
    assert res.get("written") is True
    assert path.exists()
    assert res["rows"] == 2

def test_write_word_creates_file(tmp_path):
    path = tmp_path / "out.docx"
    res = _write_word("Hello Word\nThis is a test.", str(path), "My Title")
    assert res.get("written") is True
    assert path.exists()
    assert path.stat().st_size > 0

def test_convert_pdf_to_markdown(sample_files):
    res = _convert_to_markdown(sample_files["pdf"])
    assert "markdown" in res
    assert len(res["markdown"]) > 0

def test_read_nonexistent_file_returns_error():
    res = _read_pdf("/tmp/does_not_exist_xyz.pdf")
    assert "error" in res
