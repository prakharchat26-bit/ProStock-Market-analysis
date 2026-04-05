# ProStock - Market Analysis Dashboard

ProStock is a full-stack stock analysis web application built with a modern Python FastAPI backend and a vanilla HTML/CSS/JavaScript frontend. It provides a real-time summary, historical charts, financial metrics, insider trading/ownership details, risk factors, analyst ratings, and live news sentiment for given stock tickers.

## Features

- **Company Overview**: General info, live market data.
- **Financial Metrics (YoY)**: 5-year financials (Revenue, EPS, Net Income, Gross Profit, FCF, etc.) with year-over-year % changes natively computed and color coded (Green/Red).
- **Interactive Stock Price Chart**: Line chart overlayed with an interactive volume bar chart, powered by Chart.js.
- **Ownership Analysis**: breakdown chart of Institutional vs Insider holdings, with tabs showing top inside info and institutional holders.
- **Analyst Ratings**: Clear consensus recommendations and breakdown chart.
- **Recent News with Sentiment**: Pulls live news powered by TextBlob/Vader Sentiment Analysis, badged out to indicate general sentiment trajectory. 
- **Key Risk Indicators**: Debt-to-Equity, Current/Quick Ratios, Beta and more.

## Prerequisites

- [Python 3.8+](https://www.python.org/downloads/)
- `pip` (Python package installer)

## Installation & Setup

1. **Clone or Download the Repository**
Make sure you are in the project's root folder (`stock_app`).

2. **Install Backend Dependencies**
Run the following command to install required modules:
```bash
pip install -r requirements.txt
```
*(Optionally you can create a virtual environment first: `python -m venv venv` and activate it before installing)*

3. **Start the Development Server**
Run the FastAPI backend with uvicorn:
```bash
python main.py
```
*(Alternatively: `uvicorn main:app --reload`)*

4. **Open the Application**
Open your web browser and navigate to:
[http://localhost:8000/](http://localhost:8000/)

## Tech Stack
- **Backend:** FastAPI, yfinance, vaderSentiment, pandas
- **Frontend:** Vanilla JS, HTML, CSS, Chart.js

## Testing Notes
Once the app is running:
- Enter "Apple" or "AAPL" to see complete Apple data.
- Enter "Tesla" or "TSLA" to test high-volatility examples.
- Enter "Infosys" or "INFY" for international cross-listed tracking.
