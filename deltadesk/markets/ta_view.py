"""One-page technical view: four factor reads, support and resistance, candlestick patterns, on one timeframe.

Timeframes run from 1 minute to daily. 3 and 10 minutes are resampled from 1- and 5-minute bars. Pivots are
classic floor pivots from the previous session (previous week on the daily timeframe). Every read is a plain
rule on the bars shown, rules model v0, not calibrated and not advice.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

from deltadesk.markets.technicals import _adx, _ema, _rsi, _tr, _wilder

IST = timedelta(hours=5, minutes=30)
# timeframe -> (provider range, provider interval, resample factor, label)
TFS: dict[str, tuple[str, str, int, str]] = {
    "1m": ("5d", "1m", 1, "1 minute"), "3m": ("5d", "1m", 3, "3 minutes"), "5m": ("1mo", "5m", 1, "5 minutes"),
    "10m": ("1mo", "5m", 2, "10 minutes"), "15m": ("1mo", "15m", 1, "15 minutes"), "30m": ("1mo", "30m", 1, "30 minutes"),
    "1h": ("3mo", "1h", 1, "1 hour"), "day": ("1y", "1d", 1, "Daily")}
SHOW = 220   # bars sent to the chart


def resample(bars: list[dict], k: int) -> list[dict]:
    """Merge k consecutive bars on aligned clock buckets (k x the base step)."""
    if k <= 1 or len(bars) < 2:
        return bars
    step = min(b["ts"] - a["ts"] for a, b in zip(bars[:-1], bars[1:], strict=False) if b["ts"] > a["ts"]) * k
    out: list[dict] = []
    for b in bars:
        key = b["ts"] // step * step
        if out and out[-1]["ts"] == key:
            o = out[-1]
            o["high"], o["low"], o["close"], o["volume"] = max(o["high"], b["high"]), min(o["low"], b["low"]), b["close"], o["volume"] + b["volume"]  # noqa: E501
        else:
            out.append({**b, "ts": key})
    return out


def _r(v, d: int = 2):
    return None if v is None else round(v, d)


def _f(name: str, label: str, bias: str, rows: list[tuple[str, str, str]]) -> dict:
    """One factor: a headline read and its readings, each a name, a value and a one-line note."""
    return {"name": name, "label": label, "bias": bias, "rows": [{"k": k, "v": v, "note": n} for k, v, n in rows]}


def _pct(a: float, b: float) -> float:
    return (a / b - 1) * 100 if b else 0.0


def _dir(now: float, then: float | None, up: str = "Rising", down: str = "Falling") -> str:
    return "Flat" if then is None or now == then else up if now > then else down


def factors(bars: list[dict]) -> list[dict]:
    o, h, lo, c, v = ([b[k] for b in bars] for k in ("open", "high", "low", "close", "volume"))
    last = c[-1]
    # trend: price against EMA 20 and EMA 50, ADX for strength
    e20s, e50s = _ema(c, 20), _ema(c, 50)
    e20, e50 = e20s[-1], e50s[-1]
    adx, pdi, mdi = _adx(h, lo, c)
    if e20 is None or e50 is None:
        trend = _f("Trend", "Not enough bars", "neutral", [])
    else:
        up, down = last > e20 > e50, last < e20 < e50
        weak = adx is not None and adx < 20
        label = "Sideways" if weak or not (up or down) else ("Strong " if adx and adx >= 25 else "") + ("bullish trend" if up else "bearish trend")  # noqa: E501
        side = "above" if last >= e20 else "below"
        trend = _f("Trend", label[:1].upper() + label[1:], "good" if up and not weak else "bad" if down and not weak else "neutral", [
            ("EMA 20", f"{e20:,.2f}", f"Price {abs(_pct(last, e20)):.1f}% {side}"),
            ("EMA 50", f"{e50:,.2f}", f"EMA 20 {'above' if e20 >= e50 else 'below'} EMA 50"),
            ("ADX 14", "—" if adx is None else f"{adx:.1f}",
             "Not enough bars" if adx is None else ("Strong trend" if adx >= 25 else "Weak trend" if adx < 20 else "Developing trend")
             + ("" if pdi is None or mdi is None else f", {'+DI' if pdi >= mdi else '−DI'} leads"))])
    # momentum: RSI 14, MACD histogram, rate of change
    rsis = _rsi(c)
    rsi = rsis[-1]
    m12, m26 = _ema(c, 12), _ema(c, 26)
    macd = [a - b for a, b in zip(m12, m26, strict=False) if a is not None and b is not None]
    sigs = _ema(macd, 9) if len(macd) >= 9 else []
    hists = [m - s_ for m, s_ in zip(macd, sigs, strict=False) if s_ is not None]
    hist = hists[-1] if hists else None
    roc = _pct(last, c[-11]) if len(c) > 10 else None
    if rsi is None:
        mom = _f("Momentum", "Not enough bars", "neutral", [])
    else:
        label, bias = ("Overbought", "bad") if rsi >= 70 else ("Oversold", "good") if rsi <= 30 else \
            ("Bullish momentum", "good") if rsi >= 55 and (hist or 0) > 0 else ("Bearish momentum", "bad") if rsi <= 45 and (hist or 0) < 0 else ("Neutral momentum", "neutral")  # noqa: E501
        zone = "Overbought (70+)" if rsi >= 70 else "Oversold (30 or less)" if rsi <= 30 else "Bullish zone (55–70)" if rsi >= 55 else \
            "Bearish zone (30–45)" if rsi <= 45 else "Neutral zone (45–55)"
        mom = _f("Momentum", label, bias, [
            ("RSI 14", f"{rsi:.1f}", zone),
            ("MACD histogram", "—" if hist is None else f"{hist:+,.2f}",
             "Not enough bars" if hist is None else f"{'Above' if hist >= 0 else 'Below'} signal, {_dir(abs(hist), abs(hists[-2]) if len(hists) > 1 else None, 'widening', 'narrowing').lower()}"),  # noqa: E501
            ("Rate of change 10", "—" if roc is None else f"{roc:+.2f}%", "Not enough bars" if roc is None else f"{'Up' if roc >= 0 else 'Down'} over 10 bars")])  # noqa: E501
    # volatility: ATR 14 against its 20-bar average, Bollinger %B and bandwidth
    atr = _wilder(_tr(h, lo, c), 14)
    past = [x for x in atr[-21:-1] if x is not None]

    def bands(k: int) -> tuple[float, float, float] | None:
        w = c[len(c) - 20 - k:len(c) - k]
        if len(w) < 20:
            return None
        mu = sum(w) / 20
        sd = (sum((x - mu) ** 2 for x in w) / 20) ** 0.5
        return mu, mu + 2 * sd, mu - 2 * sd
    bb, bb5 = bands(0), bands(5)
    if atr[-1] is None or not past or bb is None:
        vol = _f("Volatility", "Not enough bars", "neutral", [])
    else:
        ratio = atr[-1] / (sum(past) / len(past))
        mu, ub, lb = bb
        pb = (last - lb) / (ub - lb) if ub > lb else 0.5
        bw = (ub - lb) / mu * 100 if mu else 0.0
        bw5 = (bb5[1] - bb5[2]) / bb5[0] * 100 if bb5 and bb5[0] else None
        label = "Expanding volatility" if ratio >= 1.15 else "Contracting volatility" if ratio <= 0.85 else "Stable volatility"
        vol = _f("Volatility", label, "warn" if ratio >= 1.15 else "neutral", [
            ("ATR", f"{atr[-1]:,.2f}", f"{abs(ratio - 1) * 100:.1f}% {'above' if ratio >= 1 else 'below'} 20-bar average"),
            ("Bollinger %B", f"{pb:.2f}", "Above upper band" if pb > 1 else "Below lower band" if pb < 0 else "Inside bands"),
            ("Bandwidth", f"{bw:.2f}%", _dir(bw, bw5))])
    # volume: up-bar against down-bar volume, OBV direction, relative volume
    w = list(zip(o[-20:], c[-20:], v[-20:], strict=False))
    upv, dnv = sum(x for a, b, x in w if b > a), sum(x for a, b, x in w if b < a)
    if upv + dnv <= 0:
        volu = _f("Volume", "No volume data", "neutral", [("Volume", "—", "Indices carry no traded volume")])
    else:
        obv, run = [0.0], 0.0
        for i in range(1, len(c)):
            run += v[i] if c[i] > c[i - 1] else -v[i] if c[i] < c[i - 1] else 0
            obv.append(run)
        ratio = upv / dnv if dnv else 9.99
        avg = sum(v[-21:-1]) / max(1, len(v[-21:-1]))
        rv = v[-1] / avg if avg else None
        label, bias = ("Accumulation", "good") if ratio >= 1.25 else ("Distribution", "bad") if ratio <= 0.8 else ("Balanced volume", "neutral")  # noqa: E501
        volu = _f("Volume", label, bias, [
            ("Up / down volume", f"{ratio:.2f}×", "Buyers heavier over 20 bars" if ratio >= 1 else "Sellers heavier over 20 bars"),
            ("OBV", _compact(obv[-1]), _dir(obv[-1], obv[-21] if len(obv) > 20 else None) + " over 20 bars"),
            ("Relative volume", "—" if rv is None else f"{rv:.2f}×", "—" if rv is None else f"Last bar {'above' if rv >= 1 else 'below'} 20-bar average")])  # noqa: E501
    return [trend, mom, vol, volu]


def _compact(x: float) -> str:
    a = abs(x)
    s_ = f"{a / 1e7:.2f} Cr" if a >= 1e7 else f"{a / 1e5:.2f} L" if a >= 1e5 else f"{a:,.0f}"
    return ("−" if x < 0 else "") + s_


def _session(ts: float, weekly: bool) -> str:
    d = datetime.fromtimestamp(ts, UTC) + IST
    if weekly:
        y, wk, _ = d.isocalendar()
        return f"{y}-W{wk:02d}"
    return d.strftime("%Y-%m-%d")


def levels(bars: list[dict], weekly: bool, now: float | None = None) -> dict:
    """Classic floor pivots from the last completed session (week when weekly): the one before today's, or the
    latest one when today's has not started yet (before the open, on a holiday or a weekend)."""
    groups: dict[str, list[dict]] = {}
    for b in bars:
        groups.setdefault(_session(b["ts"], weekly), []).append(b)
    keys = list(groups)
    done = keys if keys and keys[-1] != _session(now or time.time(), weekly) else keys[:-1]
    if not done:
        return {"available": False}
    prev = groups[done[-1]]
    h, lo, c = max(b["high"] for b in prev), min(b["low"] for b in prev), prev[-1]["close"]
    p = (h + lo + c) / 3
    rng = h - lo
    lv = {"S3": lo - 2 * (h - p), "S2": p - rng, "S1": 2 * p - h, "P": p, "R1": 2 * p - lo, "R2": p + rng, "R3": h + 2 * (p - lo)}
    return {"available": True, "basis": "previous week" if weekly else "previous session", "session": done[-1],
            "levels": [{"name": k, "value": round(x, 2)} for k, x in lv.items()]}


def _shape(b: dict) -> tuple[float, float, float, float]:
    body = abs(b["close"] - b["open"])
    return body, b["high"] - b["low"], b["high"] - max(b["open"], b["close"]), min(b["open"], b["close"]) - b["low"]


def patterns(bars: list[dict], look: int = 80, limit: int = 6) -> list[dict]:
    """Classic candlestick patterns on the last `look` bars, newest first, one per bar (the strongest)."""
    out: list[dict] = []
    start = max(12, len(bars) - look)
    for i in range(len(bars) - 1, start - 1, -1):
        b, a, z = bars[i], bars[i - 1], bars[i - 2]
        body, rng, up, dn = _shape(b)
        if rng <= 0:
            continue
        avg = sum(_shape(x)[0] for x in bars[i - 10:i]) / 10 or 1e-9
        avg_rng = sum(_shape(x)[1] for x in bars[i - 10:i]) / 10
        fell, rose = a["close"] < bars[i - 6]["close"], a["close"] > bars[i - 6]["close"]   # the move into the pattern
        green, a_green = b["close"] > b["open"], a["close"] > a["open"]
        hit = None
        if _shape(a)[0] < 0.3 * _shape(z)[0] and body > 0.6 * _shape(z)[0]:
            mid = (z["open"] + z["close"]) / 2
            if z["close"] < z["open"] and green and b["close"] > mid:
                hit = ("Morning star", "bullish")
            elif z["close"] > z["open"] and not green and b["close"] < mid:
                hit = ("Evening star", "bearish")
        # engulfing needs a real prior candle and a move into it to reverse
        if hit is None and body >= 1.2 * _shape(a)[0] and _shape(a)[0] >= 0.5 * avg:
            if fell and green and not a_green and b["close"] >= a["open"] and b["open"] <= a["close"]:
                hit = ("Bullish engulfing", "bullish")
            elif rose and not green and a_green and b["open"] >= a["close"] and b["close"] <= a["open"]:
                hit = ("Bearish engulfing", "bearish")
        if hit is None and body >= 0.9 * rng and body >= 1.3 * avg:
            hit = ("Marubozu", "bullish" if green else "bearish")
        if hit is None and body > 0 and body <= 0.35 * rng:
            if dn >= 2 * body and up <= 0.6 * body:
                hit = ("Hammer", "bullish") if fell else ("Hanging man", "bearish") if rose else None
            elif up >= 2 * body and dn <= 0.6 * body:
                hit = ("Inverted hammer", "bullish") if fell else ("Shooting star", "bearish") if rose else None
        if hit is None and body <= 0.06 * rng and rng >= avg_rng:
            hit = ("Doji", "neutral")
        if hit:
            out.append({"ts": b["ts"], "name": hit[0], "bias": hit[1], "close": round(b["close"], 2)})
            if len(out) >= limit:
                break
    return out


def view(m, symbol: str, tf: str = "1h") -> dict:
    symbol = symbol.upper()
    tf = tf if tf in TFS else "1h"
    rng, itv, k, label = TFS[tf]
    provider = m.council.bars
    raw = provider.bars_for(symbol, rng, itv) if hasattr(provider, "bars_for") else []
    bars = resample([{"ts": int(b.ts), "open": b.open, "high": b.high, "low": b.low, "close": b.close, "volume": b.volume} for b in raw], k)
    name, kind, _ = m._name(symbol)
    q = m.quotes.quotes([symbol]).get(symbol)
    out = {"symbol": symbol, "name": name, "kind": kind, "tf": tf, "label": label, "source": provider.name,
           "delayed": provider.name == "yahoo", "intraday": tf != "day", "bars_total": len(bars),
           "quote": {"ltp": q.ltp, "change": q.change, "change_pct": q.change_pct} if q else None,
           "tfs": [{"tf": t, "label": TFS[t][3]} for t in TFS]}
    if len(bars) < 30:
        return {**out, "error": "not enough bars on this timeframe", "bars": [], "factors": [], "levels": {"available": False}, "patterns": []}  # noqa: E501
    last = bars[-1]["close"]
    if out["quote"] is None:
        prev = bars[-2]["close"]
        out["quote"] = {"ltp": round(last, 2), "change": round(last - prev, 2), "change_pct": round((last / prev - 1) * 100, 2) if prev else 0.0}  # noqa: E501
    show = bars[-SHOW:]
    return {**out, "last": round(last, 2), "factors": factors(bars), "levels": levels(bars, weekly=tf == "day"),
            "patterns": patterns(show),
            "bars": [{"ts": b["ts"], "open": _r(b["open"]), "high": _r(b["high"]), "low": _r(b["low"]), "close": _r(b["close"]),
                      "volume": int(b["volume"])} for b in show]}
