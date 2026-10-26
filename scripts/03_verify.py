"""Check the Parquet against the CSVs as served, with pyarrow's CSV reader (all columns as strings).

Every row: each text column equals the CSV's (empty is null), `no`, the coordinates, the point and the
date equal the CSV's. Also: the Shift_JIS CSV of each fiscal year, decoded, has exactly the rows of
the UTF-8 one; the sha256 of each CSV equals the manifest's; the rows are the CSVs in order.

    uv run python scripts/03_verify.py
"""

import hashlib
import importlib
import json
import sys
from pathlib import Path

import nagaoka as k
import pyarrow.csv as pacsv
import pyarrow.parquet as pq
from shapely import from_wkb

ROOT = Path(__file__).parents[1]


def read(path: Path, enc: str) -> dict:
    return pacsv.read_csv(
        path,
        read_options=pacsv.ReadOptions(encoding=enc),
        convert_options=pacsv.ConvertOptions(
            column_types={c: "string" for c in k.COLUMNS}, strings_can_be_null=False
        ),
    ).to_pydict()


def main() -> int:
    exp = importlib.import_module("02_export_parquet")
    run = sorted((ROOT / "data" / "raw").glob("*/MANIFEST.json"))[-1].parent
    manifest = json.loads((run / "MANIFEST.json").read_text())
    d = pq.read_table(ROOT / "data" / "parquet" / "sighting.parquet").to_pydict()
    pos = 0
    for fy, (u, s) in k.FILES.items():
        for f in (u, s):
            name = f.rsplit("/", 1)[1]
            assert (
                hashlib.sha256((run / name).read_bytes()).hexdigest()
                == manifest["files"][name]["sha256"]
            ), name
        src = read(run / u.rsplit("/", 1)[1], "utf8")
        assert src == read(run / s.rsplit("/", 1)[1], "cp932"), (
            f"the Shift_JIS file of {fy} differs from the UTF-8 one"
        )
        n = len(src["No"])
        for i in range(n):
            j = pos + i
            assert d["fiscal_year"][j] == fy and d["no"][j] == int(src["No"][i]), j
            for c, col in exp.TEXT.items():
                assert d[col][j] == (src[c][i] or None), (fy, i, c)
            assert d["date"][j] == k.parse_date(src["出没日、痕跡確認日"][i])[0], j
            assert d["latitude"][j] == float(src["緯度"][i]) and d["longitude"][j] == float(
                src["経度"][i]
            ), j
            g = from_wkb(d["geometry"][j])
            assert (g.x, g.y) == (d["longitude"][j], d["latitude"][j]), j
        pos += n
        print(f"{fy}: {n} rows equal the CSV (and the Shift_JIS file)")
    assert pos == len(d["no"])
    print(f"OK: {pos} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
