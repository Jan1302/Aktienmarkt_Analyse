"""Generate interactive HTML reports."""

import logging
import json
from datetime import datetime
from jinja2 import Template
from database import get_db_connection

logger = logging.getLogger(__name__)

class HTMLReportGenerator:
    """Generate interactive HTML reports."""

    def __init__(self, output_dir="output/reports"):
        self.output_dir = output_dir
        self.css_style = self._get_css()
        self.js_script = self._get_javascript()

    def generate_report(self, report_date=None):
        """Generate complete HTML report."""
        if report_date is None:
            report_date = datetime.now().strftime("%Y-%m-%d")

        logger.info(f"Generating report for {report_date}")

        # Get data
        data = self._prepare_report_data(report_date)

        # Build HTML
        html = self._build_html_structure(data, report_date)

        # Save
        filename = f"{self.output_dir}/report_{report_date}.html"
        self._save_html(html, filename)

        logger.info(f"Report saved to {filename}")
        return filename

    def _prepare_report_data(self, report_date):
        """Prepare data for report."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get top anomalies
        cursor.execute("""
            SELECT s.ticker, a.anomaly_type, a.anomaly_score, a.detection_date
            FROM anomalies a
            JOIN stocks s ON a.stock_id = s.id
            WHERE a.detection_date = ?
            ORDER BY a.anomaly_score DESC
            LIMIT 10
        """, (report_date,))
        anomalies = cursor.fetchall()

        # Get sentiment summary
        cursor.execute("""
            SELECT
                s.ticker,
                AVG(n.sentiment_score) as avg_sentiment,
                COUNT(n.id) as article_count
            FROM news n
            JOIN stocks s ON n.stock_id = s.id
            WHERE DATE(n.published_at) = ?
            GROUP BY s.id
            ORDER BY avg_sentiment DESC
            LIMIT 20
        """, (report_date,))
        sentiment_data = cursor.fetchall()

        # Get high impact news
        cursor.execute("""
            SELECT s.ticker, n.title, n.impact_score, n.sentiment_score, n.impact_category
            FROM news n
            JOIN stocks s ON n.stock_id = s.id
            WHERE DATE(n.published_at) = ? AND n.impact_score > 6
            ORDER BY n.impact_score DESC
            LIMIT 15
        """, (report_date,))
        high_impact_news = cursor.fetchall()

        conn.close()

        return {
            "report_date": report_date,
            "generation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "anomalies": [dict(row) for row in anomalies],
            "sentiment": [dict(row) for row in sentiment_data],
            "high_impact_news": [dict(row) for row in high_impact_news]
        }

    def _build_html_structure(self, data, report_date):
        """Build complete HTML structure."""
        html_template = f"""
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Aktienmarkt-Analyse Report — {report_date}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
{self.css_style}
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <header class="header">
            <h1>📊 Aktienmarkt-Analyse Report</h1>
            <p class="subtitle">Sentiment • Anomalies • News Impact</p>
            <div class="report-meta">
                <span>Report-Datum: <strong>{report_date}</strong></span>
                <span>Generiert: <strong>{data['generation_time']}</strong></span>
            </div>
        </header>

        <!-- Navigation -->
        <nav class="nav-tabs">
            <button class="tab-button active" onclick="switchTab('overview')">📈 Übersicht</button>
            <button class="tab-button" onclick="switchTab('sentiment')">💭 Sentiment</button>
            <button class="tab-button" onclick="switchTab('anomalies')">⚠️ Anomalien</button>
            <button class="tab-button" onclick="switchTab('news')">📰 High-Impact News</button>
            <button class="tab-button" onclick="switchTab('tools')">🔧 Tools</button>
        </nav>

        <!-- Tab: Overview -->
        <div id="overview" class="tab-content active">
            <div class="card">
                <h2>🎯 Übersicht</h2>
                <div class="metrics">
                    <div class="metric">
                        <h3>Analysen</h3>
                        <p class="metric-value">{len(data['sentiment'])}</p>
                        <p class="metric-label">Aktien analysiert</p>
                    </div>
                    <div class="metric">
                        <h3>Anomalien</h3>
                        <p class="metric-value">{len(data['anomalies'])}</p>
                        <p class="metric-label">Ungewöhnlich</p>
                    </div>
                    <div class="metric">
                        <h3>High-Impact</h3>
                        <p class="metric-value">{len(data['high_impact_news'])}</p>
                        <p class="metric-label">News (Score > 6)</p>
                    </div>
                </div>
            </div>
        </div>

        <!-- Tab: Sentiment -->
        <div id="sentiment" class="tab-content">
            <div class="card">
                <h2>💭 Sentiment-Übersicht (Top 20)</h2>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Ticker</th>
                            <th onclick="sortTable(0)">Sentiment ⬆️</th>
                            <th onclick="sortTable(1)">Artikel</th>
                        </tr>
                    </thead>
                    <tbody id="sentiment-table">
"""
        for sentiment in data['sentiment']:
            sentiment_color = "positive" if sentiment['avg_sentiment'] > 0.3 else ("negative" if sentiment['avg_sentiment'] < -0.3 else "neutral")
            html_template += f"""
                        <tr class="{sentiment_color}">
                            <td><strong>{sentiment['ticker']}</strong></td>
                            <td>{sentiment['avg_sentiment']:.2f}</td>
                            <td>{sentiment['article_count']}</td>
                        </tr>
"""
        html_template += """
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Tab: Anomalies -->
        <div id="anomalies" class="tab-content">
            <div class="card">
                <h2>⚠️ Anomalien Erkannt</h2>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Ticker</th>
                            <th>Typ</th>
                            <th>Score</th>
                            <th>Datum</th>
                        </tr>
                    </thead>
                    <tbody>
"""
        for anomaly in data['anomalies']:
            html_template += f"""
                        <tr class="anomaly">
                            <td><strong>{anomaly['ticker']}</strong></td>
                            <td>{anomaly['anomaly_type']}</td>
                            <td><span class="score">{anomaly['anomaly_score']:.1f}</span></td>
                            <td>{anomaly['detection_date']}</td>
                        </tr>
"""
        html_template += """
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Tab: High-Impact News -->
        <div id="news" class="tab-content">
            <div class="card">
                <h2>📰 High-Impact News (Score > 6)</h2>
                <div class="news-list">
"""
        for news in data['high_impact_news']:
            impact_color = "very-high" if news['impact_score'] > 8 else ("high" if news['impact_score'] > 6 else "medium")
            html_template += f"""
                    <div class="news-item {impact_color}">
                        <div class="news-header">
                            <span class="ticker">{news['ticker']}</span>
                            <span class="category">{news['impact_category']}</span>
                            <span class="impact-score">Impact: {news['impact_score']:.1f}/10</span>
                        </div>
                        <p class="news-title">{news['title']}</p>
                        <div class="news-sentiment">
                            Sentiment: <strong>{news['sentiment_score']:+.2f}</strong>
                        </div>
                    </div>
"""
        html_template += """
                </div>
            </div>
        </div>

        <!-- Tab: Tools -->
        <div id="tools" class="tab-content">
            <div class="card">
                <h2>🔧 Analysen-Tools</h2>

                <div class="tool-section">
                    <h3>Stock-Vergleich</h3>
                    <div class="form-group">
                        <input type="text" id="ticker1" placeholder="Ticker 1 (z.B. SAP.DE)" class="form-input">
                        <input type="text" id="ticker2" placeholder="Ticker 2 (z.B. SIE.DE)" class="form-input">
                        <button onclick="compareStocks()" class="btn">Vergleichen</button>
                    </div>
                    <div id="comparison-result"></div>
                </div>

                <div class="tool-section">
                    <h3>Sentiment-Zeitraum</h3>
                    <div class="form-group">
                        <input type="text" id="ticker-sentiment" placeholder="Ticker (z.B. SAP.DE)" class="form-input">
                        <select id="days-select" class="form-input">
                            <option value="7">Letzte 7 Tage</option>
                            <option value="30">Letzte 30 Tage</option>
                            <option value="90">Letzte 90 Tage</option>
                        </select>
                        <button onclick="viewSentimentTrend()" class="btn">Trend anzeigen</button>
                    </div>
                    <div id="sentiment-trend"></div>
                </div>

                <div class="tool-section">
                    <h3>Daten exportieren</h3>
                    <button onclick="exportAsCSV()" class="btn btn-secondary">📥 Als CSV</button>
                    <button onclick="exportAsJSON()" class="btn btn-secondary">📥 Als JSON</button>
                    <button onclick="downloadPDF()" class="btn btn-secondary">📥 Als PDF</button>
                </div>
            </div>
        </div>

        <!-- Footer -->
        <footer class="footer">
            <p>Aktienmarkt-Analyse System • Täglich aktualisiert</p>
            <p>Disclaimer: Keine Investitionsempfehlung. Nur zu Analysezwecken.</p>
        </footer>
    </div>

    <script>
{self.js_script}
    </script>
</body>
</html>
"""
        return html_template

    def _get_css(self):
        """Get CSS styles."""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .subtitle {
            font-size: 1.2em;
            opacity: 0.9;
            margin-bottom: 15px;
        }

        .report-meta {
            display: flex;
            justify-content: center;
            gap: 30px;
            font-size: 0.95em;
        }

        .nav-tabs {
            display: flex;
            background: #f8f9fa;
            border-bottom: 2px solid #e9ecef;
            flex-wrap: wrap;
        }

        .tab-button {
            flex: 1;
            padding: 15px;
            background: none;
            border: none;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s;
            border-bottom: 3px solid transparent;
            min-width: 120px;
        }

        .tab-button:hover {
            background: #e9ecef;
        }

        .tab-button.active {
            color: #667eea;
            border-bottom: 3px solid #667eea;
            font-weight: bold;
        }

        .tab-content {
            display: none;
            padding: 30px;
            animation: fadeIn 0.3s;
        }

        .tab-content.active {
            display: block;
        }

        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        .card {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 25px;
            margin-bottom: 20px;
        }

        .card h2 {
            margin-bottom: 15px;
            color: #667eea;
        }

        .metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
        }

        .metric {
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }

        .metric h3 {
            color: #667eea;
            margin-bottom: 10px;
        }

        .metric-value {
            font-size: 2.5em;
            font-weight: bold;
            color: #667eea;
        }

        .metric-label {
            color: #6c757d;
            font-size: 0.9em;
        }

        .data-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }

        .data-table th {
            background: #667eea;
            color: white;
            padding: 12px;
            text-align: left;
            cursor: pointer;
        }

        .data-table td {
            padding: 12px;
            border-bottom: 1px solid #e9ecef;
        }

        .data-table tr:hover {
            background: #f8f9fa;
        }

        .data-table tr.positive { background-color: #d4edda; }
        .data-table tr.negative { background-color: #f8d7da; }
        .data-table tr.neutral { background-color: #fff3cd; }
        .data-table tr.anomaly { background-color: #f8f9fa; }

        .score {
            background: #667eea;
            color: white;
            padding: 4px 8px;
            border-radius: 4px;
            font-weight: bold;
        }

        .news-list {
            display: grid;
            gap: 15px;
        }

        .news-item {
            background: white;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }

        .news-item.very-high { border-left-color: #dc3545; }
        .news-item.high { border-left-color: #ff9900; }

        .news-header {
            display: flex;
            gap: 10px;
            margin-bottom: 10px;
            flex-wrap: wrap;
        }

        .ticker {
            background: #667eea;
            color: white;
            padding: 4px 8px;
            border-radius: 4px;
            font-weight: bold;
        }

        .category {
            background: #e9ecef;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.9em;
        }

        .impact-score {
            margin-left: auto;
            font-weight: bold;
            color: #667eea;
        }

        .news-title {
            font-weight: 500;
            margin: 10px 0;
        }

        .tool-section {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }

        .tool-section h3 {
            color: #667eea;
            margin-bottom: 15px;
        }

        .form-group {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }

        .form-input {
            flex: 1;
            min-width: 150px;
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 4px;
        }

        .btn {
            padding: 10px 20px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s;
        }

        .btn:hover {
            background: #764ba2;
        }

        .btn-secondary {
            background: #6c757d;
        }

        .btn-secondary:hover {
            background: #5a6268;
        }

        .footer {
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            color: #6c757d;
            border-top: 1px solid #e9ecef;
        }

        @media (max-width: 768px) {
            .header h1 { font-size: 1.8em; }
            .metric { min-width: 100%; }
            .tab-button { min-width: 100%; }
        }
        """

    def _get_javascript(self):
        """Get JavaScript code."""
        return """
        function switchTab(tabName) {
            // Hide all tabs
            const tabs = document.querySelectorAll('.tab-content');
            tabs.forEach(tab => tab.classList.remove('active'));

            // Remove active from buttons
            const buttons = document.querySelectorAll('.tab-button');
            buttons.forEach(btn => btn.classList.remove('active'));

            // Show selected tab
            document.getElementById(tabName).classList.add('active');

            // Mark button as active
            event.target.classList.add('active');
        }

        function sortTable(columnIndex) {
            const table = document.getElementById('sentiment-table');
            const rows = Array.from(table.rows);

            rows.sort((a, b) => {
                const aVal = a.cells[columnIndex].textContent;
                const bVal = b.cells[columnIndex].textContent;
                return isNaN(aVal) ? aVal.localeCompare(bVal) : bVal - aVal;
            });

            rows.forEach(row => table.appendChild(row));
        }

        function compareStocks() {
            const ticker1 = document.getElementById('ticker1').value;
            const ticker2 = document.getElementById('ticker2').value;

            if (!ticker1 || !ticker2) {
                alert('Bitte beide Tickers eingeben');
                return;
            }

            const result = `Vergleich: ${ticker1} vs ${ticker2} - Feature in Entwicklung`;
            document.getElementById('comparison-result').innerHTML = `<p>${result}</p>`;
        }

        function viewSentimentTrend() {
            const ticker = document.getElementById('ticker-sentiment').value;
            const days = document.getElementById('days-select').value;

            if (!ticker) {
                alert('Bitte Ticker eingeben');
                return;
            }

            const result = `Sentiment-Trend für ${ticker} (${days} Tage) - Feature in Entwicklung`;
            document.getElementById('sentiment-trend').innerHTML = `<p>${result}</p>`;
        }

        function exportAsCSV() {
            alert('CSV-Export - Feature in Entwicklung');
        }

        function exportAsJSON() {
            alert('JSON-Export - Feature in Entwicklung');
        }

        function downloadPDF() {
            alert('PDF-Download - Feature in Entwicklung');
        }
        """

    def _save_html(self, html_content, filename):
        """Save HTML to file."""
        try:
            import os
            os.makedirs(os.path.dirname(filename), exist_ok=True)

            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html_content)

            logger.info(f"HTML report saved to {filename}")
        except Exception as e:
            logger.error(f"Failed to save HTML: {e}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "../")

    logging.basicConfig(level=logging.INFO)

    # Test
    generator = HTMLReportGenerator()
    report_file = generator.generate_report()
    print(f"✅ Report generated: {report_file}")
