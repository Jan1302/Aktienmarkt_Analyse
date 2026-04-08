"""Collect news from NewsAPI and Reddit."""

import requests
import praw
import logging
from datetime import datetime, timedelta
import sqlite3
import os

logger = logging.getLogger(__name__)

from database import get_db_connection, get_or_create_stock

class NewsAPICollector:
    """Collect news from NewsAPI."""

    def __init__(self):
        self.api_key = os.getenv("NEWSAPI_KEY")
        self.base_url = "https://newsapi.org/v2/everything"

        if not self.api_key:
            logger.warning("NEWSAPI_KEY not set in environment variables")

    def fetch_news(self, query, language="de", days_back=7):
        """Fetch news articles."""
        if not self.api_key:
            logger.error("API key not configured")
            return []

        from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")

        params = {
            "q": query,
            "language": language,
            "from": from_date,
            "sortBy": "publishedAt",
            "apiKey": self.api_key,
            "pageSize": 100
        }

        try:
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            articles = data.get("articles", [])

            logger.info(f"Fetched {len(articles)} articles for '{query}'")
            return articles

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch news: {e}")
            return []

    def fetch_news_for_stocks(self, tickers, language="de", days_back=7):
        """Fetch news for multiple stocks."""
        all_news = {}

        for ticker in tickers:
            # Remove .DE suffix for cleaner search
            clean_ticker = ticker.replace(".DE", "")
            news = self.fetch_news(clean_ticker, language=language, days_back=days_back)
            all_news[ticker] = news

        return all_news

    def save_news_to_db(self, stock_news, ticker_to_name_map):
        """Save news to database."""
        conn = get_db_connection()
        cursor = conn.cursor()

        saved_count = 0
        error_count = 0

        for ticker, articles in stock_news.items():
            try:
                stock_id = get_or_create_stock(
                    ticker,
                    ticker_to_name_map.get(ticker, ticker),
                    "UNKNOWN"
                )

                for article in articles:
                    try:
                        cursor.execute("""
                            INSERT OR IGNORE INTO news
                            (stock_id, title, description, url, source, published_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            stock_id,
                            article.get("title", "")[:500],
                            article.get("description", "")[:1000],
                            article.get("url", "")[:500],
                            article.get("source", {}).get("name", "Unknown")[:100],
                            article.get("publishedAt", "")
                        ))
                        saved_count += 1
                    except sqlite3.IntegrityError:
                        pass  # Article already exists

            except Exception as e:
                logger.error(f"Failed to save news for {ticker}: {e}")
                error_count += 1

        conn.commit()
        conn.close()

        logger.info(f"Saved {saved_count} news articles ({error_count} errors)")
        return saved_count, error_count


class RedditCollector:
    """Collect sentiment data from Reddit."""

    def __init__(self):
        self.client_id = os.getenv("REDDIT_CLIENT_ID")
        self.client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        self.user_agent = os.getenv("REDDIT_USER_AGENT", "AktienAnalysis:v1.0")

        if not self.client_id or not self.client_secret:
            logger.warning("Reddit credentials not fully configured")
            self.reddit = None
        else:
            try:
                self.reddit = praw.Reddit(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    user_agent=self.user_agent
                )
            except Exception as e:
                logger.error(f"Failed to initialize Reddit client: {e}")
                self.reddit = None

    def fetch_subreddit_posts(self, subreddit_name, query, limit=10):
        """Fetch posts from subreddit containing search query."""
        if not self.reddit:
            logger.warning("Reddit client not initialized")
            return []

        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []

            for post in subreddit.search(query, time_filter="week", limit=limit):
                posts.append({
                    "title": post.title,
                    "url": post.url,
                    "score": post.score,
                    "comments": post.num_comments,
                    "created_at": datetime.fromtimestamp(post.created_utc).isoformat(),
                    "subreddit": subreddit_name,
                    "text": post.selftext[:1000]
                })

            logger.info(f"Fetched {len(posts)} posts from r/{subreddit_name}")
            return posts

        except Exception as e:
            logger.error(f"Failed to fetch Reddit posts: {e}")
            return []

    def fetch_sentiment_for_stock(self, ticker, subreddits=None):
        """Fetch sentiment mentions for a stock across subreddits."""
        if not subreddits:
            subreddits = ["Finanzen", "Stocks", "Germany"]

        all_posts = {}

        for subreddit in subreddits:
            posts = self.fetch_subreddit_posts(subreddit, ticker, limit=20)
            all_posts[subreddit] = posts

        return all_posts


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test NewsAPI
    news_collector = NewsAPICollector()
    news = news_collector.fetch_news("SAP", language="de")
    print(f"Fetched {len(news)} news articles")

    # Test Reddit
    reddit_collector = RedditCollector()
    posts = reddit_collector.fetch_sentiment_for_stock("SAP")
    print(f"Fetched Reddit posts: {sum(len(p) for p in posts.values())} total")
