"""Analyze impact of news on stock prices."""

import logging
from datetime import datetime, timedelta
import numpy as np
from database import get_db_connection

logger = logging.getLogger(__name__)

class NewsImpactAnalyzer:
    """Analyze how news impacts stock price movements."""

    NEWS_CATEGORIES = {
        "earnings": ["Gewinn", "Umsatz", "Ergebnis", "Bilanz", "Quartal", "Jahresbericht"],
        "merger": ["Übernahme", "Fusion", "M&A", "Akquisition", "Zusammenschluss"],
        "regulation": ["Regulierung", "Gesetz", "Bußgeld", "Aufsicht", "Compliance"],
        "management": ["Vorstand", "CEO", "Geschäftsführer", "Rücktritt", "Ernennung"],
        "product": ["Produkt", "Service", "Innovation", "Launch", "Release", "Neuer"],
        "other": ["Sonstiges"]
    }

    def __init__(self):
        pass

    def categorize_news(self, title, description=""):
        """Categorize news into predefined categories."""
        full_text = f"{title} {description}".lower()

        for category, keywords in self.NEWS_CATEGORIES.items():
            if any(kw.lower() in full_text for kw in keywords):
                return category

        return "other"

    def calculate_impact_score(self, sentiment_score, article_count, recency_hours):
        """
        Calculate impact score (0-10 scale).

        Factors:
        - Sentiment strength (positive/negative has more impact)
        - Article momentum (more articles = stronger signal)
        - Recency (recent news has more impact)
        """
        # Sentiment factor (0-5)
        sentiment_factor = abs(sentiment_score) * 5

        # Article momentum factor (0-3)
        # More articles on same topic = stronger signal
        momentum_factor = min(article_count, 10) * 0.3

        # Recency factor (0-2)
        # Recent news (< 24h) has full impact, older news has less
        if recency_hours <= 24:
            recency_factor = 2.0
        elif recency_hours <= 72:
            recency_factor = 1.5
        else:
            recency_factor = max(0, 2.0 - (recency_hours / 168) * 0.5)  # Decays over weeks

        total_score = sentiment_factor + momentum_factor + recency_factor
        impact_score = min(total_score, 10.0)  # Cap at 10

        return float(impact_score)

    def get_news_impact_for_stock(self, stock_id, days=7):
        """Get impact scores for news about a stock."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, title, description, published_at, sentiment_score
            FROM news
            WHERE stock_id = ? AND published_at >= date('now', '-' || ? || ' days')
            ORDER BY published_at DESC
        """, (stock_id, days))

        news_items = cursor.fetchall()
        conn.close()

        if not news_items:
            return {
                "stock_id": stock_id,
                "impact_news": [],
                "avg_impact": 0.0,
                "top_category": None
            }

        impact_news = []
        categories = {}

        for news in news_items:
            # Calculate hours since publication
            try:
                pub_time = datetime.fromisoformat(news["published_at"])
                now = datetime.now()
                recency_hours = (now - pub_time).total_seconds() / 3600
            except:
                recency_hours = days * 24

            # Categorize
            category = self.categorize_news(news["title"], news["description"] or "")

            # Count articles in same category
            category_count = sum(1 for item in news_items if
                               self.categorize_news(item["title"], item["description"] or "") == category)

            # Calculate impact score
            impact_score = self.calculate_impact_score(
                news["sentiment_score"] or 0,
                category_count,
                recency_hours
            )

            impact_news.append({
                "news_id": news["id"],
                "title": news["title"][:100],
                "category": category,
                "sentiment": float(news["sentiment_score"] or 0),
                "impact_score": impact_score,
                "published_at": news["published_at"]
            })

            # Track categories
            if category not in categories:
                categories[category] = {"count": 0, "avg_impact": 0.0}
            categories[category]["count"] += 1
            categories[category]["avg_impact"] = (
                (categories[category]["avg_impact"] * (categories[category]["count"] - 1) + impact_score) /
                categories[category]["count"]
            )

        # Find top category
        top_category = max(categories.items(), key=lambda x: x[1]["avg_impact"])[0] if categories else None

        # Calculate average impact
        avg_impact = np.mean([n["impact_score"] for n in impact_news]) if impact_news else 0.0

        return {
            "stock_id": stock_id,
            "impact_news": sorted(impact_news, key=lambda x: x["impact_score"], reverse=True)[:5],
            "avg_impact": float(avg_impact),
            "top_category": top_category,
            "categories": {k: float(v["avg_impact"]) for k, v in categories.items()}
        }

    def compare_impact_across_stocks(self, stock_ids, days=7):
        """Compare news impact across multiple stocks."""
        comparison = {}

        for stock_id in stock_ids:
            impact = self.get_news_impact_for_stock(stock_id, days)
            comparison[stock_id] = {
                "avg_impact": impact["avg_impact"],
                "top_category": impact["top_category"],
                "news_count": len(impact["impact_news"])
            }

        return comparison

    def identify_high_impact_news(self, impact_threshold=7.0, days=7):
        """Identify news articles with high impact scores across all stocks."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get all stocks
        cursor.execute("SELECT id FROM stocks LIMIT 100")
        stocks = cursor.fetchall()
        conn.close()

        high_impact = []

        for stock in stocks:
            impact = self.get_news_impact_for_stock(stock["id"], days)

            for news in impact["impact_news"]:
                if news["impact_score"] >= impact_threshold:
                    high_impact.append(news)

        # Remove duplicates by news_id and sort
        high_impact = list({n["news_id"]: n for n in high_impact}.values())
        high_impact = sorted(high_impact, key=lambda x: x["impact_score"], reverse=True)

        return high_impact[:20]  # Top 20

    def save_impact_scores_to_db(self, stock_id):
        """Update impact scores for all news of a stock."""
        conn = get_db_connection()
        cursor = conn.cursor()

        impact = self.get_news_impact_for_stock(stock_id, days=30)

        for news in impact["impact_news"]:
            cursor.execute("""
                UPDATE news
                SET impact_score = ?, impact_category = ?
                WHERE id = ?
            """, (news["impact_score"], news["category"], news["news_id"]))

        conn.commit()
        conn.close()

        return len(impact["impact_news"])

    def get_category_trends(self, stock_id, days=30):
        """Get how different news categories impact this stock."""
        impact = self.get_news_impact_for_stock(stock_id, days)

        return {
            "stock_id": stock_id,
            "categories": impact["categories"],
            "top_category": impact["top_category"],
            "period_days": days
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    analyzer = NewsImpactAnalyzer()

    # Test categorization
    test_news = [
        "SAP meldet Rekordumsatz",
        "Siemens fusioniert mit Allianz",
        "Infineon erhält Regulierungsgenehmigung"
    ]

    for news in test_news:
        category = analyzer.categorize_news(news)
        print(f"'{news[:40]}...' → {category}")
