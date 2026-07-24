#!/usr/bin/env python3
"""Download trading-day close prices for a ticker and save them as CSV.

Modes supported:
  - month-end: last trading day of each month
  - all: every trading day
  - date: only a specific day (use --date YYYY-MM-DD or --date most_recent)
  - batch: a single date's close for multiple tickers (use --tickers or --tickers-file)
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

# Mapping of market identifier codes to the Yahoo Finance suffix to append
EXCHANGE_TO_SUFFIX: dict[str, str] = {
    "ARCX": "",
    "BATS": "",
    "XNYS": "",
    "XNAS": "",
    "NYSE": "",
    "XTSE": ".TO",
    "TSX": ".TO",
    "TSE": ".TO",
    "LON": ".L",
    "ASX": ".AX",
    "FRA": ".DE",
    "ETR": ".DE",
    "XETR": ".DE",
    "PAR": ".PA",
    "XPAR": ".PA",
    "AMSE": ".AS",
    "AMS": ".AS",
    "BME": ".MC",
    "BMEX": ".MC",
    "SIX": ".SW",
    "SWX": ".SW",
    "MIL": ".MI",
    "XMIL": ".MI",
    "STO": ".ST",
    "OMX": ".ST",
    "OSL": ".OL",
    "CPH": ".CO",
    "HEL": ".HE",
    "NZX": ".NZ",
    "JSE": ".JO",
    "HKEX": ".HK",
    "HK": ".HK",
    "TPE": ".TW",
    "TW": ".TW",
    "KRX": ".KS",
    "KS": ".KS",
    "IDX": ".JK",
    "BVMF": ".SA",
    "WSE": ".WA",
    "TASE": ".TA",
    "ISX": ".TA",
    "LIS": ".LS",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download trading-day close prices for a ticker from Yahoo Finance."
    )
    parser.add_argument(
        "ticker", nargs="?", help="Ticker like VTI or XTSE:VAB or VAB.TO. Not used with --mode batch."
    )
    parser.add_argument("--exchange", help="Optional exchange code such as XTSE or LON")
    parser.add_argument("--start", help="Start date YYYY-MM-DD")
    parser.add_argument("--end", help="End date YYYY-MM-DD")
    parser.add_argument("--output", type=Path, help="Output CSV path")
    parser.add_argument(
        "--mode",
        choices=["month-end", "all", "date", "batch"],
        default="month-end",
        help="Mode: month-end (default), all, date, or batch",
    )
    parser.add_argument(
        "--date",
        help=(
            "Used with --mode date or --mode batch. Use YYYY-MM-DD, or 'most_recent' "
            "(default for --mode date). Defaults to today for --mode batch."
        ),
        default="most_recent",
    )
    parser.add_argument(
        "--tickers",
        help="Used with --mode batch. Comma separated list of tickers, e.g. 'VTI,VAB,SCHD'.",
    )
    parser.add_argument(
        "--tickers-file",
        type=Path,
        help=(
            "Used with --mode batch. Path to a file with one ticker (or comma "
            "separated tickers) per line. Blank lines and '#' comments are ignored."
        ),
    )
    args = parser.parse_args()

    if args.mode == "batch":
        if args.ticker:
            parser.error("do not pass a positional ticker with --mode batch; use --tickers or --tickers-file")
        if not args.tickers and not args.tickers_file:
            parser.error("--mode batch requires --tickers or --tickers-file")
    else:
        if not args.ticker:
            parser.error("ticker is required unless --mode batch")
        if args.tickers or args.tickers_file:
            parser.error("--tickers/--tickers-file are only used with --mode batch")

    return args


def default_output_path(ticker: str, mode: str) -> Path:
    normalized = ticker.strip().lower().replace("/", "_")
    return Path(f"{normalized}_{mode}_close.csv")


def default_batch_output_path(target_date: str) -> Path:
    return Path(f"batch_{target_date}_close.csv")


def parse_ticker_list(tickers_arg: str | None, tickers_file: Path | None) -> list[str]:
    raw_entries: list[str] = []

    if tickers_arg:
        raw_entries.extend(tickers_arg.split(","))

    if tickers_file:
        for line in tickers_file.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                raw_entries.extend(line.split(","))

    tickers = [entry.strip() for entry in raw_entries if entry.strip()]
    if not tickers:
        raise RuntimeError("No tickers provided. Use --tickers or --tickers-file.")

    seen: set[str] = set()
    deduped: list[str] = []
    for ticker in tickers:
        key = ticker.upper()
        if key not in seen:
            seen.add(key)
            deduped.append(ticker)
    return deduped


def split_exchange_and_ticker(raw_ticker: str, exchange: str | None) -> tuple[str | None, str]:
    if ":" in raw_ticker:
        parsed_exchange, parsed_ticker = raw_ticker.split(":", 1)
        if exchange and exchange.upper() != parsed_exchange.upper():
            raise RuntimeError(
                f"Conflicting exchange values: {exchange!r} and {parsed_exchange!r}."
            )
        return parsed_exchange.strip().upper(), parsed_ticker.strip()

    return (exchange.strip().upper() if exchange else None), raw_ticker.strip()


def normalize_yahoo_symbol(raw_ticker: str, exchange: str | None) -> str:
    exchange_code, ticker = split_exchange_and_ticker(raw_ticker, exchange)
    if not ticker:
        raise RuntimeError("Ticker symbol cannot be empty.")

    if "." in ticker:
        return ticker.upper()

    if exchange_code is None:
        return ticker.upper()

    suffix = EXCHANGE_TO_SUFFIX.get(exchange_code)
    if suffix is None:
        supported = ", ".join(sorted(EXCHANGE_TO_SUFFIX))
        raise RuntimeError(
            f"Unsupported exchange {exchange_code!r}. Supported exchanges: {supported}."
        )

    base = ticker.upper().replace(".", "-")
    return f"{base}{suffix}"


def extract_close_series(history: pd.DataFrame, ticker: str) -> pd.Series:
    closes = history.loc[:, "Close"]

    if isinstance(closes, pd.DataFrame):
        if closes.shape[1] != 1:
            raise RuntimeError(
                f"Expected one close-price column for ticker {ticker!r}, got {closes.shape[1]}."
            )
        closes = closes.iloc[:, 0]

    closes = closes.dropna()
    if closes.empty:
        raise RuntimeError(f"No close prices returned for ticker {ticker!r}.")

    if not isinstance(closes.index, pd.DatetimeIndex):
        closes.index = pd.to_datetime(closes.index)

    return closes.sort_index()


def download_closes(
    ticker: str, start: str | None, end: str | None, mode: str, specific_date: str | None
) -> list[tuple[str, str]]:
    history = yf.download(
        tickers=ticker,
        start=start,
        end=end,
        interval="1d",
        auto_adjust=False,
        progress=False,
    )

    if history.empty:
        raise RuntimeError(f"No price history returned for ticker {ticker!r}.")

    closes = extract_close_series(history, ticker)

    rows: list[tuple[str, str]] = []

    if mode == "all":
        for timestamp, value in closes.items():
            rows.append((timestamp.strftime("%Y-%m-%d"), f"{float(value):.2f}"))
        return rows

    if mode == "month-end":
        month_end = closes.groupby(closes.index.to_period("M")).tail(1)
        if month_end.empty:
            raise RuntimeError(f"No month-end close prices computed for ticker {ticker!r}.")
        for timestamp, value in month_end.items():
            rows.append((timestamp.strftime("%Y-%m-%d"), f"{float(value):.2f}"))
        return rows

    # mode == 'date'
    if specific_date is None or specific_date == "most_recent":
        last_ts = closes.index.max()
        val = closes.loc[last_ts]
        rows.append((last_ts.strftime("%Y-%m-%d"), f"{float(val):.2f}"))
        return rows

    # find the last trading day <= specific_date
    dt = pd.to_datetime(specific_date)
    sel = closes.loc[: dt]
    if sel.empty:
        raise RuntimeError(f"No trading day on or before {specific_date} for ticker {ticker!r}.")
    ts = sel.index.max()
    val = closes.loc[ts]
    rows.append((ts.strftime("%Y-%m-%d"), f"{float(val):.2f}"))
    return rows


def download_batch_closes(
    tickers: list[str], exchange: str | None, target_date: str
) -> tuple[list[tuple[str, str, str]], list[str]]:
    target_ts = pd.to_datetime(target_date)
    start = (target_ts - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    end = (target_ts + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    rows: list[tuple[str, str, str]] = []
    errors: list[str] = []

    for raw_ticker in tickers:
        try:
            yahoo_symbol = normalize_yahoo_symbol(raw_ticker, exchange)
            (date_str, close_str), = download_closes(yahoo_symbol, start, end, "date", target_date)
            rows.append((yahoo_symbol, date_str, close_str))
        except Exception as exc:
            errors.append(f"{raw_ticker}: {exc}")

    return rows, errors


def write_rows(output_path: Path, rows: list[tuple[str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Date", "Close"])
        writer.writerows(rows)


def write_batch_rows(output_path: Path, rows: list[tuple[str, str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Ticker", "Date", "Close"])
        writer.writerows(rows)


def main() -> int:
    args = parse_args()

    if args.mode == "batch":
        target_date = args.date if args.date and args.date != "most_recent" else date.today().isoformat()

        try:
            tickers = parse_ticker_list(args.tickers, args.tickers_file)
            rows, errors = download_batch_closes(tickers, args.exchange, target_date)
            if not rows:
                raise RuntimeError("No close prices retrieved for any ticker.")
            output_path = args.output or default_batch_output_path(target_date)
            write_batch_rows(output_path, rows)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        for error in errors:
            print(f"Warning: {error}", file=sys.stderr)
        print(f"Wrote {len(rows)} of {len(tickers)} rows for {target_date} to {output_path}")
        return 0

    try:
        yahoo_symbol = normalize_yahoo_symbol(args.ticker, args.exchange)
        output_path = args.output or default_output_path(yahoo_symbol, args.mode)
        rows = download_closes(yahoo_symbol, args.start, args.end, args.mode, args.date)
        write_rows(output_path, rows)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {len(rows)} rows for {yahoo_symbol} to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
