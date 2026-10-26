"""Write data/README.md (the dataset card), data/LICENSE and data/provenance.yaml.

uv run python scripts/04_card.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

import nagaoka as k
import pyarrow.parquet as pq

ROOT = Path(__file__).parents[1]
REPO = "nagaoka-bear-sighting"

CARD = """---
license: cc-by-4.0
license_name: cc-by-4.0
license_link: https://creativecommons.org/licenses/by/4.0/legalcode.ja
language:
- ja
tags:
- japan
- niigata
- nagaoka
- bear
- wildlife
- geospatial
size_categories:
- n<1K
pretty_name: Bear incidents of Nagaoka City (クマ出没情報, FY2014 and FY2015)
---

# {repo}

The bear (クマ) sighting and trace records of Nagaoka City, Niigata, for FY2014 and FY2015
(平成26・27年度; {first} to {last}), which the city's crisis management and disaster prevention
division published on its open data page: {rows:,} records. As GeoParquet. **Old and small**: the
page's own metadata gives 平成28年6月10日 as the last update of the data, and the city has not added
later years to this page.

## Source

- Page: <{page}> (長岡市オープンデータ, クマ出没情報, 公表者 長岡市, 所管部署 危機管理防災本部), data
  format CSV, licence 「CC BY（表示）」; the page's own text says 「最終更新日　2026年4月1日」 for the
  page. The city's terms, 長岡市オープンデータ利用規約 (<{terms}>, last updated 2026年4月1日),
  say that the contents are licensed under the Creative Commons Attribution 4.0 International
  licence unless a special rule applies, and that third parties' rights are the user's to check.
- Files: four CSVs as served: the UTF-8 file and the Shift_JIS file of each fiscal year, kept
  unchanged under `raw/{run}/` with their sha256 in `MANIFEST.json`, with the three pages as served
  (`page.html`, `terms.html`, `license.html`). Fetched {fetched}. The Parquet is made from the UTF-8
  files; the Shift_JIS files were checked to hold the same rows.

## Files

| Path | Content |
|---|---|
| `parquet/sighting.parquet` | all {rows:,} records |
| `parquet/columns.json` | the counts |
| `raw/{run}/` | the CSVs and the three pages as served |

## Columns

| Column | Source column | Content |
|---|---|---|
| `fiscal_year` | | 2014 (file `03-01`) or 2015 (file `03-02`) |
| `no` | No | integer; numbering within the file |
| `date_text`, `date` | 出没日、痕跡確認日 | the text, e.g. `平成26年6月27日 目撃`, and the date parsed from it (Heisei year + 1988) |
| `kind` | 区分 | {kinds} |
| `district` | 地域名 | {districts} |
| `place`, `situation` | 場所, 状況 | free text |
| `longitude`, `latitude` | 経度, 緯度 | numbers |
| `classification` | 分類 | 目撃 or 痕跡 |
| `geometry` | | the point as WKB (longitude, latitude), WGS84 assumed |

## What was changed

- Column names and types: the date is parsed from the date text (the text is kept); the numbers are
  typed. Nothing else was changed (the Parquet was checked against the CSV with a second CSV reader,
  every row and column; the Shift_JIS file equals the UTF-8 file). Nothing was removed, merged or
  corrected.
- The source states no datum; WGS84 is assumed. All points fall near Nagaoka (checked).

## Counts

| Fiscal year | Records | From | To |
|---|---|---|---|
{count_rows}

## Known issues

- Two fiscal years only (FY2014, FY2015), published in 2016; nothing newer.
- The word after the date in `date_text` (目撃 or 痕跡) differs from `classification` in {mismatch} row(s); both
  are kept as the source has them. `kind` has the value 「{odd_kind}」 with a trailing space in {odd_n} row(s), and the value `◆目撃`.
- The records are reports; one animal can be reported more than once, and the numbers of the
  `No` column restart in each file.

## Licence

The page marks the data CC BY, and the city's terms license the contents under the Creative Commons
Attribution 4.0 International licence. This dataset is offered under CC BY 4.0. The terms ask for the
credit in the form 「コンテンツのタイトル」、長岡市、クリエイティブ・コモンズ・ライセンス表示4.0国際, and,
when the contents are modified, a notice that the work uses a modified work:

> この「データセット」は、以下の著作物を改変して利用しています。
> 「クマ出没情報」、長岡市、クリエイティブ・コモンズ・ライセンス表示4.0国際（https://creativecommons.org/licenses/by/4.0/legalcode.ja）
"""


def main() -> int:
    run = sorted((ROOT / "data" / "raw").glob("*/MANIFEST.json"))[-1].parent
    cols = json.loads((ROOT / "data/parquet/columns.json").read_text())
    assert cols["run"] == run.name
    d = pq.read_table(ROOT / "data/parquet/sighting.parquet").drop(["geometry"]).to_pydict()
    rows = cols["rows"]
    fy = Counter(d["fiscal_year"])
    count_rows = "\n".join(
        f"| {y} | {fy[y]:,} | {min(x for x, f in zip(d['date'], d['fiscal_year'], strict=True) if f == y)} "
        f"| {max(x for x, f in zip(d['date'], d['fiscal_year'], strict=True) if f == y)} |"
        for y in sorted(fy)
    )
    kinds = Counter(d["kind"])
    odd = [v for v in kinds if v != v.strip()]
    mism = sum(
        1
        for dt_, c in zip(d["date_text"], d["classification"], strict=True)
        if k.parse_date(dt_)[1] != c
    )
    card = CARD.format(
        repo=REPO, rows=rows, page=k.PAGE_URL, terms=k.TERMS_URL, run=run.name, fetched=run.name,
        first=min(d["date"]), last=max(d["date"]), count_rows=count_rows,
        kinds=", ".join(f"`{v}` {c:,}" for v, c in kinds.most_common()),
        districts=", ".join(f"{v} {c:,}" for v, c in Counter(d["district"]).most_common()),
        mismatch=mism, odd_kind=odd[0] if odd else "", odd_n=sum(kinds[v] for v in odd),
    )  # fmt: skip
    data = ROOT / "data"
    (data / "README.md").write_text(card, encoding="utf-8")
    (data / "LICENSE").write_text(
        "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/legalcode)\n\n"
        "The records are from 長岡市 クマ出没情報, published as open data by Nagaoka City under the\n"
        f"Creative Commons Attribution 4.0 International licence ({k.TERMS_URL}), processed as described in README.md.\n"
        "Credit: この「データセット」は、以下の著作物を改変して利用しています。\n"
        "「クマ出没情報」、長岡市、クリエイティブ・コモンズ・ライセンス表示4.0国際\n"
        "（https://creativecommons.org/licenses/by/4.0/legalcode.ja）\n",
        encoding="utf-8",
    )
    (data / "provenance.yaml").write_text(
        f"source: 長岡市 クマ出没情報 (FY2014, FY2015)\nurl: {k.PAGE_URL}\nterms: {k.TERMS_URL}\n"
        f"license: CC BY 4.0 (the city's terms)\nrun: {run.name}\nretrieved: {run.name}\nrows: {rows}\n",
        encoding="utf-8",
    )
    print("wrote data/README.md, LICENSE, provenance.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
