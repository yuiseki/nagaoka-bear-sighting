# nagaoka-bear-sighting

Reproducible collection of the クマ出没情報 (bear incidents, FY2014 and FY2015) of Nagaoka City from the
city's open data page. The dataset card is generated into `data/README.md` (not tracked; the data is
published at https://huggingface.co/datasets/yuiseki/nagaoka-bear-sighting).

```
uv run python scripts/01_download.py      # the page, the terms and the four CSVs (data/raw/<date>)
uv run python scripts/02_export_parquet.py
uv run python scripts/03_verify.py        # Parquet vs the CSVs; the Shift_JIS files vs the UTF-8 ones
uv run python scripts/04_card.py
uv run python src/publish.py [--push]     # dry run by default
```

Code: MIT. Data: CC BY 4.0, see the card.
