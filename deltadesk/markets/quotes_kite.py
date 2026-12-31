"""Kite Connect quotes: live NSE prices for the owner's own use (market data only, this module never places orders).

GET https://api.kite.trade/quote?i=NSE:INFY&i=NSE:NIFTY 50   up to 500 instruments a call, one call a second.
Every widget's symbols are pooled, so however many pages poll, at most one request a second goes out.
Kite tokens end every morning: until `deltadesk login kite` is run again, and for anything Kite does not quote
(currencies, world markets), prices come from Yahoo and `name` / `delay_min` say so.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from deltadesk.auth import load_token
from deltadesk.markets.quotes import Quote, QuoteProvider
from deltadesk.markets.universe import FX, FX_WORLD_BY_KEY, GLOBAL_BY_KEY, INDICES

URL = "https://api.kite.trade/quote"
INDEX_KEYS = {"NIFTY50": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK", "FINNIFTY": "NSE:NIFTY FIN SERVICE",
              "MIDCPNIFTY": "NSE:NIFTY MID SELECT", "NIFTYNEXT50": "NSE:NIFTY NEXT 50", "INDIAVIX": "NSE:INDIA VIX", "SENSEX": "BSE:SENSEX"}
OTHER = {f[0] for f in FX} | set(GLOBAL_BY_KEY) | set(FX_WORLD_BY_KEY)
MAX_KEYS = 500
KEEP = 60.0        # seconds: how long a symbol stays in the pool after it was last asked for, and how old a price may be


def fetch(keys: list[str], api_key: str, token: str, timeout: float = 5.0) -> dict:
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode([("i", k) for k in keys]),
                                 headers={"X-Kite-Version": "3", "Authorization": f"token {api_key}:{token}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r).get("data") or {}


class KiteQuotes:
    def __init__(self, fallback: QuoteProvider, get: Callable[[list[str], str, str], dict] = fetch, every: float = 1.05,
                 token: Callable[[], str | None] = lambda: load_token("kite")) -> None:
        self.fallback = fallback
        self.api_key = os.environ.get("KITE_API_KEY", "")
        self.get = get
        self.every = every
        self.token = token
        self.errors: dict[str, str] = {}
        self._cache: dict[str, tuple[float, Quote]] = {}
        self._want: dict[str, float] = {}
        self._none: dict[str, float] = {}   # asked and not on Kite: left to the fallback for a while
        self._lock = threading.Lock()
        self._last_try = self._last_ok = 0.0
        self._refused = ""                  # a token Kite turned down; a new login clears it

    @property
    def live(self) -> bool:
        return time.time() - self._last_ok < KEEP

    @property
    def name(self) -> str:
        return "kite" if self.live else self.fallback.name

    @property
    def delay_min(self) -> int:
        return 0 if self.live else getattr(self.fallback, "delay_min", 0)

    @property
    def note(self) -> str:
        return "Kite Connect · live" if self.live else f"Kite is not logged in; {getattr(self.fallback, 'note', self.fallback.name)}"

    @staticmethod
    def map_key(k: str) -> str | None:
        if k in INDICES:
            return INDEX_KEYS.get(k)
        return None if k in OTHER or ":" in k else f"NSE:{k}"

    def _pull(self) -> None:
        """One request for everything asked for in the last minute. Callers hold the lock."""
        token, now = self.token(), time.time()
        if not token or not self.api_key or token == self._refused or now - self._last_try < self.every:
            return
        self._want = {k: t for k, t in self._want.items() if now - t < KEEP}
        keys = {self.map_key(k): k for k in sorted(self._want, key=self._want.get, reverse=True)[:MAX_KEYS]}
        self._last_try = now
        try:
            data = self.get(list(keys), self.api_key, token)
        except urllib.error.HTTPError as e:
            if e.code == 403:
                self._refused = token
                self._last_ok = 0.0
            self.errors["kite"] = f"HTTP {e.code}"
            return
        except Exception as e:  # noqa: BLE001 - keep the last prices, try again next second
            self.errors["kite"] = type(e).__name__
            return
        self.errors.pop("kite", None)
        self._last_ok = now
        for ik, k in keys.items():
            d = data.get(ik)
            if not d or not d.get("last_price"):
                self._none[k] = now
                continue
            o, ltp = d.get("ohlc") or {}, float(d["last_price"])
            prev = float(o.get("close") or ltp)
            self._cache[k] = (now, Quote(key=k, ltp=round(ltp, 2), prev_close=round(prev, 2), open=float(o.get("open") or 0),
                                         high=float(o.get("high") or 0), low=float(o.get("low") or 0), volume=int(d.get("volume") or 0),
                                         change=round(ltp - prev, 2), change_pct=round((ltp / prev - 1) * 100, 2) if prev else 0.0,
                                         ts=now, oi=int(d.get("oi") or 0)))

    def quotes(self, keys: list[str]) -> dict[str, Quote]:
        now = time.time()
        with self._lock:
            mine = [k for k in keys if self.map_key(k) and now - self._none.get(k, 0) > 600]
            self._want.update(dict.fromkeys(mine, now))
            if any(k not in self._cache or now - self._cache[k][0] > self.every for k in mine):
                self._pull()
            out = {k: self._cache[k][1] for k in mine if self.live and k in self._cache and now - self._cache[k][0] < KEEP}
        rest = [k for k in keys if k not in out]
        return {**(self.fallback.quotes(rest) if rest else {}), **out}
