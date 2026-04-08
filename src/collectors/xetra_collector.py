"""Collect Xetra flow data for insider and institutional tracking."""

import logging
import requests
from datetime import datetime, timedelta
import sqlite3

logger = logging.getLogger(__name__)

from database import get_db_connection, get_or_create_stock

class XetraCollector:
    """Collect Xetra trading data and institutional flows."""

    def __init__(self):
        self.base_url = "https://www.boerse-frankfurt.de"
        # Note: For production, connect to DBG Xetra Official API
        # or BaFin database for insider transactions

    def fetch_large_transactions(self, ticker, days_back=7):
        """
        Fetch large transactions from Xetra.
        This is a simplified implementation using public data.
        """
        logger.info(f"Fetching large transactions for {ticker}")

        # In production:
        # 1. Connect to DBG Xetra Public Data (https://xetra.com/)
        # 2. Query for volume > 5% of daily average
        # 3. Parse institutional vs. retail flows

        # For now, return mock data structure
        return {
            "ticker": ticker,
            "period": "1W",
            "transactions": [],
            "summary": {
                "total_buy_volume": 0,
                "total_sell_volume": 0,
                "net_flow": 0,
                "institutional_ratio": 0.0
            }
        }

    def fetch_insider_transactions(self, ticker, days_back=30):
        """
        Fetch insider transactions from BaFin database.
        Source: https://www.bafin.de
        """
        logger.info(f"Fetching insider transactions for {ticker}")

        # BaFin Meldungen (director dealings, significant shareholdings)
        # These are publicly available but require parsing

        return {
            "ticker": ticker,
            "period": f"{days_back}D",
            "transactions": [],
            "summary": {
                "insider_buy_count": 0,
                "insider_sell_count": 0,
                "sentiment": "neutral"
            }
        }

    def calculate_flow_indicators(self, transactions):
        """Calculate institutional flow indicators."""
        if not transactions:
            return {
                "buy_pressure": 0.0,
                "sell_pressure": 0.0,
                "net_sentiment": "neutral",
                "strength": 0.0
            }

        # Analyze transaction volumes and patterns
        buy_volume = sum(t.get("volume", 0) for t in transactions if t.get("type") == "BUY")
        sell_volume = sum(t.get("volume", 0) for t in transactions if t.get("type") == "SELL")

        total_volume = buy_volume + sell_volume

        if total_volume == 0:
            return {
                "buy_pressure": 0.0,
                "sell_pressure": 0.0,
                "net_sentiment": "neutral",
                "strength": 0.0
            }

        buy_pressure = buy_volume / total_volume
        sell_pressure = sell_volume / total_volume

        if buy_pressure > sell_pressure + 0.1:
            sentiment = "bullish"
        elif sell_pressure > buy_pressure + 0.1:
            sentiment = "bearish"
        else:
            sentiment = "neutral"

        return {
            "buy_pressure": float(buy_pressure),
            "sell_pressure": float(sell_pressure),
            "net_sentiment": sentiment,
            "strength": abs(buy_pressure - sell_pressure)
        }

    def save_flows_to_db(self, stock_flows):
        """Save flow data to database."""
        conn = get_db_connection()
        cursor = conn.cursor()

        saved_count = 0

        for ticker, flow_data in stock_flows.items():
            try:
                stock_id = get_or_create_stock(
                    ticker,
                    ticker,
                    "UNKNOWN"
                )

                for transaction in flow_data.get("transactions", []):
                    try:
                        cursor.execute("""
                            INSERT INTO xetra_flows
                            (stock_id, transaction_date, transaction_type,
                             volume, price, is_insider, is_institutional, description)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            stock_id,
                            transaction.get("date"),
                            transaction.get("type"),
                            transaction.get("volume"),
                            transaction.get("price"),
                            transaction.get("is_insider", 0),
                            transaction.get("is_institutional", 0),
                            transaction.get("description", "")
                        ))
                        saved_count += 1
                    except sqlite3.IntegrityError:
                        pass

            except Exception as e:
                logger.error(f"Failed to save flow data for {ticker}: {e}")

        conn.commit()
        conn.close()

        logger.info(f"Saved {saved_count} flow transactions")
        return saved_count


class FlowAnalyzer:
    """Analyze trading flows for patterns."""

    def detect_buying_pressure(self, ticker, days=7):
        """Detect if there's institutional buying pressure."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT stock_id FROM stocks WHERE ticker = ?
        """, (ticker,))

        result = cursor.fetchone()
        if not result:
            return None

        stock_id = result["id"]

        cursor.execute("""
            SELECT SUM(volume) as buy_vol, transaction_type
            FROM xetra_flows
            WHERE stock_id = ? AND transaction_date >= date('now', '-' || ? || ' days')
            GROUP BY transaction_type
        """, (stock_id, days))

        flows = cursor.fetchall()
        conn.close()

        if not flows:
            return {"signal": "neutral", "strength": 0.0}

        buy_volume = next((f["buy_vol"] for f in flows if f["transaction_type"] == "BUY"), 0)
        sell_volume = next((f["buy_vol"] for f in flows if f["transaction_type"] == "SELL"), 0)

        total = buy_volume + sell_volume
        if total == 0:
            return {"signal": "neutral", "strength": 0.0}

        buy_ratio = buy_volume / total

        if buy_ratio > 0.6:
            signal = "strong_buy"
        elif buy_ratio > 0.55:
            signal = "buy"
        elif buy_ratio < 0.4:
            signal = "strong_sell"
        elif buy_ratio < 0.45:
            signal = "sell"
        else:
            signal = "neutral"

        return {
            "signal": signal,
            "strength": abs(buy_ratio - 0.5) * 2,
            "buy_ratio": buy_ratio
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    collector = XetraCollector()
    test_ticker = "SAP.DE"

    large_txn = collector.fetch_large_transactions(test_ticker)
    print(f"Large Transactions: {len(large_txn['transactions'])} found")

    insider_txn = collector.fetch_insider_transactions(test_ticker)
    print(f"Insider Transactions: {len(insider_txn['transactions'])} found")
