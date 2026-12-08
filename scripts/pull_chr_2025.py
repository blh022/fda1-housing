"""Download the County Health Rankings 2025 national data workbook into data_raw as sent, and add it to the manifest.

Link taken from the publisher's Data & Documentation page:
https://www.countyhealthrankings.org/health-data/methodology-and-sources/data-documentation
If Python rejects the server's certificate, Windows' curl.exe is used instead,
with certificate checking on. Row count = rows in the "Select Measure Data"
sheet, its two header rows included.
"""
import os
import ssl
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import URLError

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rawlib  # noqa: E402

URL = ("https://www.countyhealthrankings.org/sites/default/files/media/document/"
       "2025%20County%20Health%20Rankings%20Data%20-%20v4.xlsx")
STEM = "chr_2025_county_health_rankings_data_v4"

if any(rawlib.RAW.glob(f"{STEM}_{datetime.now():%Y-%m-%d}*.xlsx")):
    sys.exit("already pulled today; raw files are never overwritten")
try:
    path, _, pulled_at = rawlib.download(URL, STEM, "xlsx", browser=True)
    method = "python"
except URLError as e:
    if not isinstance(e.reason, ssl.SSLCertVerificationError):
        raise
    pulled_at = datetime.now().astimezone()
    rawlib.RAW.mkdir(exist_ok=True)
    path = rawlib.RAW / f"{STEM}_{pulled_at:%Y-%m-%d}.xlsx"
    subprocess.run(
        [str(Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"), "-sS", "-L", "--fail",
         "--max-time", "300", "-A", rawlib.BROWSER_HEADERS["User-Agent"], "-o", str(path), URL],
        check=True,
    )
    method = "windows curl (python rejected the certificate)"

book = openpyxl.load_workbook(path, read_only=True)
rows = book["Select Measure Data"].max_row  # the first sheet is only an introduction
rawlib.record(path, URL, pulled_at, rows)
print(path.name, path.stat().st_size, rawlib.sha256(path), rows, method)
print("sheets:", book.sheetnames)
