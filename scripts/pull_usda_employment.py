"""Download the USDA ERS county unemployment and employment file into data_raw as sent, and add it to the manifest.

Same URL as the 2026-11-11 pull. Uses Windows' curl.exe, which checks the
server's certificate against the Windows trust store (Python's own check
rejected the certificate chain on this computer on 2026-12-08). Row count
follows the earlier manifest rows: xlsx = rows in the first sheet, title rows
included.
"""
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rawlib  # noqa: E402

URL = "https://ers.usda.gov/sites/default/files/_laserfiche/DataFiles/48747/Unemployment2023.xlsx"
CURL = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"

pulled_at = datetime.now().astimezone()
path = rawlib.RAW / f"usda_ers_unemployment2023_{pulled_at:%Y-%m-%d}.xlsx"
if path.exists():
    sys.exit(f"{path.name} already exists; raw files are never overwritten")
rawlib.RAW.mkdir(exist_ok=True)
subprocess.run(
    [str(CURL), "-sS", "-L", "--fail", "--max-time", "180",
     "-A", rawlib.BROWSER_HEADERS["User-Agent"], "-o", str(path), URL],
    check=True,
)
rows = openpyxl.load_workbook(path, read_only=True).worksheets[0].max_row
rawlib.record(path, URL, pulled_at, rows)
print(path.name, path.stat().st_size, rawlib.sha256(path), rows)
