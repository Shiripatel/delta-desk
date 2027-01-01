"""Every F&O stock sorted by what its price and futures OI did in the last finished session, and a record of what
happened next.

Each session is stored once and never rewritten, so a reading cannot be improved with hindsight. Returns are the
front future's own day change, for the stock and for NIFTY. Days around monthly expiry are stored without a
reading (the expired month is no longer listed), but their returns still count towards earlier readings.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from statistics import mean, stdev

from deltadesk.markets.oi import CANDLES, OiBook, _pct, ist, label, last_rollover

GROUPS = {"Long buildup": 1, "Short buildup": -1, "Short covering": 1, "Long unwinding": -1}   # the side each is said to favour
STRONG = (1.0, 3.0, 1.2)        # price %, OI % and cash volume against its 20-session average, all three together
HORIZONS = (1, 3, 5)
COST = 0.1                      # % for a round trip in futures, charges and slippage: an assumption
MIN_CASES, MIN_DAYS = 300, 40   # many stocks on one day are close to one observation, so days count too
ENOUGH = 0.8                    # share of stocks that must answer before a session is stored
CHECK_EVERY = 1800
PER_SECOND = 7.0                # the source allows 500 a minute


def strong(price_pct: float, oi_pct: float, vol_x: float | None) -> bool:
    return abs(price_pct) >= STRONG[0] and abs(oi_pct) >= STRONG[1] and (vol_x or 0) >= STRONG[2]


def readings(futs: list[list], cash: list, front_expiry: str) -> dict[str, dict]:
    """One stock, day by day. `futs` holds the candles of each listed expiry, nearest first."""
    total: dict[str, float] = {}
    for rows in futs:
        for c in rows:
            total[c[0][:10]] = total.get(c[0][:10], 0) + c[6]
    vol = [(c[0][:10], c[5]) for c in cash]
    rolled = last_rollover(date.fromisoformat(front_expiry)).isoformat()
    out = {}
    for prev, c in zip(futs[0], futs[0][1:], strict=False):
        d, before = c[0][:10], prev[0][:10]
        pp, op = _pct(c[4], prev[4]), _pct(total[d], total[before])
        if pp is None or op is None:
            continue
        past = [v for x, v in vol if x < d][-20:]
        now = next((v for x, v in vol if x == d), None)
        vx = round(now / mean(past), 2) if now and len(past) >= 10 and mean(past) else None
        edge = d <= rolled or d >= front_expiry
        out[d] = {"price": c[4], "pct": pp, "oi": int(total[d]), "oi_pct": op, "vol_x": vx,
                  "label": "Rollover" if edge else label(pp, op), "strong": not edge and strong(pp, op, vx)}
    return out


def verdict(cases: int, by_day: list[float], h: int) -> str:
    """By day, not by stock, and with h-day windows overlapping: the error is widened by the square root of h."""
    if cases < MIN_CASES or len(by_day) < MIN_DAYS:
        return "Unproven"
    err = stdev(by_day) / len(by_day) ** 0.5 * h ** 0.5
    return "Helps" if err and mean(by_day) / err > 2 else "Doesn't help"


def scorecard(days: dict[str, dict], only_strong: bool) -> list[dict]:
    """Each reading: the return over the next 1, 3 and 5 sessions on the side it favours, less NIFTY and costs."""
    order = sorted(days)
    out = []
    for name, side in GROUPS.items():
        row: dict = {"label": name, "after": []}
        picks = [(i, s) for i, d in enumerate(order) for s, r in days[d]["stocks"].items()
                 if r["label"] == name and (r["strong"] or not only_strong)]
        row["readings"] = len(picks)
        for h in HORIZONS:
            by: dict[int, list[float]] = {}
            for i, s in picks:
                nxt = [days[d] for d in order[i + 1:i + 1 + h]]
                if len(nxt) < h or any(s not in x["stocks"] for x in nxt):
                    continue
                a = b = 1.0
                for x in nxt:
                    a *= 1 + x["stocks"][s]["pct"] / 100
                    b *= 1 + x["nifty"] / 100
                by.setdefault(i, []).append(side * (a - b) * 100 - COST)
            flat = [v for vs in by.values() for v in vs]
            row["after"].append({"h": h, "cases": len(flat), "days": len(by), "avg": round(mean(flat), 2) if flat else None,
                                 "won": round(100 * sum(v > 0 for v in flat) / len(flat)) if flat else None,
                                 "verdict": verdict(len(flat), [mean(v) for v in by.values()], h)})
        out.append(row)
    return out


class OiScan:
    def __init__(self, book: OiBook, path: Path | str | None = None, per_second: float = PER_SECOND) -> None:
        self.book, self.gap = book, 1 / per_second if per_second else 0.0
        self.path = Path(path or os.environ.get("DD_OI_SCAN") or Path("data") / "oi_scan.json")
        self._busy, self._pace = threading.Lock(), threading.Lock()
        self._next, self._checked = 0.0, 0.0
        self.done = self.total = 0
        try:
            self.days: dict[str, dict] = json.loads(self.path.read_text(encoding="utf-8"))["days"]
        except (OSError, ValueError, KeyError):
            self.days = {}

    def _candles(self, key: str, back: int) -> list:
        """Finished sessions only, paced. An unfinished day would be stored as if it were the whole day."""
        with self._pace:
            at = max(time.monotonic(), self._next)
            self._next = at + self.gap
        time.sleep(max(0.0, at - time.monotonic()))
        t = ist(self.book.now())
        today = t.date()
        url = f"{CANDLES}/{urllib.parse.quote(key, safe='')}/days/1/{today}/{today - timedelta(days=back)}"
        rows = json.loads(self.book.get(url))["data"]["candles"]
        return sorted((c for c in rows if len(c) > 6 and (c[0][:10] < str(today) or t.hour >= 16)), key=lambda c: c[0])

    def _one(self, symbol: str) -> dict[str, dict]:
        try:
            futs = [r for r in self.book.contracts(symbol) if r["type"] == "FUT"][:3]
            got = [self._candles(f["key"], 16) for f in futs]
            return readings(got, self._candles(futs[0]["under"], 45), futs[0]["expiry"]) if got[0] else {}
        except (OSError, ValueError, KeyError, IndexError):
            return {}
        finally:
            self.done += 1

    def run(self) -> list[str]:
        """Store every finished session not stored yet; returns the days added."""
        front = next(r for r in self.book.contracts("NIFTY50") if r["type"] == "FUT")
        rows = self._candles(front["key"], 16)
        nifty = {c[0][:10]: _pct(c[4], p[4]) for p, c in zip(rows, rows[1:], strict=False)}
        rolled = last_rollover(date.fromisoformat(front["expiry"])).isoformat()
        last = max(self.days, default="")
        want = [d for d in sorted(nifty) if d > last and (last or d > rolled)]    # the first run starts where OI is complete
        if not want:
            return []
        symbols = self.book.stocks()
        self.done, self.total = 0, len(symbols)
        with ThreadPoolExecutor(8) as pool:
            got = dict(zip(symbols, pool.map(self._one, symbols), strict=True))
        added = []
        for d in want:
            stocks = {s: r[d] for s, r in got.items() if d in r}
            if len(stocks) < ENOUGH * len(symbols):
                break                   # not complete at the source yet; later days wait, so no gap is left behind
            added.append(d)
            self.days = {**self.days, d: {"nifty": nifty[d], "stocks": stocks}}
        if added:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"days": self.days}, separators=(",", ":")), encoding="utf-8")
            tmp.replace(self.path)
        return added

    def start(self, log: Callable[[str], None] = print) -> bool:
        """Run in the background unless one is running or the source was asked in the last half hour."""
        if time.time() - self._checked < CHECK_EVERY or not self._busy.acquire(blocking=False):
            return False
        self._checked = time.time()

        def work() -> None:
            try:
                log(f"oi scan: added {self.run() or 'nothing new'}")
            except Exception as e:  # noqa: BLE001 - tried again at the next check
                log(f"oi scan failed: {type(e).__name__}: {e}")
            finally:
                self.total = 0
                self._busy.release()
        threading.Thread(target=work, name="oi-scan", daemon=True).start()
        return True

    def view(self) -> dict:
        days = self.days
        busy = {"done": self.done, "total": self.total} if self._busy.locked() and self.total else None
        out: dict = {"busy": busy, "asof": max(days, default=None), "since": min(days, default=None), "sessions": len(days),
                     "rule": {"price": STRONG[0], "oi": STRONG[1], "volume": STRONG[2], "cost": COST, "cases": MIN_CASES, "days": MIN_DAYS},
                     "groups": [], "score": {}}
        if not days:
            return out
        last = days[out["asof"]]
        out["nifty"], out["stocks"] = last["nifty"], len(last["stocks"])
        out["rollover"] = all(r["label"] == "Rollover" for r in last["stocks"].values())
        for g in GROUPS:
            rows = [{"symbol": s, **r} for s, r in last["stocks"].items() if r["label"] == g]
            out["groups"].append({"label": g, "rows": sorted(rows, key=lambda r: (not r["strong"], -abs(r["oi_pct"])))})
        out["score"] = {"strong": scorecard(days, True), "all": scorecard(days, False)}
        return out
