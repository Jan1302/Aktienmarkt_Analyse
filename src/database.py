"""Database initialization and schema management."""

import sqlite3
import os
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.getenv("DB_PATH", "data/aktien.db")

# SQL Schema
SCHEMA = """
-- Stocks table
CREATE TABLE IF NOT EXISTS stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT UNIQUE NOT NULL,
    name TEXT,
    index_name TEXT,  -- MDAX, SDAX, TECDAX
    sector TEXT,
    country TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Quote history
CREATE TABLE IF NOT EXISTS quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_id INTEGER NOT NULL,
    date DATE NOT NULL,
    open REAL,
    close REAL,
    high REAL,
    low REAL,
    volume INTEGER,
    adj_close REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (stock_id) REFERENCES stocks(id),
    UNIQUE(stock_id, date)
);

-- News data
CREATE TABLE IF NOT EXISTS news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    url TEXT UNIQUE,
    source TEXT,
    published_at TIMESTAMP,
    sentiment_score REAL,  -- -1 to 1
    sentiment_label TEXT,  -- positive, neutral, negative
    impact_score REAL,  -- 0 to 10
    impact_category TEXT,  -- earnings, merger, regulation, etc.
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (stock_id) REFERENCES stocks(id),
    INDEX idx_stock_date (stock_id, published_at)
);

-- Anomalies
CREATE TABLE IF NOT EXISTS anomalies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_id INTEGER NOT NULL,
    detection_date DATE NOT NULL,
    anomaly_type TEXT,  -- volume_spike, volatility_spike, price_gap, etc.
    anomaly_score REAL,  -- 0 to 100
    details JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (stock_id) REFERENCES stocks(id),
    UNIQUE(stock_id, detection_date, anomaly_type)
);

-- Xetra Flow data
CREATE TABLE IF NOT EXISTS xetra_flows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_id INTEGER NOT NULL,
    transaction_date DATE NOT NULL,
    transaction_type TEXT,  -- BUY, SELL
    volume BIGINT,
    price REAL,
    is_insider BOOLEAN DEFAULT 0,
    is_institutional BOOLEAN DEFAULT 0,
    description TEXT,
    source TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (stock_id) REFERENCES stocks(id),
    INDEX idx_stock_date (stock_id, transaction_date)
);

-- Daily Reports
CREATE TABLE IF NOT EXISTS daily_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date DATE UNIQUE NOT NULL,
    total_stocks_analyzed INTEGER,
    anomalies_detected INTEGER,
    top_sentiment_positive TEXT,  -- JSON array of tickers
    top_sentiment_negative TEXT,  -- JSON array of tickers
    top_anomalies TEXT,  -- JSON array of anomaly info
    report_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for performance
CREATE INDEX IF NOT EXISTS idx_quotes_date ON quotes(date);
CREATE INDEX IF NOT EXISTS idx_news_published ON news(published_at);
CREATE INDEX IF NOT EXISTS idx_stocks_index ON stocks(index_name);
"""

def init_db():
    """Initialize database with schema."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Execute schema
        cursor.executescript(SCHEMA)

        conn.commit()
        conn.close()

        logger.info(f"Database initialized at {DB_PATH}")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return False

def get_db_connection():
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Return results as dictionaries
    return conn

def insert_stock(ticker, name, index_name, sector="Unknown", country="DE"):
    """Insert a new stock."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO stocks (ticker, name, index_name, sector, country)
            VALUES (?, ?, ?, ?, ?)
        """, (ticker, name, index_name, sector, country))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        logger.warning(f"Stock {ticker} already exists")
        return None
    finally:
        conn.close()

def get_or_create_stock(ticker, name, index_name):
    """Get stock or create if doesn't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM stocks WHERE ticker = ?", (ticker,))
    result = cursor.fetchone()

    if result:
        return result['id']
    else:
        cursor.execute("""
            INSERT INTO stocks (ticker, name, index_name, sector, country)
            VALUES (?, ?, ?, ?, ?)
        """, (ticker, name, index_name, "Unknown", "DE"))
        conn.commit()
        stock_id = cursor.lastrowid
        conn.close()
        return stock_id

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully!")
