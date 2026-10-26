"""Write GeoParquet of the クマ出没情報 of Nagaoka City (FY2014 and FY2015).

One row per record of the UTF-8 CSVs: fiscal_year (2014, 2015), no (No), date_text (出没日、痕跡確認日, as
written, e.g. `平成26年6月27日 目撃`), date (parsed from it), kind (区分), district (地域名), place (場所),
situation (状況), longitude, latitude, classification (分類; it can differ from the word after the date), geometry (WKB Point, WGS84 assumed). The Shift_JIS CSVs are not used; 03_verify.py checks that
they hold the same rows.

    uv run python scripts/02_export_parquet.py [--version 2026-10-26]
"""

import argparse
import json
import sys
from pathlib import Path

import nagaoka as k
import pyarrow as pa
import pyarrow.parquet as pq
from shapely.geometry import Point

ROOT = Path(__file__).parents[1]
TEXT = {"出没日、痕跡確認日": "date_text", "区分": "kind", "地域名": "district", "場所": "place",
        "状況": "situation", "分類": "classification"}  # fmt: skip
SCHEMA = pa.schema(
    [
        ("fiscal_year", pa.int16()), ("no", pa.int32()), ("date_text", pa.string()), ("date", pa.date32()),
        ("kind", pa.string()), ("district", pa.string()), ("place", pa.string()), ("situation", pa.string()),
        ("longitude", pa.float64()), ("latitude", pa.float64()), ("classification", pa.string()),
        ("geometry", pa.binary()),
    ]
)  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=None)
    args = ap.parse_args()
    runs = sorted((ROOT / "data" / "raw").glob("*/MANIFEST.json"))
    raw = runs[-1].parent if args.version is None else ROOT / "data" / "raw" / args.version
    rows, counts = [], {}
    for fy, (u, _) in k.FILES.items():
        src = k.parse_csv((raw / u.rsplit("/", 1)[1]).read_bytes(), "utf-8")
        counts[fy] = len(src)
        for r in src:
            row = {"fiscal_year": fy, "no": int(r["No"]), "date": r["_date"], "longitude": r["_lon"],
                   "latitude": r["_lat"], "geometry": Point(r["_lon"], r["_lat"]).wkb}  # fmt: skip
            row.update({col: (r[c] or None) for c, col in TEXT.items()})
            rows.append(row)
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {"encoding": "WKB", "geometry_types": ["Point"]}}}  # fmt: skip
    t = pa.Table.from_pylist(rows, schema=SCHEMA).replace_schema_metadata(
        {b"geo": json.dumps(geo).encode()}
    )
    out = ROOT / "data" / "parquet"
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(t, out / "sighting.parquet", compression="zstd")
    (out / "columns.json").write_text(
        json.dumps(
            {
                "run": raw.name,
                "rows": len(rows),
                "counts": {str(k_): v for k_, v in counts.items()},
            },
            indent=2,
        )
        + "\n"
    )
    print(len(rows), counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
