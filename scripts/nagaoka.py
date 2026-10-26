"""Shared helpers: the クマ出没情報 of Nagaoka City (the city's open data page) and how to read the CSVs."""

import csv
import datetime as dt
import io
import re

BASE = "https://www.city.nagaoka.niigata.jp/shisei/cate10/bousai/"
PAGE_URL = BASE + "03.html"
TERMS_URL = "https://www.city.nagaoka.niigata.jp/shisei/cate10/riyou_kiyaku.html"
LICENSE_URL = "https://www.city.nagaoka.niigata.jp/shisei/cate10/index.html"
# fiscal year -> (UTF-8 file, Shift_JIS file); the page offers each fiscal year in both encodings
FILES = {2014: ("file/03-01u.csv", "file/03-01s.csv"), 2015: ("file/03-02u.csv", "file/03-02s.csv")}
COLUMNS = ["No", "出没日、痕跡確認日", "区分", "地域名", "場所", "状況", "経度", "緯度", "分類"]
BBOX = (138.5, 37.0, 139.3, 37.7)  # lon min, lat min, lon max, lat max: Nagaoka with a margin
_ERA = {"平成": 1988, "令和": 2018}
_DATE = re.compile(r"^(平成|令和)(\d+|元)年(\d+)月(\d+)日\s*(\S*)$")


def parse_date(s: str) -> tuple[dt.date, str]:
    """`平成26年6月27日 目撃` -> (date, the word after it)."""
    m = _DATE.match(s.strip())
    if m is None:
        raise ValueError(f"unknown date {s!r}")
    year = _ERA[m.group(1)] + (1 if m.group(2) == "元" else int(m.group(2)))
    return dt.date(year, int(m.group(3)), int(m.group(4))), m.group(5)


def parse_csv(data: bytes, encoding: str) -> list[dict]:
    """The rows as dicts of the source's columns (strings), with `_date`, `_kind` (the word after the date), `_lat`, `_lon` added."""
    text = data.decode(encoding)
    if text.startswith("﻿"):
        text = text[1:]
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    if not rows or list(rows[0]) != COLUMNS:
        raise ValueError(f"unexpected header {list(rows[0]) if rows else None}")
    for i, r in enumerate(rows):
        if None in r or None in r.values():
            raise ValueError(f"row {i}: ragged")
        r["_date"], r["_kind"] = parse_date(r["出没日、痕跡確認日"])
        r["_lat"], r["_lon"] = float(r["緯度"]), float(r["経度"])
        if not (BBOX[0] <= r["_lon"] <= BBOX[2] and BBOX[1] <= r["_lat"] <= BBOX[3]):
            raise ValueError(f"row {i}: point outside Nagaoka ({r['_lat']}, {r['_lon']})")
    return rows
