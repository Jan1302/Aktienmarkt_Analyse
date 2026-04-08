"""Anomaly detection using ML models."""

import logging
import numpy as np
import pandas as pd
import pickle
import os
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import json

logger = logging.getLogger(__name__)

from database import get_db_connection, get_or_create_stock

class AnomalyDetector:
    """Detect anomalies in stock trading patterns using Isolation Forest."""

    def __init__(self, model_path="data/models/anomaly_detector.pkl"):
        self.model_path = model_path
        self.scaler = None
        self.model = None
        self.feature_names = [
            "daily_return",
            "volume_change",
            "volatility",
            "price_gap"
        ]

        # Try to load existing model
        self.load_model()

    def extract_features(self, ticker, days=20):
        """Extract features for anomaly detection."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get stock ID
        cursor.execute("SELECT id FROM stocks WHERE ticker = ?", (ticker,))
        result = cursor.fetchone()

        if not result:
            logger.warning(f"Stock {ticker} not found")
            conn.close()
            return None

        stock_id = result["id"]

        # Get recent quotes
        cursor.execute("""
            SELECT date, open, close, high, low, volume
            FROM quotes
            WHERE stock_id = ?
            ORDER BY date DESC
            LIMIT ?
        """, (stock_id, days))

        quotes = cursor.fetchall()
        conn.close()

        if len(quotes) < 2:
            return None

        quotes = list(reversed(quotes))

        features_list = []

        for i in range(1, len(quotes)):
            curr = quotes[i]
            prev = quotes[i - 1]

            # Daily return (%)
            if prev["close"] > 0:
                daily_return = ((curr["close"] - prev["close"]) / prev["close"]) * 100
            else:
                daily_return = 0

            # Volume change (%)
            if prev["volume"] > 0:
                volume_change = ((curr["volume"] - prev["volume"]) / prev["volume"]) * 100
            else:
                volume_change = 0

            # Volatility (High-Low range)
            volatility = ((curr["high"] - curr["low"]) / curr["close"]) * 100

            # Price gap (Open-Close gap)
            price_gap = abs((curr["open"] - curr["close"]) / curr["close"]) * 100

            features_list.append({
                "date": curr["date"],
                "daily_return": daily_return,
                "volume_change": volume_change,
                "volatility": volatility,
                "price_gap": price_gap
            })

        return features_list

    def prepare_features_array(self, features_list):
        """Convert feature list to numpy array."""
        if not features_list:
            return None

        data = np.array([
            [
                f["daily_return"],
                f["volume_change"],
                f["volatility"],
                f["price_gap"]
            ]
            for f in features_list
        ])

        return data

    def detect_anomalies(self, ticker, contamination=0.1):
        """Detect anomalies for a single stock."""
        features_list = self.extract_features(ticker, days=20)

        if not features_list or len(features_list) < 2:
            logger.warning(f"Not enough data for {ticker}")
            return {"ticker": ticker, "anomalies": [], "score": 0.0}

        X = self.prepare_features_array(features_list)

        if self.model is None:
            # Use local training if no model loaded
            logger.warning(f"No pre-trained model available, using local training for {ticker}")
            model = IsolationForest(contamination=contamination, random_state=42)
            X_scaled = StandardScaler().fit_transform(X)
            model.fit(X_scaled)
            scores = model.decision_function(X_scaled)
            predictions = model.predict(X_scaled)
        else:
            # Use pre-trained model
            X_scaled = self.scaler.transform(X)
            scores = self.model.decision_function(X_scaled)
            predictions = self.model.predict(X_scaled)

        # Convert scores to 0-100 scale
        anomaly_scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-8) * 100

        anomalies = []

        for i, (features, score, pred) in enumerate(zip(features_list, anomaly_scores, predictions)):
            if pred == -1:  # Anomaly detected
                anomaly_type = self._classify_anomaly(features)

                anomalies.append({
                    "date": features["date"],
                    "score": float(score),
                    "type": anomaly_type,
                    "details": {
                        "daily_return": float(features["daily_return"]),
                        "volume_change": float(features["volume_change"]),
                        "volatility": float(features["volatility"]),
                        "price_gap": float(features["price_gap"])
                    }
                })

        return {
            "ticker": ticker,
            "anomalies": anomalies,
            "avg_score": float(np.mean(anomaly_scores)),
            "max_score": float(np.max(anomaly_scores))
        }

    def _classify_anomaly(self, features):
        """Classify type of anomaly."""
        if abs(features["volume_change"]) > 50:
            return "volume_spike"
        elif abs(features["volatility"]) > 5:
            return "volatility_spike"
        elif abs(features["daily_return"]) > 5:
            return "price_gap"
        else:
            return "unusual_pattern"

    def detect_batch(self, tickers):
        """Detect anomalies for multiple stocks."""
        results = {}

        for ticker in tickers:
            result = self.detect_anomalies(ticker)
            results[ticker] = result

        return results

    def train_model(self, tickers, lookback_days=730):
        """Train anomaly detection model on historical data."""
        logger.info(f"Training anomaly detector on {len(tickers)} stocks ({lookback_days} days)")

        all_features = []

        for ticker in tickers:
            features = self.extract_features(ticker, days=lookback_days)
            if features:
                X = self.prepare_features_array(features)
                all_features.append(X)

        if not all_features:
            logger.error("No features available for training")
            return False

        # Combine all features
        X_combined = np.vstack(all_features)

        # Scale features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X_combined)

        # Train Isolation Forest
        self.model = IsolationForest(
            contamination=0.1,
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        )

        self.model.fit(X_scaled)

        # Save model
        self.save_model()

        logger.info(f"Model trained and saved to {self.model_path}")
        return True

    def save_model(self):
        """Save trained model to disk."""
        if self.model is None or self.scaler is None:
            logger.warning("No model to save")
            return

        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)

            with open(self.model_path, "wb") as f:
                pickle.dump({
                    "model": self.model,
                    "scaler": self.scaler,
                    "feature_names": self.feature_names
                }, f)

            logger.info(f"Model saved to {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to save model: {e}")

    def load_model(self):
        """Load pre-trained model from disk."""
        if not os.path.exists(self.model_path):
            logger.info(f"No pre-trained model found at {self.model_path}")
            return False

        try:
            with open(self.model_path, "rb") as f:
                data = pickle.load(f)

            self.model = data["model"]
            self.scaler = data["scaler"]
            self.feature_names = data.get("feature_names", self.feature_names)

            logger.info(f"Model loaded from {self.model_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

    def save_anomalies_to_db(self, results):
        """Save detected anomalies to database."""
        conn = get_db_connection()
        cursor = conn.cursor()

        saved_count = 0

        for ticker, result in results.items():
            try:
                cursor.execute("SELECT id FROM stocks WHERE ticker = ?", (ticker,))
                stock = cursor.fetchone()

                if not stock:
                    continue

                stock_id = stock["id"]

                for anomaly in result["anomalies"]:
                    try:
                        cursor.execute("""
                            INSERT OR IGNORE INTO anomalies
                            (stock_id, detection_date, anomaly_type, anomaly_score, details)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            stock_id,
                            anomaly["date"],
                            anomaly["type"],
                            anomaly["score"],
                            json.dumps(anomaly["details"])
                        ))
                        saved_count += 1
                    except Exception as e:
                        logger.error(f"Failed to save anomaly: {e}")

            except Exception as e:
                logger.error(f"Failed to process {ticker}: {e}")

        conn.commit()
        conn.close()

        logger.info(f"Saved {saved_count} anomalies to database")
        return saved_count


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    detector = AnomalyDetector()

    # Would need real data for training
    print("Anomaly Detector ready for testing")
