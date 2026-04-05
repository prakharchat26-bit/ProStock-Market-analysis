import yfinance as yf
ticker = yf.Ticker("RELIANCE.NS")
print("Major Holders:")
print(ticker.major_holders)
print("Institutional Holders:")
print(ticker.institutional_holders)
print("Mutual Fund Holders:")
print(ticker.mutualfund_holders)
