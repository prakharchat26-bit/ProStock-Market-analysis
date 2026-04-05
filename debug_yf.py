import yfinance as yf
ticker = yf.Ticker("RELIANCE.NS")
info = ticker.info
print("Info available:", 'symbol' in info)
print("heldPercentInsiders:", info.get('heldPercentInsiders'))
print("heldPercentInstitutions:", info.get('heldPercentInstitutions'))
print("Institutional Holders empty:", ticker.institutional_holders is None or (hasattr(ticker.institutional_holders, 'empty') and ticker.institutional_holders.empty))
print("Insider Transactions empty:", ticker.insider_transactions is None or (hasattr(ticker.insider_transactions, 'empty') and ticker.insider_transactions.empty))
print("debtToEquity:", info.get('debtToEquity'))
print("currentRatio:", info.get('currentRatio'))
