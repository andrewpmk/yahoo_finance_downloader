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

Multiple tickers for a single date (defaults to today, writes one combined CSV with `Ticker,Date,Close`):

```bash
python download_trading_closes.py --mode batch --tickers "VTI,SCHD,XTSE:VAB"
python download_trading_closes.py --mode batch --tickers-file tickers.txt --date 2024-06-28
```

`--tickers-file` takes one ticker (or comma separated tickers) per line; blank lines and `#` comments are ignored. If a ticker fails to download, a warning is printed and the rest of the batch continues.

## Exchange Mapping

- `ARCX`, `BATS`, `XNYS`, `XNAS`: use the bare symbol with Yahoo Finance.
- `XTSE`: convert to Yahoo's Toronto suffix format, for example `VAB` -> `VAB.TO` and `ZUAG.F` -> `ZUAG-F.TO`.

## Known Limits

- Some non-listed products are not available on Yahoo Finance. In this repo's current test set, `TDB8150` and `TDB8152` did not resolve through Yahoo Finance.