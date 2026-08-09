from __future__ import annotations

import datetime
from pathlib import Path

import yfinance as yf

TICKERS = [
    "AAPL",
    "MSFT",
    "NVDA",
    "GOOG",
    "META",
    "AMZN",
    "TSLA",
    "JPM",
    "BAC",
    "UNH",
    "PFE",
    "XOM",
    "CVX",
    "HD",
    "WMT",
    "COST",
    "KO",
    "PEP",
    "NFLX",
    "AMD",
]
START_DATE = datetime.date(2014, 1, 1)
END_DATE = datetime.date.today()

ROOT_DIR = Path(__file__).resolve().parents[2]
PRICES_DIR = ROOT_DIR / "data" / "raw" / "prices"


def download_ticker_prices(ticker: str, target_dir: Path) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    output_file = target_dir / f"{ticker}.csv"

    print(f"Downloading {ticker} from {START_DATE.isoformat()} to {END_DATE.isoformat()}...")
    data = yf.download(
        ticker,
        start=START_DATE.isoformat(),
        end=(END_DATE + datetime.timedelta(days=1)).isoformat(),
        interval="1d",
        progress=False,
        auto_adjust=False,
        actions=False,
        threads=True,
    )

    if data.empty:
        raise RuntimeError(f"No data downloaded for {ticker}")

    data.index.name = "Date"
    data.to_csv(output_file, index=True)
    print(f"Saved {output_file}")
    return output_file


def main() -> None:
    PRICES_DIR.mkdir(parents=True, exist_ok=True)

    for ticker in TICKERS:
        try:
            download_ticker_prices(ticker, PRICES_DIR)
        except Exception as exc:
            print(f"Failed to download {ticker}: {exc}")


if __name__ == "__main__":
    main()
