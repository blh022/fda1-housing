"""Download the BLS QCEW 2025 annual-average industry slice for NAICS 52 into data_raw as sent.

Address pattern from the BLS page "QCEW Open Data Access: CSV Data Slices"
(/data/api/<year>/<quarter>/industry/<code>.csv), with "a" as the quarter for
annual averages. The request uses a plain client name. If Python rejects the
server's certificate, Windows' curl.exe is used instead, with certificate
checking on. Row count = records minus the header line.
"""
import csv
import io
import os
import ssl
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rawlib  # noqa: E402

URL = "https://data.bls.gov/cew/data/api/2025/a/industry/52.csv"
CLIENT = "data-download-script"

pulled_at = datetime.now().astimezone()
rawlib.RAW.mkdir(exist_ok=True)
path = rawlib.RAW / f"bls_qcew_2025_annual_naics52_{pulled_at:%Y-%m-%d}.csv"
if path.exists():
    sys.exit(f"{path.name} already exists; raw files are never overwritten")

try:
    with urlopen(Request(URL, headers={"User-Agent": CLIENT}), timeout=180) as response:
        path.write_bytes(response.read())
    method = "python"
except URLError as error:
    if not isinstance(error.reason, ssl.SSLCertVerificationError):
        raise
    subprocess.run(
        [str(Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"), "-sS", "-L", "--fail",
         "--max-time", "180", "-A", CLIENT, "-o", str(path), URL],
        check=True,
    )
    method = "windows curl (python rejected the certificate)"

text = path.read_bytes().decode("utf-8", errors="replace")
rows = sum(1 for _ in csv.reader(io.StringIO(text, newline=""))) - 1
rawlib.record(path, URL, pulled_at, rows)
print(path.name, path.stat().st_size, rawlib.sha256(path), rows, method)
print(text.splitlines()[0])
