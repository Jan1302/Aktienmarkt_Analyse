"""Main orchestrator for daily market analysis."""

import logging
import sys
import os
import json
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import init_db, get_db_connection
from collectors import QuoteCollector, NewsAPICollector, RedditCollector
from collectors.xetra_collector import XetraCollector, FlowAnalyzer
from analyzers import SentimentAnalyzer, CorrelationAnalyzer, NewsImpactAnalyzer
from ml import AnomalyDetector
from generators import HTMLReportGenerator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    handlers=[
        logging.FileHandler(f'logs/daily_runs/{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class MarketAnalysisOrchestrator:
    """Orchestrate the entire market analysis pipeline."""

    def __init__(self):
        self.report_date = datetime.now().strftime("%Y-%m-%d")
        self.stock_config = self._load_stock_config()

    def _load_stock_config(self):
        """Load stock configuration."""
        with open("config/stock_list.json", "r") as f:
            config = json.load(f)
        return config

    def run_full_analysis(self):
        """Run complete analysis pipeline."""
        logger.info("=" * 80)
        logger.info("🚀 STARTING FULL MARKET ANALYSIS")
        logger.info("=" * 80)

        try:
            # 1. Initialize database
            logger.info("\n[1/7] Initializing database...")
            self._init_database()

            # 2. Collect data
            logger.info("\n[2/7] Collecting market data...")
            self._collect_data()

            # 3. Sentiment analysis
            logger.info("\n[3/7] Analyzing sentiment...")
            self._analyze_sentiment()

            # 4. Flow tracking
            logger.info("\n[4/7] Tracking institutional flows...")
            self._track_flows()

            # 5. Anomaly detection
            logger.info("\n[5/7] Detecting anomalies...")
            self._detect_anomalies()

            # 6. Impact analysis
            logger.info("\n[6/7] Analyzing news impact...")
            self._analyze_impact()

            # 7. Generate report
            logger.info("\n[7/7] Generating HTML report...")
            report_path = self._generate_report()

            logger.info("\n" + "=" * 80)
            logger.info("✅ ANALYSIS COMPLETE")
            logger.info(f"Report: {report_path}")
            logger.info("=" * 80)

            return True

        except Exception as e:
            logger.error(f"❌ Analysis failed: {e}", exc_info=True)
            return False

    def _init_database(self):
        """Initialize database."""
        if init_db():
            logger.info("   ✅ Database ready")
        else:
            logger.error("   ❌ Database initialization failed")
            raise Exception("Database init failed")

    def _collect_data(self):
        """Collect quotes and news."""
        all_stocks = (
            self.stock_config.get("mdax", []) +
            self.stock_config.get("sdax", []) +
            self.stock_config.get("tecdax", [])
        )

        # Remove duplicates
        all_stocks = list(set(all_stocks))

        logger.info(f"   Collecting data for {len(all_stocks)} stocks...")

        # Collect quotes
        quote_collector = QuoteCollector(lookback_days=730)
        quotes = quote_collector.fetch_quotes(all_stocks)

        # Create mapping
        ticker_map = {t: t for t in all_stocks}
        saved, _ = quote_collector.save_quotes_to_db(quotes, ticker_map)
        logger.info(f"   ✅ Saved {saved} quote records")

        # Collect news
        news_collector = NewsAPICollector()
        news = news_collector.fetch_news_for_stocks(all_stocks[:10])  # Limit to 10 for free API
        saved, _ = news_collector.save_news_to_db(news, ticker_map)
        logger.info(f"   ✅ Saved {saved} news articles")

    def _analyze_sentiment(self):
        """Analyze sentiment of news."""
        logger.info("   Initializing sentiment analyzer...")

        analyzer = SentimentAnalyzer()
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get news without sentiment scores
        cursor.execute("""
            SELECT id, title, description, stock_id
            FROM news
            WHERE sentiment_score IS NULL
            LIMIT 100
        """)

        news_items = cursor.fetchall()
        conn.close()

        if not news_items:
            logger.info("   No news to analyze")
            return

        logger.info(f"   Analyzing {len(news_items)} articles...")

        sentiment_count = 0
        for news in news_items:
            result = analyzer.analyze_news_article(news["title"], news["description"])

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE news
                SET sentiment_score = ?, sentiment_label = ?
                WHERE id = ?
            """, (result["sentiment_score"], result["sentiment"], news["id"]))
            conn.commit()
            conn.close()

            sentiment_count += 1

        logger.info(f"   ✅ Sentiment analysis complete ({sentiment_count} articles)")

    def _track_flows(self):
        """Track Xetra flows."""
        logger.info("   Initializing flow tracker...")

        xetra = XetraCollector()
        all_stocks = (
            self.stock_config.get("mdax", []) +
            self.stock_config.get("sdax", [])
        )[:5]  # Sample

        for ticker in all_stocks:
            transactions = xetra.fetch_large_transactions(ticker)
            logger.info(f"   Flows for {ticker}: {len(transactions.get('transactions', []))} transactions")

        logger.info("   ✅ Flow tracking complete")

    def _detect_anomalies(self):
        """Detect anomalies."""
        logger.info("   Initializing anomaly detector...")

        detector = AnomalyDetector()
        all_stocks = (
            self.stock_config.get("mdax", []) +
            self.stock_config.get("sdax", [])
        )[:10]  # Sample

        results = detector.detect_batch(all_stocks)

        total_anomalies = sum(len(r.get("anomalies", [])) for r in results.values())
        logger.info(f"   Detected {total_anomalies} anomalies across {len(results)} stocks")

        # Save to DB
        detector.save_anomalies_to_db(results)
        logger.info("   ✅ Anomaly detection complete")

    def _analyze_impact(self):
        """Analyze news impact."""
        logger.info("   Initializing impact analyzer...")

        analyzer = NewsImpactAnalyzer()
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get all stocks
        cursor.execute("SELECT id FROM stocks LIMIT 50")
        stocks = cursor.fetchall()
        conn.close()

        impact_count = 0
        for stock in stocks:
            count = analyzer.save_impact_scores_to_db(stock["id"])
            impact_count += count

        logger.info(f"   Updated {impact_count} impact scores")
        logger.info("   ✅ Impact analysis complete")

    def _generate_report(self):
        """Generate HTML report."""
        generator = HTMLReportGenerator()
        report_path = generator.generate_report(self.report_date)
        logger.info(f"   ✅ Report saved: {report_path}")
        return report_path


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Aktienmarkt Analysis System")
    parser.add_argument("--test", action="store_true", help="Run test analysis")
    parser.add_argument("--date", default=None, help="Analysis date (YYYY-MM-DD)")

    args = parser.parse_args()

    orchestrator = MarketAnalysisOrchestrator()

    if args.test:
        logger.info("🧪 Running TEST ANALYSIS")
        success = orchestrator.run_full_analysis()
        sys.exit(0 if success else 1)
    else:
        logger.info("🚀 Running FULL ANALYSIS")
        success = orchestrator.run_full_analysis()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
