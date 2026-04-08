# Data Sources — Dokumentation

## 📊 Alle verwendeten APIs & Quellen

### 1. **Yahoo Finance (yfinance)**

**URL:** https://yfinance.readthedocs.io/
**Library:** `yfinance`

**Daten:**
- OHLCV Daten (Open, High, Low, Close, Volume)
- Historische Daten (unbegrenzt zurück)
- Adjusted Close (Split/Dividend bereinigt)

**Rate Limits:** Keine (kostenlos)

**Authentifizierung:** Keine erforderlich

**Beispiel:**
```python
import yfinance as yf
data = yf.download("SAP.DE", start="2024-01-01", end="2026-04-07")
```

**Stocks:**
```
MDax:   SAP.DE, SIE.DE, IFX.DE, ALV.DE, DAI.DE, BMW.DE, ...
SDAx:   UTDI.DE, EXS.DE, ADS.DE, PUM.DE, ZAL.DE, ...
TecDAx: SAP.DE, DHER.DE, 1COV.DE, SHL.DE, OTCO.DE, ...
```

**Zuverlässigkeit:** ⭐⭐⭐⭐⭐ (Sehr gut, Yahoo ist etabliert)

---

### 2. **NewsAPI**

**URL:** https://newsapi.org/
**Library:** `newsapi` (pip install newsapi)

**Daten:**
- News Headlines mit Beschreibung
- Publikationsdatum
- Quelle (Zeitung, Website)
- URL zum vollständigen Artikel

**Rate Limits (Free Tier):**
- 100 requests/day
- 3 requests/minute

**Authentifizierung:** API-Key erforderlich

**Setup:**
1. Gehe zu https://newsapi.org/
2. Registriere dich (kostenlos)
3. Kopiere API-Key
4. Speichere in `.env`: `NEWSAPI_KEY=xxx`

**Beispiel:**
```python
from newsapi import NewsApiClient
newsapi = NewsApiClient(api_key="xxx")
articles = newsapi.get_everything(
    q="SAP",
    language="de",
    sort_by="publishedAt",
    page_size=100
)
```

**Languages:** German (de), English (en), und weitere

**Zuverlässigkeit:** ⭐⭐⭐⭐ (Gut, aber API-Limits)

**Kosten:** Kostenlos (100/Tag), Paid Plans ab $49/Monat für 500/Tag

---

### 3. **Reddit API (PRAW)**

**URL:** https://www.reddit.com/dev/api/
**Library:** `praw`

**Daten:**
- Posts aus Subreddits
- Kommentare
- Upvotes/Engagement-Scores
- Timestamps

**Rate Limits:**
- ~60 requests/minute (sehr großzügig)

**Authentifizierung:** OAuth erforderlich

**Setup:**
1. Gehe zu https://www.reddit.com/prefs/apps
2. Erstelle "Authorized application"
3. Wähle "Script" (für CLI tools)
4. Speichere in `.env`:
   ```
   REDDIT_CLIENT_ID=xxx
   REDDIT_CLIENT_SECRET=xxx
   REDDIT_USER_AGENT=AktienAnalysis:v1.0
   ```

**Beispiel:**
```python
import praw
reddit = praw.Reddit(
    client_id="xxx",
    client_secret="xxx",
    user_agent="AktienAnalysis:v1.0"
)
posts = reddit.subreddit("Finanzen").search("SAP", time_filter="week")
```

**Subreddits:**
- r/Finanzen (German)
- r/Stocks (English)
- r/Germany (Mixed)

**Zuverlässigkeit:** ⭐⭐⭐⭐⭐ (Sehr zuverlässig, großzügige Limits)

**Kosten:** Kostenlos

---

### 4. **Xetra / Deutsche Börse**

**URL (1):** https://www.xetra.com/ (Public Data)
**URL (2):** https://www.bafin.de/ (Insider Transactions)

**Daten:**
- Large Transactions (>5% Volumen)
- Insider Transactions (Director Dealings)
- Institutional Flows
- Order Book Imbalances

**Rate Limits:** Keine (öffentliche Daten)

**Authentifizierung:** Keine erforderlich

**Integration:** Via Web-Scraping oder FTP (In Development)

**Zuverlässigkeit:** ⭐⭐⭐⭐ (Offiziell, aber komplexe Integration)

**Kosten:** Kostenlos

---

### 5. **HuggingFace (Transformers)**

**URL:** https://huggingface.co/

**Modelle:**
- `facebook/bart-large-mnli` — Zero-shot Classification (Sentiment)
- `distilbert-base-uncased-finetuned-sst-2-english` — English Sentiment

**Library:** `transformers`

**Download:** Automatisch beim ersten Einsatz

**Größe:** ~1-2 GB (einmaliger Download)

**Hardware:** GPU optional (CPU funktioniert auch)

**Beispiel:**
```python
from transformers import pipeline
classifier = pipeline("zero-shot-classification")
result = classifier("Positive news", ["positive", "negative", "neutral"])
```

**Zuverlässigkeit:** ⭐⭐⭐⭐⭐ (Meta/Facebook, sehr stabil)

**Kosten:** Kostenlos (Offline nach Download)

---

## 🔄 Data Flow & Scheduling

### Täglich 06:00 UTC

```
06:00 - 06:03  → yfinance: Hole Tages-Quotes (schnell)
06:03 - 06:06  → NewsAPI: Hole News (3 req/min Limit beachten)
06:06 - 06:08  → Reddit: Hole Posts (großzügige Limits)
06:08 - 06:10  → Xetra: Hole Flow-Daten (optional, noch in Entwicklung)
06:10 - 06:13  → BERT/Transformers: Sentiment Analysis (lokal)
06:13 - 06:18  → Isolation Forest: Anomaly Detection (lokal)
06:18 - 06:19  → HTML Generation (lokal)
06:19 - 06:20  → Report speichern

Total: ~20 Minuten
```

---

## ⚙️ Konfiguration

### `.env` Datei

```env
# NewsAPI
NEWSAPI_KEY=sk_test_4eC39HqLyjWDarhtT1zdp7f

# Reddit
REDDIT_CLIENT_ID=xxx
REDDIT_CLIENT_SECRET=xxx
REDDIT_USER_AGENT=python:AktienAnalysis:v1.0

# Optional: Twitter (wenn API verfügbar)
# TWITTER_BEARER_TOKEN=xxx

# Database
DB_PATH=data/aktien.db

# Logging
LOG_LEVEL=INFO

# Scheduling
RUN_HOUR=6
RUN_MINUTE=0
RUN_TIMEZONE=UTC

# Data Retention
DATA_RETENTION_DAYS=365
```

---

## 📈 API Limits & Capacity

| Source | Limit | Frequency | Total/Day | Notes |
|--------|-------|-----------|-----------|-------|
| yfinance | ∞ | 1x/Tag | N/A | Keine Limits |
| NewsAPI | 100/Tag | 3/min | 100 | Free Tier (50 stocks → 2 stocks) |
| Reddit | 60/min | N/A | 86,400+ | Sehr großzügig |
| Xetra | ∞ | 1x/Tag | N/A | Public Data |
| Transformers | ∞ | N/A | ∞ | Local (keine API) |

---

## 🔐 API Key Management

### Sicherheit

✅ **DO:**
- Keys in `.env` speichern (local only)
- `.env` in `.gitignore`
- Regelmäßig Keys rotieren

❌ **DON'T:**
- Keys in Code hardcoden
- Keys in Git committen
- Keys in Logs schreiben

### Rotation

```bash
# NewsAPI: Neue Keys generieren via https://newsapi.org/account
# Reddit: Neue App erstellen via https://www.reddit.com/prefs/apps
# Dann .env updaten und System neu starten
```

---

## 🛠️ Fallback-Optionen

Falls eine API ausfällt:

| Primary | Fallback |
|---------|----------|
| NewsAPI → | Google News (komplexer) |
| Reddit → | Twitter (kostenpflichtig) |
| yfinance → | Alpha Vantage (begrenzt) |
| Transformers → | Keyword-basiert (simpel) |

---

## 📊 Datenqualität

### Genauigkeit

| Source | Accuracy | Notes |
|--------|----------|-------|
| yfinance | ⭐⭐⭐⭐⭐ | Official data, validated |
| NewsAPI | ⭐⭐⭐⭐ | Reliable, aber Filter nötig |
| Reddit | ⭐⭐⭐ | Sentiment-Bias möglich |
| Transformers | ⭐⭐⭐⭐ | Pre-trained, reliable |

### Latenz

| Source | Latenz | Impact |
|--------|--------|--------|
| yfinance | ~5 min | EOD Quotes |
| NewsAPI | ~30 min | News-Delay |
| Reddit | ~1 hour | Social-Lag |
| Transformers | 0 ms | Local |

---

## 🚀 Future Data Sources

1. **Crypto Exchanges** (Binance, Kraken)
2. **Options Data** (Eurex)
3. **ESG Scores** (MSCI, Sustainalytics)
4. **Macroeconomic** (ECB, Bundesbank)
5. **Earnings Transcripts** (Seeking Alpha)
6. **Insider Trading** (SEC EDGAR alternative)

---

**Last Updated:** 2026-04-07
**Next Review:** 2026-05-07
