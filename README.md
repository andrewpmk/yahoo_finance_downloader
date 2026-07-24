# Month-End Close Downloader

`download_month_end_close.py` downloads daily history from Yahoo Finance with `yfinance`, keeps the last trading day in each month, and writes a two-column CSV with `Date,Close`.

## Usage

Bare Yahoo-style ticker:

```bash
python download_month_end_close.py VTI
```

Ticker with an explicit exchange:

```bash
python download_month_end_close.py VAB --exchange XTSE
python download_month_end_close.py XTSE:VAB
```

Optional date range and output path:

```bash
python download_month_end_close.py XTSE:ZUAG.F --start 2024-01-01 --end 2024-12-31 --output zuag-f_month_end_close.csv
```

## Exchange Mapping

- `ARCX`, `BATS`, `XNYS`, `XNAS`: use the bare symbol with Yahoo Finance.
- `XTSE`: convert to Yahoo's Toronto suffix format, for example `VAB` -> `VAB.TO` and `ZUAG.F` -> `ZUAG-F.TO`.

## Known Limits

- Some non-listed products are not available on Yahoo Finance. In this repo's current test set, `TDB8150` and `TDB8152` did not resolve through Yahoo Finance.