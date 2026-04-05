import yfinance as yf
ticker = yf.Ticker("RELIANCE.NS")
fin = ticker.financials
if fin is not None and not fin.empty:
    print("Financials Index:")
    print(fin.index.tolist())
else:
    print("Financials empty")
