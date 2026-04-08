# Aktienmarkt-Analyse System 📊

Ein automatisiertes System zur Analyse deutscher Aktien (MDax, SDAx, TecDAx) mit täglichen Reports.

## 🎯 Features

1. **Sentiment-Intelligence** — News + Reddit Sentiment-Analyse
2. **Xetra Flow Tracking** — Insider & Institutional Movements
3. **Anomaly Detection (ML)** — Isolation Forest für ungewöhnliche Patterns
4. **News-Impact Analysis** — Automatisches Scoring von News-Effekten

## 🏗️ Projektstruktur

```
Aktien-2/
├── data/              # Daten (raw, processed, models)
├── src/               # Python-Code
│   ├── collectors/    # Datensammlung
│   ├── analyzers/     # Analysen
│   ├── ml/            # Machine Learning
│   └── generators/    # HTML-Reports
├── config/            # Konfigurationsdateien
├── logs/              # Tägliche Läufe & Fehler
├── output/            # HTML-Reports
└── docs/              # Dokumentation
```

## 🚀 Quick Start

### 1. Setup
```bash
# Abhängigkeiten installieren
pip install -r requirements.txt

# Umgebungsvariablen
cp .env.example .env
# Füge deine API-Keys ein:
# - NEWSAPI_KEY (von https://newsapi.org)
# - REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET
```

### 2. Datenbank initialisieren
```bash
python -c "from src.database import init_db; init_db()"
```

### 3. Initiale Daten sammeln
```bash
python -m src.collectors.quote_collector
```

## 📚 Dokumentation

- **[Architektur](docs/architecture.md)** — System-Übersicht
- **[Datenquellen](docs/data_sources.md)** — APIs & Rate Limits
- **[API-Dokumentation](docs/api.md)** — Detaillierte Referenz

## 🔄 Täglicher Workflow

Das System läuft täglich um **06:00 UTC (08:00 CET)**:

1. **Data Collection** — Quotes, News, Xetra-Daten
2. **Analysis** — Sentiment, Anomalies, Impact
3. **Report Generation** — HTML-Report mit Eingabefelder
4. **Output** — `output/reports/YYYY-MM-DD.html`

## 📋 Zwischenstände

Alle Läufe werden geloggt in:
```
logs/daily_runs/YYYY-MM-DD_*.log
logs/errors/YYYY-MM-DD.log
```

## 🛠️ Development

### Testing
```bash
pytest tests/
```

### Logs
```bash
tail -f logs/daily_runs/
```

## 📝 Phase-Status

- ✅ **Phase 1**: Projekt-Setup & Dateninfrastruktur
- ⏳ **Phase 2**: Sentiment & Flow Analysis
- ⏳ **Phase 3**: ML Anomaly Detection
- ⏳ **Phase 4**: News-Impact Analysis
- ⏳ **Phase 5**: HTML Report Generator
- ⏳ **Phase 6**: Orchestrierung & Scheduling
- ⏳ **Phase 7**: Dokumentation & Testing

## 📞 Support

Siehe: `.claude/plans/wise-popping-token.md` für detaillierten Implementierungsplan.
