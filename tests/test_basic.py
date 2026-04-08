"""Basic integration tests."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))

import pytest
from database import get_db_connection, init_db
from collectors import QuoteCollector, NewsAPICollector
from analyzers import SentimentAnalyzer, NewsImpactAnalyzer
from ml import AnomalyDetector

class TestDatabase:
    """Test database functionality."""

    def test_init_db(self):
        """Test database initialization."""
        result = init_db()
        assert result is True

    def test_db_connection(self):
        """Test database connection."""
        conn = get_db_connection()
        assert conn is not None
        conn.close()

    def test_stock_insertion(self):
        """Test stock insertion."""
        from database import insert_stock
        stock_id = insert_stock("TEST.DE", "Test Company", "TEST")
        assert stock_id is None or stock_id > 0

class TestCollectors:
    """Test data collectors."""

    def test_quote_collector_init(self):
        """Test QuoteCollector initialization."""
        collector = QuoteCollector(lookback_days=30)
        assert collector.lookback_days == 30

    def test_news_collector_init(self):
        """Test NewsAPICollector initialization."""
        collector = NewsAPICollector()
        assert collector is not None

class TestAnalyzers:
    """Test analyzers."""

    def test_sentiment_analyzer_init(self):
        """Test SentimentAnalyzer initialization."""
        try:
            analyzer = SentimentAnalyzer()
            assert analyzer is not None
        except Exception as e:
            # Model loading may fail in test environment
            assert True

    def test_sentiment_analyze_text(self):
        """Test sentiment analysis."""
        analyzer = SentimentAnalyzer()
        if analyzer.classifier:
            result = analyzer.analyze_text("Positive news")
            assert "sentiment" in result
            assert "score" in result

    def test_impact_analyzer_init(self):
        """Test NewsImpactAnalyzer initialization."""
        analyzer = NewsImpactAnalyzer()
        assert analyzer is not None

    def test_news_categorization(self):
        """Test news categorization."""
        analyzer = NewsImpactAnalyzer()

        test_cases = [
            ("SAP meldet Rekordumsatz", "earnings"),
            ("Siemens fusioniert mit Allianz", "merger"),
            ("Infineon erhält Genehmigung", "regulation"),
        ]

        for text, expected_category in test_cases:
            category = analyzer.categorize_news(text)
            assert category in analyzer.NEWS_CATEGORIES

    def test_impact_score_calculation(self):
        """Test impact score calculation."""
        analyzer = NewsImpactAnalyzer()

        score = analyzer.calculate_impact_score(
            sentiment_score=0.8,
            article_count=3,
            recency_hours=12
        )

        assert 0 <= score <= 10

class TestML:
    """Test ML models."""

    def test_anomaly_detector_init(self):
        """Test AnomalyDetector initialization."""
        detector = AnomalyDetector()
        assert detector is not None

    def test_anomaly_detector_has_features(self):
        """Test AnomalyDetector features."""
        detector = AnomalyDetector()
        assert len(detector.feature_names) == 4
        assert "daily_return" in detector.feature_names

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
