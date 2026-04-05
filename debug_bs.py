import yfinance as yf
ticker = yf.Ticker("RELIANCE.NS")
bs = ticker.balance_sheet
if bs is not None and not bs.empty:
    print("Balance Sheet Indices:")
    print(bs.index.tolist())
else:
    print("Balance Sheet is empty")
