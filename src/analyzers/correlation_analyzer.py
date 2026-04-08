"""Analyze correlation between news/sentiment and price movements."""

import logging
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from database import get_db_connection

logger = logging.getLogger(__name__)

class CorrelationAnalyzer:
    """Analyze relationships between news, sentiment, and price movements."""

    def __init__(self):
        pass

    def get_price_movement(self, stock_id, date, window_hours=24):
        """Get price movement after a given date."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get quotes around the date
        cursor.execute("""
            SELECT close, date FROM quotes
            WHERE stock_id = ? AND date >= ? AND date <= date(?, '+' || ? || ' days')
            ORDER BY date
        """, (stock_id, date, date, window_hours // 24))

        quotes = cursor.fetchall()
        conn.close()

        if len(quotes) < 2:
            return None

        price_at_event = quotes[0]["close"]
        price_after = quotes[-1]["close"]

        if price_at_event == 0:
            return None

        movement_pct = ((price_after - price_at_event) / price_at_event) * 100

        return {
            "date": date,
            "price_at_event": float(price_at_event),
            "price_after": float(price_after),
            "movement_pct": float(movement_pct),
            "window_hours": window_hours
        }

    def analyze_news_impact(self, stock_id, lookback_days=30):
        """Analyze how news sentiment correlates with price movement."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get news and sentiment
        cursor.execute("""
            SELECT published_at, sentiment_score, title
            FROM news
            WHERE stock_id = ? AND published_at >= date('now', '-' || ? || ' days')
            AND sentiment_score IS NOT NULL
            ORDER BY published_at
        """, (stock_id, lookback_days))

        news_items = cursor.fetchall()
        conn.close()

        if not news_items:
            return {
                "correlation": 0.0,
                "impact_events": [],
                "sample_size": 0
            }

        impact_events = []

        for news in news_items:
            published_date = news["published_at"].split("T")[0]
            movement = self.get_price_movement(stock_id, published_date, window_hours=24)

            if movement:
                impact_events.append({
                    "date": news["published_at"],
                    "sentiment": float(news["sentiment_score"]),
                    "title": news["title"][:100],
                    "price_movement_pct": movement["movement_pct"]
                })

        # Calculate correlation
        if len(impact_events) < 2:
            correlation = 0.0
        else:
            sentiments = [e["sentiment"] for e in impact_events]
            movements = [e["price_movement_pct"] for e in impact_events]

            correlation = np.corrcoef(sentiments, movements)[0, 1]
            if np.isnan(correlation):
                correlation = 0.0

        return {
            "correlation": float(correlation),
            "impact_events": impact_events[:10],  # Top 10
            "sample_size": len(impact_events),
            "direction": "positive" if correlation > 0.1 else ("negative" if correlation < -0.1 else "neutral")
        }

    def get_sentiment_trend(self, stock_id, days=7):
        """Get sentiment trend over time."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                DATE(published_at) as day,
                AVG(sentiment_score) as avg_sentiment,
                COUNT(*) as news_count
            FROM news
            WHERE stock_id = ? AND published_at >= date('now', '-' || ? || ' days')
            GROUP BY DATE(published_at)
            ORDER BY day
        """, (stock_id, days))

        results = cursor.fetchall()
        conn.close()

        if not results:
            return []

        trend = []
        for row in results:
            trend.append({
                "date": row["day"],
                "sentiment": float(row["avg_sentiment"]),
                "article_count": row["news_count"]
            })

        return trend

    def compare_stocks_sentiment(self, stock_ids, days=7):
        """Compare sentiment across multiple stocks."""
        conn = get_db_connection()
        cursor = conn.cursor()

        comparison = {}

        for stock_id in stock_ids:
            cursor.execute("""
                SELECT AVG(sentiment_score) as avg_sentiment, COUNT(*) as count
                FROM news
                WHERE stock_id = ? AND published_at >= date('now', '-' || ? || ' days')
            """, (stock_id, days))

            result = cursor.fetchone()

            # Get ticker
            cursor.execute("SELECT ticker FROM stocks WHERE id = ?", (stock_id,))
            stock = cursor.fetchone()

            if stock and result:
                comparison[stock["ticker"]] = {
                    "avg_sentiment": float(result["avg_sentiment"]) if result["avg_sentiment"] else 0.0,
                    "article_count": result["count"],
                    "period_days": days
                }

        conn.close()

        return comparison

    def detect_sentiment_reversal(self, stock_id, window_days=7):
        """Detect if sentiment is reversing (bullish or bearish)."""
        trend = self.get_sentiment_trend(stock_id, days=window_days * 2)

        if len(trend) < 2:
            return {"reversal": False, "signal": "neutral"}

        # Split into two halves
        mid = len(trend) // 2
        old_sentiment = np.mean([t["sentiment"] for t in trend[:mid]])
        new_sentiment = np.mean([t["sentiment"] for t in trend[mid:]])

        change = new_sentiment - old_sentiment

        if change > 0.2:
            signal = "bullish_reversal"
        elif change < -0.2:
            signal = "bearish_reversal"
        else:
            signal = "neutral"

        return {
            "reversal": abs(change) > 0.2,
            "signal": signal,
            "old_sentiment": float(old_sentiment),
            "new_sentiment": float(new_sentiment),
            "change": float(change)
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    analyzer = CorrelationAnalyzer()

    # Would need real data to test
    print("Correlation Analyzer ready for testing with real data")
