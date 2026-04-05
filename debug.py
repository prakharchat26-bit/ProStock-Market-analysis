import yfinance as yf

t = yf.Ticker("INFY.NS")
info = t.info

print("---Info Elements---")
for k in ["debtToEquity", "currentRatio", "quickRatio", "beta", "shortPercentOfFloat", "heldPercentInsiders", "heldPercentInstitutions", "currency"]:
    print(k, ":", info.get(k))

print("---Ownership Data---")
ih = t.institutional_holders
it = t.insider_transactions
print("Institutional Holders:", type(ih), "Empty?" if ih is None or ih.empty else "Has Data")
print("Insider Transactions:", type(it), "Empty?" if it is None or it.empty else "Has Data")
if ih is not None and not ih.empty:
    print(ih.head(2))
if it is not None and not it.empty:
    print(it.head(2))

print("---News---")
print("News length:", len(t.news))
if len(t.news) > 0:
    print(t.news[0].get("content") or t.news[0])
