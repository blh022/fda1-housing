"""Shared helpers for the project rules: save raw files as sent, keep the manifest."""

import csv
import hashlib
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"
OUT = ROOT / "output"
MANIFEST = RAW / "manifest.csv"
FIELDS = ["file_name", "url", "pulled_at", "size_bytes", "sha256", "row_count"]

# Some servers (Freddie Mac) answer only requests that look like a browser.
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/140.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


def download(url, stem, ext, browser=False, params=None):
    """Save the response body byte for byte as data_raw/<stem>_<date>[_n].<ext>."""
    # urllib rather than requests: FRED never answers requests' connections
    # (read timeout) but answers urllib and curl in under a second. FRED also
    # stalls a full Chrome User-Agent from a non-browser client, so browser=True
    # is only for servers that demand it (Freddie Mac).
    pulled_at = datetime.now().astimezone()
    headers = BROWSER_HEADERS if browser else {"User-Agent": "fda1-housing student project"}
    if params:
        url = f"{url}{'&' if '?' in url else '?'}{urlencode(params)}"
    with urlopen(Request(url, headers=headers), timeout=180) as resp:  # raises on 4xx/5xx
        body = resp.read()
        final_url = resp.geturl()

    RAW.mkdir(exist_ok=True)
    base = f"{stem}_{pulled_at:%Y-%m-%d}"
    path = RAW / f"{base}.{ext}"
    n = 2
    while path.exists():  # never overwrite an earlier pull from the same day
        path = RAW / f"{base}_{n}.{ext}"
        n += 1
    path.write_bytes(body)
    return path, final_url, pulled_at


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(path, url, pulled_at, row_count):
    """Append one manifest row for a saved raw file."""
    path = Path(path)
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "file_name": path.name,
            "url": url,
            "pulled_at": pulled_at.isoformat(timespec="seconds"),
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
            "row_count": row_count,
        })


def describe(df):
    """Rows, columns, and one line per column: name, plain type, example value."""
    import pandas as pd

    def plain(s):
        if pd.api.types.is_bool_dtype(s):
            return "true/false"
        if pd.api.types.is_integer_dtype(s):
            return "whole number"
        if pd.api.types.is_float_dtype(s):
            nonnull = s.dropna()
            if len(nonnull) and (nonnull == nonnull.round()).all():
                blanks = ", has blanks" if s.isna().any() else ""
                return f"whole number (stored as decimal{blanks})"
            return "decimal"
        if pd.api.types.is_datetime64_any_dtype(s):
            return "date"
        return "text"

    print(f"{len(df):,} rows x {df.shape[1]:,} columns")
    for c in df.columns:
        ex = df[c].dropna()
        print(f"  {c} | {plain(df[c])} | {ex.iloc[0] if len(ex) else '(all blank)'}")
