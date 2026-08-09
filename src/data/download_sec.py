from __future__ import annotations

import datetime
from pathlib import Path

import requests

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
START_YEAR = 2014
END_YEAR = datetime.date.today().year
ROOT_DIR = Path(__file__).resolve().parents[2]
SEC_DIR = ROOT_DIR / "data" / "raw" / "sec_filings"
USER_AGENT = "stock-return-prediction-script/1.0 (contact: your-email@example.com)"
SEC_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
    "Host": "www.sec.gov",
}


def get_cik_map() -> dict[str, str]:
    index_url = "https://www.sec.gov/files/company_tickers.json"
    response = requests.get(index_url, headers=SEC_HEADERS)
    response.raise_for_status()

    companies = response.json().values()
    return {company["ticker"]: str(company["cik_str"]).zfill(10) for company in companies}


def get_filings(cik: str, filing_type: str, start_year: int) -> list[dict[str, str]]:
    filings_by_year: dict[int, dict[str, str]] = {}
    base_url = "https://data.sec.gov/submissions/CIK{cik}.json".format(cik=cik)
    headers = {
        **SEC_HEADERS,
        "Host": "data.sec.gov",
    }
    response = requests.get(base_url, headers=headers)
    response.raise_for_status()

    data = response.json()
    filed = data.get("filings", {}).get("recent", {})
    if not filed:
        return []

    for idx, form in enumerate(filed.get("form", [])):
        if form != filing_type:
            continue

        filing_date = filed.get("filingDate", [])[idx]
        report_year = int(filing_date[:4])
        if report_year < start_year:
            continue

        accession_number = filed.get("accessionNumber", [])[idx].replace("-", "")
        primary_document = filed.get("primaryDocument", [])[idx]
        current = filings_by_year.get(report_year)
        if current is None or filing_date > current["date"]:
            filings_by_year[report_year] = {
                "type": form,
                "year": report_year,
                "date": filing_date,
                "accession": accession_number,
                "primary_document": primary_document,
            }

    return list(filings_by_year.values())


def download_filing(cik: str, ticker: str, filing: dict[str, str], target_dir: Path) -> Path:
    year = filing["year"]
    form_type = filing["type"].replace("-", "")
    text_filename = target_dir / f"{year}_{form_type}.txt"

    if text_filename.exists():
        return text_filename

    accession = filing["accession"]
    document = filing["primary_document"]
    file_url = (
        f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{document}"
    )
    headers = {
        **SEC_HEADERS,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    response = requests.get(file_url, headers=headers)
    response.raise_for_status()

    text_filename.write_text(response.text, encoding="utf-8")
    return text_filename


def ensure_dependencies() -> None:
    try:
        import requests  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "Required package requests is not installed. Run `pip install requests`"
        ) from exc


def main() -> None:
    ensure_dependencies()
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    cik_map = get_cik_map()

    for ticker in TICKERS:
        print(f"Processing {ticker}")
        if ticker not in cik_map:
            print(f"Skipping {ticker}: CIK not found")
            continue

        cik = cik_map[ticker]
        filings = get_filings(cik, "10-K", START_YEAR) + get_filings(cik, "10-Q", START_YEAR)
        filings.sort(key=lambda item: (item["year"], item["type"]))

        ticker_dir = SEC_DIR / ticker
        ticker_dir.mkdir(parents=True, exist_ok=True)

        for filing in filings:
            try:
                downloaded = download_filing(cik, ticker, filing, ticker_dir)
                print(f"Saved {downloaded.name} for {ticker}")
            except Exception as exc:
                print(f"Failed to download {ticker} {filing['type']} {filing['year']}: {exc}")


if __name__ == "__main__":
    main()
