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

def wallet(data, results):
    total = 0
    for symbol, days in data.items():
        money = 25000.0
        for buy, sell in results[symbol][1]:
            money *= 1 + change(buy[1], (sell or days[-1])[1]) / 100
        total += money
    return total

def weekly(data, results, start):
    week_ago = {s: days[:-7] for s, days in data.items()}
    before = wallet(week_ago, {s: analyse(d, start) for s, d in week_ago.items()})
    cutoff = data["BTCUSDT"][-8][0]
    trades = [t for _, ts in results.values() for t in ts]
    closed = [(b, x) for b, x in trades if x]
    wins = sum(change(b[1], x[1]) > 0 for b, x in closed)
    print("\n--- WEEKLY SUMMARY ---")
    print(f"New buys this week: {sum(b[0] > cutoff for b, _ in trades)}")
    print(f"Sells this week: {sum(x[0] > cutoff for _, x in closed)}")
    print(f"Open trades now: {len(trades) - len(closed)}")
    print(f"Closed since start: {len(closed)} (wins {wins}, losses {len(closed) - wins})")
    print(f"Wallet change this week: N{wallet(data, results) - before:+,.0f}")
    print("\n--- MARKET THIS WEEK (daily closes) ---")
    for symbol, days in data.items():
        week = [p for _, p in days[-8:]]
        move = 100 * (week[-1] / week[0] - 1)
        mood = "bullish" if move > 2 else "bearish" if move < -2 else "sideways"
        print(f"\n{symbol[:3]} was {mood}: {week[0]:,.2f} to {week[-1]:,.2f} ({move:+.1f}%)")
        print(f"  {date(days[-8][0])} to {date(days[-1][0])}")
        print(f"  Lowest close {min(week):,.2f}, highest {max(week):,.2f}")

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
    results = {s: analyse(days, start) for s, days in data.items()}
    for symbol, (signal, trades) in results.items():
        if signal == "BUY":
            print(f"\n\U0001F7E2 BUY {symbol[:3]}")
        elif signal == "SELL" and any(sell and sell[0] == data[symbol][-1][0]
                                      for _, sell in trades):
            print(f"\n\U0001F534 SELL {symbol[:3]}")
    total = wallet(data, results)
    for symbol, days in data.items():
        signal, trades = results[symbol]
        print(f"\n{symbol[:3]}: {signal}  price {days[-1][1]:,.2f}")
        price = days[-1][1]
        closes = [p for _, p in days]
        if signal in ("BUY", "HOLD"):
            level = min(closes[-20:])
            if trades and trades[-1][1] is None:
                print(f"  ENTRY {trades[-1][0][1]:,.2f}")
            print(f"  SL {level:,.2f} on daily close ({100 * (level / price - 1):+.1f}%)")
        else:
            level = max(closes[-50:])
            print(f"  BUY if a day closes above {level:,.2f} ({100 * (level / price - 1):+.1f}%)")
        if signal == "HOLD" and not (trades and trades[-1][1] is None):
            print("  Trend began before your test: stay out")
        for buy, sell in trades:
            end = sell or days[-1]
            status = f"sold {date(sell[0])}" if sell else "still open"
            print(f"  bought {date(buy[0])}, {status}: {change(buy[1], end[1]):+.1f}%")
    print(f"\nDEMO WALLET: N{total:,.0f} (started N100,000, {total / 1000 - 100:+.1f}%)")
    if time.gmtime().tm_wday == 6:          # Sunday
        weekly(data, results, start)

if __name__ == "__main__":
    main()
