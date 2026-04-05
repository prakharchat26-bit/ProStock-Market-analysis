import yfinance as yf
ticker = yf.Ticker("AAPL")
print("Major Holders:")
print(ticker.major_holders)
