"""Download the クマ出没情報 (FY2014, FY2015) of Nagaoka City from the city's open data page.

Saves the page, the licence page, the terms, and the four CSVs (UTF-8 and Shift_JIS of each fiscal
year) as served, with sha256 and the Last-Modified, in data/raw/<version>/MANIFEST.json. Stops when
the page no longer lists exactly these four files or no longer says CC BY. The version is the UTC
date of the run.

    uv run python scripts/01_download.py [--version 2026-10-26]
"""

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import nagaoka as k

ROOT = Path(__file__).parents[1]
UA = "nagaoka-bear-sighting/0.1 (+https://github.com/yuiseki/nagaoka-bear-sighting)"


def get(url: str) -> tuple[bytes, dict]:
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120
    ) as r:
        return r.read(), {h.lower(): v for h, v in r.headers.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=dt.datetime.now(dt.UTC).strftime("%Y-%m-%d"))
    args = ap.parse_args()
    raw = ROOT / "data" / "raw" / args.version
    raw.mkdir(parents=True, exist_ok=True)
    page, _ = get(k.PAGE_URL)
    text = page.decode("utf-8")
    links = set(re.findall(r'href="\./(file/[^"]+\.csv)"', text))
    want = {f for pair in k.FILES.values() for f in pair}
    if links != want:
        raise SystemExit(f"the page's CSV links changed: {sorted(links ^ want)}")
    if "CC BY" not in text:
        raise SystemExit("the page no longer says CC BY: stopping")
    files = {}
    for name, url in {
        "page.html": k.PAGE_URL,
        "terms.html": k.TERMS_URL,
        "license.html": k.LICENSE_URL,
    }.items():
        time.sleep(1)
        body, h = get(url)
        (raw / name).write_bytes(body)
        files[name] = {"url": url, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    for pair in k.FILES.values():
        for f in pair:
            time.sleep(1)
            body, h = get(k.BASE + f)
            name = f.rsplit("/", 1)[1]
            (raw / name).write_bytes(body)
            files[name] = {"url": k.BASE + f, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                           "last_modified": h.get("last-modified")}  # fmt: skip
            print(name, len(body))
    manifest = {"retrieved": args.version, "page": k.PAGE_URL, "files": files}
    (raw / "MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
