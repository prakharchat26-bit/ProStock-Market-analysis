import json
import yfinance as yf
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import requests
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
import uvicorn
import math
import numpy as np

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

analyzer = SentimentIntensityAnalyzer()

def resolve_ticker(query: str):
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        if 'quotes' in data and len(data['quotes']) > 0:
            for quote in data['quotes']:
                if quote.get('quoteType') == 'EQUITY':
                    return quote['symbol']
            return data['quotes'][0]['symbol']
    except Exception as e:
        print(f"Error resolving ticker: {e}")
    return query

def format_number(num):
    if num is None: return None
    if isinstance(num, (int, float)) and math.isnan(num): return None
    return float(num) if isinstance(num, np.generic) else num

def clean_dict(d):
    clean = {}
    for k, v in d.items():
        if isinstance(v, pd.Timestamp):
            clean[k] = v.strftime("%Y-%m-%d")
        elif pd.isna(v) if isinstance(v, (float, np.floating)) else False:
            clean[k] = None
        else:
            try:
                clean[k] = format_number(v) if isinstance(v, (int, float, np.number)) else v
            except:
                clean[k] = str(v)
    return clean

@app.get("/api/analyze")
def analyze_stock(query: str):
    ticker_symbol = resolve_ticker(query)
    ticker = yf.Ticker(ticker_symbol)
    
    info = ticker.info
    if not info or 'symbol' not in info:
        raise HTTPException(status_code=404, detail="Stock not found")

    overview = {
        "name": info.get("shortName") or info.get("longName"),
        "ticker": info.get("symbol"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "country": info.get("country"),
        "currentPrice": format_number(info.get("currentPrice") or info.get("regularMarketPrice")),
        "marketCap": format_number(info.get("marketCap")),
        "peRatio": format_number(info.get("trailingPE")),
        "eps": format_number(info.get("trailingEps")),
        "beta": format_number(info.get("beta")),
        "fiftyTwoWeekHigh": format_number(info.get("fiftyTwoWeekHigh")),
        "fiftyTwoWeekLow": format_number(info.get("fiftyTwoWeekLow")),
        "averageVolume": format_number(info.get("averageVolume")),
        "dividendYield": format_number(info.get("dividendYield"))
    }

    # Robust Risk/Ratio fetching
    risk = {
        "debtToEquity": format_number(info.get("debtToEquity")),
        "currentRatio": format_number(info.get("currentRatio")),
        "quickRatio": format_number(info.get("quickRatio")),
        "beta": format_number(info.get("beta")),
        "shortInterest": format_number(info.get("shortPercentOfFloat"))
    }
    
    financials = ticker.financials
    balance_sheet = ticker.balance_sheet
    cashflow = ticker.cashflow

    # Fallback for ratios from Balance Sheet if info is missing
    if balance_sheet is not None and not balance_sheet.empty:
        latest_bs = balance_sheet.columns[0]
        try:
            if risk["currentRatio"] is None and 'Current Assets' in balance_sheet.index and 'Current Liabilities' in balance_sheet.index:
                ca = balance_sheet.loc['Current Assets', latest_bs]
                cl = balance_sheet.loc['Current Liabilities', latest_bs]
                if cl and not pd.isna(cl) and cl != 0:
                    risk["currentRatio"] = format_number(ca / cl)
            
            if risk["quickRatio"] is None and 'Current Assets' in balance_sheet.index and 'Current Liabilities' in balance_sheet.index:
                ca = balance_sheet.loc['Current Assets', latest_bs]
                inv = balance_sheet.loc['Inventory', latest_bs] if 'Inventory' in balance_sheet.index else 0
                cl = balance_sheet.loc['Current Liabilities', latest_bs]
                if cl and not pd.isna(cl) and cl != 0:
                    risk["quickRatio"] = format_number((ca - (inv if not pd.isna(inv) else 0)) / cl)

            if risk["debtToEquity"] is None:
                td = balance_sheet.loc['Total Debt', latest_bs] if 'Total Debt' in balance_sheet.index else None
                te = None
                for k in ['Stockholders Equity', 'Total Equity Gross Minority Interest', 'Common Stock Equity']:
                    if k in balance_sheet.index:
                        te = balance_sheet.loc[k, latest_bs]
                        break
                if td is not None and te and not pd.isna(td) and not pd.isna(te) and te != 0:
                    risk["debtToEquity"] = format_number((td / te) * 100)
        except Exception as e:
            print(f"Error calculating ratios: {e}")
    
    yoy_metrics = []
    if financials is not None and not financials.empty:
        years = financials.columns[:5]
        for year in years:
            year_data = {
                "year": year.strftime("%Y"),
                "revenue": format_number(financials.loc['Total Revenue', year]) if 'Total Revenue' in financials.index else None,
                "netIncome": format_number(financials.loc['Net Income', year]) if 'Net Income' in financials.index else None,
                "grossProfit": format_number(financials.loc['Gross Profit', year]) if 'Gross Profit' in financials.index else None,
                "operatingIncome": format_number(financials.loc['Operating Income', year]) if 'Operating Income' in financials.index else None,
                "ebitda": format_number(financials.loc['EBITDA', year]) if 'EBITDA' in financials.index else None,
                "eps": format_number(financials.loc['Basic EPS', year]) if 'Basic EPS' in financials.index else None
            }
            if not balance_sheet.empty:
                year_data["totalDebt"] = format_number(balance_sheet.loc['Total Debt', year]) if 'Total Debt' in balance_sheet.index else None
                year_data["totalAssets"] = format_number(balance_sheet.loc['Total Assets', year]) if 'Total Assets' in balance_sheet.index else None
            if not cashflow.empty:
                year_data["freeCashFlow"] = format_number(cashflow.loc['Free Cash Flow', year]) if 'Free Cash Flow' in cashflow.index else None
            yoy_metrics.append(year_data)

    hist = ticker.history(period="5y")
    history_data = []
    if not hist.empty:
        hist.reset_index(inplace=True)
        date_col = 'Date' if 'Date' in hist.columns else 'Datetime'
        for _, row in hist.iterrows():
            history_data.append({
                "date": row[date_col].strftime("%Y-%m-%d"),
                "price": format_number(row["Close"]),
                "volume": format_number(row["Volume"])
            })

    # Enhanced Ownership Fetching
    insider_holders_pct = format_number(info.get('heldPercentInsiders'))
    inst_holders_pct = format_number(info.get('heldPercentInstitutions'))
    
    # Try major_holders if info is empty (common for some markets)
    try:
        if insider_holders_pct is None or inst_holders_pct is None:
            major_holders = ticker.major_holders
            if major_holders is not None and not major_holders.empty:
                # yfinance major_holders format can vary; usually it's a DF with 'Breakdown' and 'Value'
                mh_dict = {}
                if 'Breakdown' in major_holders.columns and 'Value' in major_holders.columns:
                    mh_dict = dict(zip(major_holders['Breakdown'], major_holders['Value']))
                elif 0 in major_holders.columns and 1 in major_holders.columns:
                    mh_dict = dict(zip(major_holders[0], major_holders[1]))
                else:
                    mh_dict = major_holders.to_dict().get(0, {}) # Fallback for some versions
                
                if insider_holders_pct is None:
                    insider_holders_pct = format_number(mh_dict.get('insidersPercentHeld'))
                if inst_holders_pct is None:
                    inst_holders_pct = format_number(mh_dict.get('institutionsPercentHeld'))
    except Exception as e:
        print(f"Error fetching major holders: {e}")

    retail_pct = None
    if insider_holders_pct is not None and inst_holders_pct is not None:
        retail_pct = max(0, 1 - (insider_holders_pct + inst_holders_pct))
    
    inst_holders_df = ticker.institutional_holders
    top_institutional = []
    if inst_holders_df is not None and not inst_holders_df.empty:
        for _, row in inst_holders_df.head(10).iterrows():
            clean_row = clean_dict(row.to_dict())
            top_institutional.append(clean_row)
    
    # If top_institutional is still empty, try mutual fund holders as a fallback
    if not top_institutional:
        try:
            mf_holders = ticker.mutualfund_holders
            if mf_holders is not None and not mf_holders.empty:
                for _, row in mf_holders.head(10).iterrows():
                    clean_row = clean_dict(row.to_dict())
                    top_institutional.append(clean_row)
        except: pass

    insider_txn_df = ticker.insider_transactions
    recent_insider = []
    if insider_txn_df is not None and not insider_txn_df.empty:
        for _, row in insider_txn_df.head(10).iterrows():
            clean_row = clean_dict(row.to_dict())
            recent_insider.append(clean_row)

    news_data = []
    try:
        news_items = ticker.news
        if news_items:
            for item in news_items[:10]:
                content = item.get("content", item)
                title = content.get("title", "")
                summary = content.get("summary", "")
                text_to_analyze = f"{title}. {summary}"
                sentiment_score = analyzer.polarity_scores(text_to_analyze)
                compound = sentiment_score['compound']
                
                if compound >= 0.05: sentiment = "Positive"
                elif compound <= -0.05: sentiment = "Negative"
                else: sentiment = "Neutral"

                provider = content.get("provider", {})
                source = provider.get("displayName", "Unknown") if isinstance(provider, dict) else "Unknown"

                news_data.append({
                    "headline": title,
                    "source": source,
                    "date": content.get("pubDate") or item.get("providerPublishTime"),
                    "summary": summary,
                    "link": content.get("canonicalUrl", {}).get("url") if isinstance(content.get("canonicalUrl"), dict) else item.get("link"),
                    "sentiment": sentiment
                })
    except Exception as e:
        print("News error:", e)

    analyst_ratings = {
        "consensus": info.get("recommendationKey", "N/A").replace("_", " ").title(),
        "targetMeanPrice": format_number(info.get("targetMeanPrice")),
        "currentPrice": format_number(info.get("currentPrice") or info.get("regularMarketPrice")),
        "numberOfAnalysts": format_number(info.get("numberOfAnalystOpinions"))
    }
    
    recommendation_breakdown = {}
    rec_df = ticker.recommendations
    if rec_df is not None and not rec_df.empty:
        try:
            latest_rec = rec_df.iloc[0].to_dict()
            recommendation_breakdown = {
                "strongBuy": int(latest_rec.get("strongBuy", 0)),
                "buy": int(latest_rec.get("buy", 0)),
                "hold": int(latest_rec.get("hold", 0)),
                "sell": int(latest_rec.get("sell", 0)),
                "strongSell": int(latest_rec.get("strongSell", 0))
            }
        except Exception:
            pass

    return {
        "overview": overview,
        "risk": risk,
        "yoy_metrics": yoy_metrics,
        "history": history_data,
        "ownership": {
            "insiderPercent": insider_holders_pct,
            "institutionalPercent": inst_holders_pct,
            "retailPercent": retail_pct,
            "topInstitutional": top_institutional,
            "insiderTransactions": recent_insider
        },
        "news": news_data,
        "analysts": {
            "summary": analyst_ratings,
            "breakdown": recommendation_breakdown
        }
    }

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
