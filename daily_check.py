# Khair Trades: daily signal checker. PRETEND trades only.
import json, os, time, urllib.request

URL = "https://data-api.binance.vision/api/v3/klines?symbol={}&interval=1d&limit=1000"
START_FILE = "khair_start.txt"   # remembers when your test began; keep it
FEE = 0.001

def get_days(symbol):
    with urllib.request.urlopen(URL.format(symbol), timeout=30) as r:
        data = json.loads(r.read())
    return [(k[0] // 1000, float(k[4])) for k in data[:-1]]  # finished days only

def analyse(days, start):
    """Replay the rules. Return (signal, pretend trades since start)."""
    held, entry, trades, signal = False, None, [], "WAIT"
    for i in range(50, len(days)):
        t, c = days[i]
        before = [p for _, p in days[i - 50:i]]
        signal = "HOLD" if held else "WAIT"
        if not held and c > max(before):
            held, signal = True, "BUY"
            entry = (t, c) if t >= start else None   # no late entries
        elif held and c < min(before[-20:]):
            held, signal = False, "SELL"
            if entry:
                trades.append((entry, (t, c)))
            entry = None
    if entry:
        trades.append((entry, None))
    return signal, trades

def date(t):
    return time.strftime("%d %b %Y", time.gmtime(t))

def change(buy, now):
    return 100 * (now * (1 - FEE) / (buy / (1 - FEE)) - 1)

def main():
    try:
        data = {s: get_days(s) for s in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT")}
    except Exception as e:
        print("Could not get price data:", e)
        return
    if os.path.exists(START_FILE):
        with open(START_FILE) as f:
            start = int(f.read())
    else:
        start = data["BTCUSDT"][-1][0]
        with open(START_FILE, "w") as f:
            f.write(str(start))
    print("KHAIR TRADES (pretend money)")
    print("Prices up to close of", date(data["BTCUSDT"][-1][0]))
    for symbol, days in data.items():
        signal, trades = analyse(days, start)
        print(f"\n{symbol[:3]}: {signal}  price {days[-1][1]:,.2f}")
        price = days[-1][1]
        closes = [p for _, p in days]
        if signal in ("BUY", "HOLD"):
            level = min(closes[-20:])
            print(f"  SELL if a day closes below {level:,.2f} ({100 * (level / price - 1):+.1f}%)")
        else:
            level = max(closes[-50:])
            print(f"  BUY if a day closes above {level:,.2f} ({100 * (level / price - 1):+.1f}%)")
        if signal == "HOLD" and not (trades and trades[-1][1] is None):
            print("  Trend began before your test: stay out")
        for buy, sell in trades:
            end = sell or days[-1]
            status = f"sold {date(sell[0])}" if sell else "still open"
            print(f"  bought {date(buy[0])}, {status}: {change(buy[1], end[1]):+.1f}%")

if __name__ == "__main__":
    main()
