"""Bot de trading SIMULADO (paper trading). Corre en GitHub Actions cada hora.
Datos: API pública de Kraken (sin clave). Estrategia: voto de 4 señales + stop ATR."""
import json, os, random, urllib.request
from datetime import datetime, timezone

PAIRS = ["XBTUSD", "ETHUSD", "SOLUSD"]
START, RISK, MAX_POS, FEE = 10000.0, 0.01, 0.30, 0.0026  # capital, riesgo/trade, % máx por activo, comisión
STATE = "state.json"

def fetch(pair):
    if os.environ.get("MOCK"):
        p, out = 100.0, []
        for i in range(700):
            o = p; p *= 1 + random.gauss(0.0004, 0.01)
            out.append([i * 3600, o, max(o, p) * 1.003, min(o, p) * 0.997, p])
        return out
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60"
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    if d.get("error"): raise RuntimeError(d["error"])
    k = [v for key, v in d["result"].items() if key != "last"][0]
    return [[int(c[0]), float(c[1]), float(c[2]), float(c[3]), float(c[4])] for c in k[:-1]]  # sin vela abierta

def ema(x, n):
    a, out = 2 / (n + 1), [x[0]]
    for v in x[1:]: out.append(a * v + (1 - a) * out[-1])
    return out

def rsi(c, n=14):
    g = l = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]; g += max(d, 0); l += max(-d, 0)
    g, l = g / n, l / n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n; l = (l * (n - 1) + max(-d, 0)) / n
    return 100 if l == 0 else 100 - 100 / (1 + g / l)

def atr(k, n=14):
    tr = [max(k[i][2] - k[i][3], abs(k[i][2] - k[i - 1][4]), abs(k[i][3] - k[i - 1][4])) for i in range(1, len(k))]
    return sum(tr[-n:]) / n

def signals(k):
    c = [x[4] for x in k]
    trend = 1 if ema(c, 50)[-1] > ema(c, 200)[-1] else -1          # tendencia de fondo
    mom = 1 if ema(c, 12)[-1] > ema(c, 26)[-1] else -1             # momentum
    r = rsi(c); rev = 1 if r < 30 else -1 if r > 70 else 0         # reversión a la media
    hi, lo = max(x[2] for x in k[-21:-1]), min(x[3] for x in k[-21:-1])
    brk = 1 if c[-1] > hi else -1 if c[-1] < lo else 0             # ruptura Donchian 20
    return trend, trend + mom + rev + brk

def run():
    s = json.load(open(STATE)) if os.path.exists(STATE) else {
        "cash": START, "start": START, "positions": {}, "trades": [], "equity": [], "last_ts": {}, "prices": {}}
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    for pair in PAIRS:
        try: k = fetch(pair)
        except Exception as e: print(pair, "error:", e); continue
        ts, close, low, a = k[-1][0], k[-1][4], k[-1][3], atr(k)
        s["prices"][pair] = close
        if s["last_ts"].get(pair) == ts: continue
        s["last_ts"][pair] = ts
        trend, score = signals(k)
        pos = s["positions"].get(pair)
        if pos:
            pos["stop"] = max(pos["stop"], close - 2 * a)           # trailing stop
            reason = "stop" if low <= pos["stop"] else "señal" if score <= -1 else None
            if reason:
                px = min(pos["stop"], close) if reason == "stop" else close
                s["cash"] += pos["qty"] * px * (1 - FEE)
                s["trades"].append({"t": now, "pair": pair, "side": "VENTA", "px": px, "qty": pos["qty"],
                                    "pnl": (px - pos["entry"]) * pos["qty"], "why": reason})
                del s["positions"][pair]
        elif trend == 1 and score >= 2:
            eq = s["cash"] + sum(p["qty"] * s["prices"].get(n, p["entry"]) for n, p in s["positions"].items())
            qty = min(eq * RISK / (2 * a), eq * MAX_POS / close, s["cash"] / (close * (1 + FEE)))
            if qty > 0:
                s["cash"] -= qty * close * (1 + FEE)
                s["positions"][pair] = {"qty": qty, "entry": close, "stop": close - 2 * a, "t": now}
                s["trades"].append({"t": now, "pair": pair, "side": "COMPRA", "px": close, "qty": qty, "pnl": 0, "why": f"score {score}"})
    eq = s["cash"] + sum(p["qty"] * s["prices"].get(n, p["entry"]) for n, p in s["positions"].items())
    s["equity"].append([now, round(eq, 2)]); s["equity"] = s["equity"][-2000:]; s["trades"] = s["trades"][-300:]
    s["updated"] = now
    json.dump(s, open(STATE, "w"), indent=1)
    print("Equity:", round(eq, 2))

if __name__ == "__main__": run()
