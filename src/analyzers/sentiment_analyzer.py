"""Sentiment analysis for news and social media."""

import logging
from typing import Dict, List, Tuple
import numpy as np
from transformers import pipeline
import torch

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """Analyze sentiment of text using transformer models."""

    def __init__(self, model_name="distiluse-base-multilingual-cased-v2", device=-1):
        """
        Initialize sentiment analyzer.
        device: -1 for CPU, 0+ for GPU
        """
        self.model_name = model_name
        self.device = device

        try:
            # Use zero-shot classification for sentiment
            self.classifier = pipeline(
                "zero-shot-classification",
                model="facebook/bart-large-mnli",
                device=device
            )
            logger.info(f"Loaded sentiment model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to load sentiment model: {e}")
            self.classifier = None

    def analyze_text(self, text: str) -> Dict:
        """
        Analyze sentiment of text.
        Returns: {sentiment, score, confidence}
        """
        if not self.classifier or not text or len(text.strip()) < 10:
            return {
                "sentiment": "neutral",
                "score": 0.0,
                "confidence": 0.0
            }

        try:
            candidate_labels = ["positive", "negative", "neutral"]

            result = self.classifier(
                text[:512],  # Limit to 512 chars
                candidate_labels,
                multi_class=True
            )

            # Extract scores
            labels = result["labels"]
            scores = result["scores"]

            sentiment_map = dict(zip(labels, scores))

            # Determine sentiment
            if sentiment_map["positive"] > sentiment_map["negative"]:
                sentiment = "positive"
                score = sentiment_map["positive"]
            elif sentiment_map["negative"] > sentiment_map["positive"]:
                sentiment = "negative"
                score = sentiment_map["negative"]
            else:
                sentiment = "neutral"
                score = sentiment_map["neutral"]

            return {
                "sentiment": sentiment,
                "score": float(score),
                "confidence": float(score),
                "details": sentiment_map
            }

        except Exception as e:
            logger.error(f"Failed to analyze sentiment: {e}")
            return {
                "sentiment": "neutral",
                "score": 0.0,
                "confidence": 0.0
            }

    def analyze_batch(self, texts: List[str]) -> List[Dict]:
        """Analyze sentiment for multiple texts."""
        results = []
        for text in texts:
            result = self.analyze_text(text)
            results.append(result)
        return results

    def analyze_news_article(self, title: str, description: str = None) -> Dict:
        """Analyze sentiment of a news article."""
        # Combine title and description
        text = title
        if description:
            text = f"{title}. {description}"

        result = self.analyze_text(text)

        # Convert sentiment to numeric score for database
        sentiment_scores = {
            "positive": 1.0,
            "neutral": 0.0,
            "negative": -1.0
        }

        result["sentiment_score"] = sentiment_scores.get(result["sentiment"], 0.0)

        return result

    def aggregate_sentiment(self, sentiments: List[Dict]) -> Dict:
        """Aggregate multiple sentiment scores."""
        if not sentiments:
            return {
                "avg_score": 0.0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "dominant_sentiment": "neutral"
            }

        scores = [s.get("sentiment_score", 0.0) for s in sentiments]
        positive = sum(1 for s in sentiments if s["sentiment"] == "positive")
        negative = sum(1 for s in sentiments if s["sentiment"] == "negative")
        neutral = sum(1 for s in sentiments if s["sentiment"] == "neutral")

        avg_score = np.mean(scores) if scores else 0.0

        # Determine dominant
        counts = {"positive": positive, "negative": negative, "neutral": neutral}
        dominant = max(counts, key=counts.get)

        return {
            "avg_score": float(avg_score),
            "positive_count": positive,
            "negative_count": negative,
            "neutral_count": neutral,
            "dominant_sentiment": dominant,
            "total_articles": len(sentiments)
        }


class KeywordSentimentAnalyzer:
    """Simple keyword-based sentiment analysis (fallback)."""

    def __init__(self, keyword_config: Dict = None):
        """Initialize with keyword config."""
        self.positive_keywords = keyword_config.get("positive", []) if keyword_config else [
            "Gewinn", "Übernahme", "Expansion", "Rekordumsatz", "Steigerung",
            "Wachstum", "Erfolg", "Innovation", "Partnerschaft", "Rekord"
        ]

        self.negative_keywords = keyword_config.get("negative", []) if keyword_config else [
            "Verlust", "Rückgang", "Rücktritt", "Warnung", "Insolvenz",
            "Krise", "Skandal", "Rückruf", "Klage", "Fehler"
        ]

    def analyze_text(self, text: str) -> Dict:
        """Simple keyword-based sentiment."""
        text_lower = text.lower()

        positive_count = sum(1 for kw in self.positive_keywords if kw.lower() in text_lower)
        negative_count = sum(1 for kw in self.negative_keywords if kw.lower() in text_lower)

        if positive_count > negative_count:
            sentiment = "positive"
        elif negative_count > positive_count:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        # Simple score calculation
        total = positive_count + negative_count
        if total > 0:
            score = (positive_count - negative_count) / total
        else:
            score = 0.0

        return {
            "sentiment": sentiment,
            "score": float(score),
            "positive_keywords": positive_count,
            "negative_keywords": negative_count
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    analyzer = SentimentAnalyzer()

    test_texts = [
        "SAP meldet Rekordumsatz und expandiert in neue Märkte",
        "Siemens warnt vor Gewinnrückgang und Krise in der Industrie",
        "Infineon präsentiert neue Produkte und Partnerschaften"
    ]

    results = analyzer.analyze_batch(test_texts)
    for text, result in zip(test_texts, results):
        print(f"Text: {text[:50]}...")
        print(f"Sentiment: {result['sentiment']} (Score: {result['score']:.2f})")
        print()
