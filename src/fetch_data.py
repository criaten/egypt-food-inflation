"""Download the raw source data.

Source: World Bank, "A Global Database of Inflation" (Ha, Kose and Ohnsorge).
Page:   https://www.worldbank.org/en/research/brief/inflation-database
File:   Inflation-data.xlsx (monthly headline, food, energy, core CPI index levels)

The file is ~5.5 MB and is not committed to the repository (see .gitignore).
Run this script once before clean_data.py.

    python src/fetch_data.py            # download if missing
    python src/fetch_data.py --force    # re-download and overwrite
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = (
    "https://thedocs.worldbank.org/en/doc/"
    "1ad246272dbbc437c74323719506aa0c-0350012021/original/Inflation-data.xlsx"
)
SOURCE_PAGE = "https://www.worldbank.org/en/research/brief/inflation-database"

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_FILE = RAW_DIR / "inflation-data.xlsx"
META_FILE = RAW_DIR / "source.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(force: bool = False) -> dict:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if RAW_FILE.exists() and not force:
        print(f"Already present: {RAW_FILE} ({RAW_FILE.stat().st_size:,} bytes)")
    else:
        print(f"Downloading {SOURCE_URL}")
        req = urllib.request.Request(
            SOURCE_URL, headers={"User-Agent": "egypt-food-inflation/1.0"}
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = resp.read()
        RAW_FILE.write_bytes(data)
        print(f"Saved {RAW_FILE} ({len(data):,} bytes)")

    meta = {
        "source_url": SOURCE_URL,
        "source_page": SOURCE_PAGE,
        "source_name": "World Bank, A Global Database of Inflation",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file": RAW_FILE.name,
        "bytes": RAW_FILE.stat().st_size,
        "sha256": sha256(RAW_FILE),
    }
    META_FILE.write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=2))
    return meta


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download the source file")
    args = parser.parse_args()
    download(force=args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
