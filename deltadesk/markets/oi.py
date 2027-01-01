"""Open interest by contract and by day: who is adding and who is leaving, for futures and for each option strike.

Source: Upstox's public instrument master (which contracts exist) and its candle history, where every candle
carries the open interest at its close. No login. Nothing here is modelled: a contract the source does not answer
for is left out. Labels are the usual reading of price and OI together (see `label`); they describe, not predict.
"""
from __future__ import annotations

import gzip
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta

MASTER = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
CANDLES = "https://api.upstox.com/v3/historical-candle"
INDEX = {"NIFTY50": "NIFTY", "NIFTYNEXT50": "NIFTYNXT50"}      # app code -> exchange symbol, where they differ
DAYS = 5
SIDE = 10               # strikes shown on each side of the price
SMALL = {"fut": (0.1, 1.0), "opt": (1.0, 2.0)}                 # price % and OI % below which a move says nothing
Candle = list           # [iso time, open, high, low, close, volume, oi]


def fetch(url: str, timeout: float = 20.0) -> bytes:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (DeltaDesk)"})
    for wait in (1.0, 2.0, None):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None:
                raise
            time.sleep(wait)
    raise RuntimeError("unreachable")


def ist(now: float | None = None) -> datetime:
    return datetime.fromtimestamp(time.time() if now is None else now, UTC) + timedelta(hours=5, minutes=30)


def label(price_pct: float | None, oi_pct: float | None, kind: str = "fut") -> str:
    """Price and OI together. For an option the price is the option's own, so "Short buildup" means writing."""
    if price_pct is None or oi_pct is None:
        return ""
    p, o = SMALL[kind]
    if abs(price_pct) < p or abs(oi_pct) < o:
        return "Little change"
    if oi_pct > 0:
        return "Long buildup" if price_pct > 0 else "Short buildup"
    return "Short covering" if price_pct > 0 else "Long unwinding"


def _pct(a: float | None, b: float | None) -> float | None:
    return round((a / b - 1) * 100, 2) if a is not None and b else None


def per_day(candles: list[Candle], kind: str, days: int = DAYS) -> list[dict]:
    """The last `days` sessions, oldest first, each against the session before it."""
    rows = sorted(candles, key=lambda c: c[0])
    out = []
    for i, c in enumerate(rows):
        prev = rows[i - 1] if i else None
        pp, op = (_pct(c[4], prev[4]), _pct(c[6], prev[6])) if prev else (None, None)
        out.append({"date": c[0][:10], "price": c[4], "price_pct": pp, "oi": int(c[6]), "volume": int(c[5]),
                    "oi_chg": int(c[6] - prev[6]) if prev else None, "oi_pct": op, "label": label(pp, op, kind)})
    return out[-days:]


def last_rollover(front: date) -> date:
    """The monthly expiry before the front one: the last Tuesday of the month before."""
    d = front.replace(day=1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - 1) % 7)


def over(candles: list[Candle], spans: int) -> dict:
    """First to last over `spans` sessions."""
    rows = sorted(candles, key=lambda c: c[0])[-(spans + 1):]
    if len(rows) < 2:
        return {"oi_chg": None, "oi_pct": None, "price_pct": None}
    return {"oi_chg": int(rows[-1][6] - rows[0][6]), "oi_pct": _pct(rows[-1][6], rows[0][6]), "price_pct": _pct(rows[-1][4], rows[0][4])}


class OiBook:
    source = "upstox history"

    def __init__(self, get: Callable[[str], bytes] = fetch, now: Callable[[], float] = time.time) -> None:
        self.get, self.now = get, now
        self._master: tuple[str, dict[str, list[dict]]] | None = None
        self._cache: dict[str, tuple[float, list[Candle]]] = {}
        self._lock = threading.Lock()

    # ---- contracts -----------------------------------------------------------------------------------
    def contracts(self, symbol: str) -> list[dict]:
        """Live futures and options of one underlying, nearest expiry first. The master is read once a day."""
        today = ist(self.now()).date().isoformat()
        with self._lock:
            if self._master is None or self._master[0] != today:
                by: dict[str, list[dict]] = {}
                for r in json.loads(gzip.decompress(self.get(MASTER))):
                    if r.get("segment") != "NSE_FO":
                        continue
                    by.setdefault(r.get("underlying_symbol", ""), []).append({
                        "key": r["instrument_key"], "type": r["instrument_type"], "strike": float(r.get("strike_price") or 0),
                        "expiry": ist(r["expiry"] / 1000).date().isoformat(), "lot": int(r.get("lot_size") or 0), "name": r["trading_symbol"],  # noqa: E501
                        "under": r.get("underlying_key", ""), "stock": r.get("underlying_type") == "EQUITY"})
                self._master = (today, by)
            rows = self._master[1].get(INDEX.get(symbol, symbol), [])
        return sorted((r for r in rows if r["expiry"] >= today), key=lambda r: (r["expiry"], r["strike"]))

    def stocks(self) -> list[str]:
        """Every stock with live futures."""
        self.contracts("")
        return sorted(s for s, rows in self._master[1].items() if any(r["type"] == "FUT" and r["stock"] for r in rows))

    # ---- candles -------------------------------------------------------------------------------------
    def _open(self) -> bool:
        t = ist(self.now())
        return t.weekday() < 5 and "09:15" <= t.strftime("%H:%M") <= "15:35"

    def candles(self, key: str, unit: str = "days/1", back: int = 16) -> list[Candle]:
        """Finished sessions, plus today's from the intraday service until the history has it."""
        ck, now = f"{key}|{unit}", self.now()
        hit = self._cache.get(ck)
        if hit and now - hit[0] < (180 if self._open() else 1800):
            return hit[1]
        t, k = ist(now), urllib.parse.quote(key, safe="")
        today = t.date()
        rows = json.loads(self.get(f"{CANDLES}/{k}/{unit}/{today}/{today - timedelta(days=back)}"))["data"]["candles"]
        if today.weekday() < 5 and t.strftime("%H:%M") >= "09:15" and not any(c[0][:10] == str(today) for c in rows):
            try:
                rows = json.loads(self.get(f"{CANDLES}/intraday/{k}/{unit}"))["data"]["candles"] + rows
            except (OSError, ValueError, KeyError):
                pass                    # the finished days still stand
        rows = sorted({c[0]: c for c in rows if len(c) > 6}.values(), key=lambda c: c[0])
        self._cache[ck] = (now, rows)
        if len(self._cache) > 4000:
            for old in sorted(self._cache, key=lambda x: self._cache[x][0])[:1000]:
                self._cache.pop(old, None)
        return rows

    def _many(self, keys: list[str]) -> dict[str, list[Candle]]:
        def one(key: str) -> list[Candle]:
            try:
                return self.candles(key)
            except (OSError, ValueError, KeyError):
                return []
        with ThreadPoolExecutor(8) as pool:
            return dict(zip(keys, pool.map(one, keys), strict=True))

    # ---- views ---------------------------------------------------------------------------------------
    def futures(self, rows: list[dict]) -> dict:
        """All expiries added up, so positions moved to the next month do not look like positions closed."""
        futs = [r for r in rows if r["type"] == "FUT"][:3]
        if not futs:
            return {"days": []}
        got = self._many([f["key"] for f in futs])
        front = got[futs[0]["key"]]
        total: dict[str, float] = {}
        for f in futs:
            for c in got[f["key"]]:
                total[c[0]] = total.get(c[0], 0) + c[6]
        merged = [[*c[:6], total[c[0]]] for c in front]
        days, rolled = per_day(merged, "fut"), last_rollover(date.fromisoformat(futs[0]["expiry"])).isoformat()
        for d in days:
            if d["date"] <= rolled:     # the month that expired is no longer listed, so this change is incomplete
                d["label"] = "Rollover"
        return {"days": days, "expiry": futs[0]["expiry"], "lot": futs[0]["lot"], "price": front[-1][4] if front else None}

    def view(self, symbol: str, expiry: str | None = None, spot: float | None = None) -> dict:
        symbol = symbol.upper()
        rows = self.contracts(symbol)
        opts = [r for r in rows if r["type"] in ("CE", "PE")]
        out: dict = {"symbol": symbol, "source": self.source, "expiries": sorted({r["expiry"] for r in opts})[:6], "strikes": [], "futures": {"days": []}}  # noqa: E501
        if not opts:
            return {**out, "error": "No futures or options on NSE"}
        fut = out["futures"] = self.futures(rows)
        spot = spot or fut.get("price")
        out["expiry"] = expiry = expiry if expiry in out["expiries"] else out["expiries"][0]
        out["spot"] = spot
        if not spot:
            return {**out, "error": "No price for this symbol"}
        mine = [r for r in opts if r["expiry"] == expiry]
        ks = sorted({r["strike"] for r in mine})
        at = min(range(len(ks)), key=lambda i: abs(ks[i] - spot))
        ks = ks[max(0, at - SIDE):at + SIDE + 1]
        mine = [r for r in mine if r["strike"] in set(ks)]
        got = self._many([r["key"] for r in mine])
        by: dict[float, dict] = {k: {"strike": k} for k in ks}
        for r in mine:
            c = got[r["key"]]
            if c:
                days = per_day(c, "opt")
                by[r["strike"]][r["type"].lower()] = {"oi": days[-1]["oi"], "chg": days[-1]["oi_chg"], "price": days[-1]["price"],
                                                      "label": days[-1]["label"], "days": [[d["date"], d["oi_chg"]] for d in days], "over": over(c, DAYS)}  # noqa: E501
        out["strikes"] = list(by.values())
        out["lot"] = mine[0]["lot"]
        out["asof"] = max((c[-1][0][:10] for c in got.values() if c), default=None)
        tot = {s: sum(x[s]["oi"] for x in out["strikes"] if s in x) for s in ("ce", "pe")}
        out["pcr"] = round(tot["pe"] / tot["ce"], 2) if tot["ce"] else None
        for s, name in (("ce", "call_wall"), ("pe", "put_wall")):
            have = [x for x in out["strikes"] if s in x]
            out[name] = max(have, key=lambda x: x[s]["oi"])["strike"] if have else None
            adds = [x for x in have if (x[s]["chg"] or 0) > 0]
            out[name.replace("wall", "add")] = max(adds, key=lambda x: x[s]["chg"])["strike"] if adds else None
        return out

    def strike(self, symbol: str, expiry: str, strike: float, side: str) -> dict | None:
        """One contract: each of the last five sessions, and 30-minute price and OI through them."""
        r = next((r for r in self.contracts(symbol.upper()) if r["type"] == side.upper() and r["expiry"] == expiry and r["strike"] == strike), None)  # noqa: E501
        if r is None:
            return None
        daily = self.candles(r["key"])
        days = per_day(daily, "opt")
        fine = self.candles(r["key"], "minutes/30", 10)
        first = days[0]["date"] if days else ""
        return {"name": r["name"], "lot": r["lot"], "side": side.upper(), "strike": strike, "expiry": expiry, "days": days, "over": over(daily, DAYS),  # noqa: E501
                "points": [{"ts": datetime.fromisoformat(c[0]).timestamp(), "price": c[4], "oi": int(c[6])} for c in fine if c[0][:10] >= first]}  # noqa: E501
