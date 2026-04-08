"""Collect stock quotes from yfinance."""

import yfinance as yf
import pandas as pd
import logging
from datetime import datetime, timedelta
import json
import sqlite3

logger = logging.getLogger(__name__)

from database import get_db_connection, get_or_create_stock

class QuoteCollector:
    """Collect historical and current stock quotes."""

    def __init__(self, lookback_days=730):
        self.lookback_days = lookback_days
        self.start_date = (datetime.now() - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

    def fetch_quotes(self, tickers):
        """Fetch quotes for multiple tickers."""
        if not tickers:
            logger.warning("No tickers provided")
            return {}

        logger.info(f"Fetching quotes for {len(tickers)} stocks (lookback: {self.lookback_days} days)")

        try:
            # Download all at once for efficiency
            data = yf.download(
                tickers,
                start=self.start_date,
                end=datetime.now().strftime("%Y-%m-%d"),
                progress=False,
                threads=True
            )

            return self._parse_quote_data(data, tickers)

        except Exception as e:
            logger.error(f"Failed to fetch quotes: {e}")
            return {}

    def _parse_quote_data(self, data, tickers):
        """Parse yfinance data into standard format."""
        quotes = {}

        # Handle single ticker vs multiple
        if len(tickers) == 1:
            df = data
            ticker = tickers[0]
            quotes[ticker] = {
                "dates": df.index.strftime("%Y-%m-%d").tolist(),
                "opens": df["Open"].tolist(),
                "closes": df["Close"].tolist(),
                "highs": df["High"].tolist(),
                "lows": df["Low"].tolist(),
                "volumes": df["Volume"].astype(int).tolist(),
                "adj_closes": df["Adj Close"].tolist()
            }
        else:
            for ticker in tickers:
                if ticker in data.columns:
                    df = data[ticker]
                    quotes[ticker] = {
                        "dates": df.index.strftime("%Y-%m-%d").tolist(),
                        "opens": df["Open"].tolist(),
                        "closes": df["Close"].tolist(),
                        "highs": df["High"].tolist(),
                        "lows": df["Low"].tolist(),
                        "volumes": df["Volume"].astype(int).tolist(),
                        "adj_closes": df["Adj Close"].tolist()
                    }

        return quotes

    def save_quotes_to_db(self, stock_quotes, ticker_to_name_map):
        """Save quotes to database."""
        conn = get_db_connection()
        cursor = conn.cursor()

        saved_count = 0
        error_count = 0

        for ticker, quotes in stock_quotes.items():
            try:
                stock_id = get_or_create_stock(
                    ticker,
                    ticker_to_name_map.get(ticker, ticker),
                    "UNKNOWN"
                )

                # Insert or ignore quotes (avoid duplicates)
                for date, open_, close, high, low, volume, adj_close in zip(
                    quotes["dates"],
                    quotes["opens"],
                    quotes["closes"],
                    quotes["highs"],
                    quotes["lows"],
                    quotes["volumes"],
                    quotes["adj_closes"]
                ):
                    try:
                        cursor.execute("""
                            INSERT INTO quotes
                            (stock_id, date, open, close, high, low, volume, adj_close)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (stock_id, date, open_, close, high, low, volume, adj_close))
                        saved_count += 1
                    except sqlite3.IntegrityError:
                        pass  # Quote already exists

            except Exception as e:
                logger.error(f"Failed to save quotes for {ticker}: {e}")
                error_count += 1

        conn.commit()
        conn.close()

        logger.info(f"Saved {saved_count} quotes ({error_count} errors)")
        return saved_count, error_count

    def get_latest_quotes(self, tickers):
        """Get latest quotes only (fast)."""
        try:
            data = yf.download(tickers, period="1d", progress=False)
            return self._parse_quote_data(data, tickers)
        except Exception as e:
            logger.error(f"Failed to fetch latest quotes: {e}")
            return {}

if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    collector = QuoteCollector()
    test_tickers = ["SAP.DE", "SIE.DE"]
    quotes = collector.fetch_quotes(test_tickers)
    print(f"Fetched {len(quotes)} stocks")
    for ticker, data in quotes.items():
        print(f"{ticker}: {len(data['dates'])} days of data")
