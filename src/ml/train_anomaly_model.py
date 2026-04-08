"""Training script for anomaly detection model."""

import logging
import sys
import json

sys.path.insert(0, "../../")

from anomaly_detector import AnomalyDetector
from database import init_db

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

def train_model_from_config():
    """Train model using stocks from config."""
    try:
        # Load stock list from config
        with open("config/stock_list.json", "r") as f:
            config = json.load(f)

        # Combine all stocks
        all_stocks = (
            config.get("mdax", []) +
            config.get("sdax", []) +
            config.get("tecdax", [])
        )

        logger.info(f"Training model on {len(all_stocks)} stocks...")

        # Initialize and train detector
        detector = AnomalyDetector()

        # Train on 2 years of historical data
        success = detector.train_model(all_stocks, lookback_days=730)

        if success:
            logger.info("✅ Model training completed successfully!")
            logger.info(f"Model saved to: data/models/anomaly_detector.pkl")
            return True
        else:
            logger.error("❌ Model training failed")
            return False

    except Exception as e:
        logger.error(f"❌ Error during training: {e}")
        return False

if __name__ == "__main__":
    print("\n🚀 Anomaly Detector Model Training\n")

    # Initialize database first
    print("1. Initializing database...")
    init_db()
    print("   ✅ Database ready\n")

    # Train model
    print("2. Training anomaly detection model...")
    success = train_model_from_config()

    if success:
        print("\n✅ Training complete! Model is ready for use.\n")
        sys.exit(0)
    else:
        print("\n❌ Training failed. Check logs above.\n")
        sys.exit(1)
