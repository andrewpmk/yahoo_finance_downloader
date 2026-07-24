# Changelog

## [Unreleased]

### Added

- `--mode batch` to download a single date's close (default today) for multiple tickers from `--tickers` (comma separated) or `--tickers-file`, writing one combined `Ticker,Date,Close` CSV.

## [0.0.1] - 2026-07-01

### Added

- `download_trading_closes.py` to download daily history from Yahoo Finance via `yfinance`, keep the last trading day in each month, and write a two-column `Date,Close` CSV.
- Support for bare Yahoo-style tickers and tickers with an explicit exchange (e.g. `XTSE`), including Toronto suffix mapping (`VAB` -> `VAB.TO`, `ZUAG.F` -> `ZUAG-F.TO`).
- Optional `--start`, `--end`, and `--output` arguments for custom date ranges and output paths.
