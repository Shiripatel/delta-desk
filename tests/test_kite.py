"""Kite quotes and login, offline: pooling, the pace, a refused token, and the fallback."""
import hashlib
import urllib.error

from deltadesk.auth.kite_login import authorize_url, checksum
from deltadesk.config import Settings
from deltadesk.markets.quotes import Quote
from deltadesk.markets.quotes_kite import KiteQuotes


class Delayed:
    name, note, delay_min = "yahoo", "15 min delayed", 15

    def __init__(self):
        self.asked = []

    def quotes(self, keys):
        self.asked.append(list(keys))
        return {k: Quote(key=k, ltp=1.0, prev_close=1.0, open=1.0, high=1.0, low=1.0, volume=0, change=0.0, change_pct=0.0, ts=0.0) for k in keys}  # noqa: E501


def _kite(monkeypatch, get, token=lambda: "tok", every=0.0):
    monkeypatch.setenv("KITE_API_KEY", "key")
    slow = Delayed()
    return KiteQuotes(slow, get=get, every=every, token=token), slow


def _answer(keys, api_key, token):
    return {k: {"last_price": 110.0, "volume": 5, "ohlc": {"open": 101, "high": 112, "low": 99, "close": 100}} for k in keys if k != "NSE:NOTLISTED"}  # noqa: E501


def test_live_prices_and_fallback(monkeypatch):
    calls = []
    k, slow = _kite(monkeypatch, lambda keys, a, t: calls.append(keys) or _answer(keys, a, t))
    assert k.name == "yahoo" and k.delay_min == 15
    q = k.quotes(["INFY", "NIFTY50", "USDINR", "NOTLISTED"])
    assert q["INFY"].ltp == 110.0 and q["INFY"].change_pct == 10.0 and q["NIFTY50"].ltp == 110.0
    assert set(calls[0]) == {"NSE:INFY", "NSE:NIFTY 50", "NSE:NOTLISTED"}
    assert slow.asked == [["USDINR", "NOTLISTED"]]          # not on Kite: the delayed source answers
    assert k.name == "kite" and k.delay_min == 0


def test_requests_are_pooled_and_paced(monkeypatch):
    calls = []
    k, _ = _kite(monkeypatch, lambda keys, a, t: calls.append(keys) or _answer(keys, a, t), every=30.0)
    k.quotes(["INFY"])
    k.quotes(["TCS"])
    k.quotes(["INFY", "TCS"])
    assert len(calls) == 1                                  # one call inside the pace, whoever asks
    k._last_try = 0.0
    k.quotes(["TCS"])
    assert set(calls[1]) == {"NSE:INFY", "NSE:TCS"}         # the next call carries both


def test_refused_token_waits_for_a_new_login(monkeypatch):
    tokens, calls = ["old"], []

    def get(keys, api_key, token):
        calls.append(token)
        if token == "old":
            raise urllib.error.HTTPError("u", 403, "no", {}, None)
        return _answer(keys, api_key, token)
    k, _ = _kite(monkeypatch, get, token=lambda: tokens[0])
    assert k.quotes(["INFY"])["INFY"].ltp == 1.0 and k.name == "yahoo"
    k.quotes(["INFY"])
    assert calls == ["old"]                                 # not tried again
    tokens[0] = "new"
    assert k.quotes(["INFY"])["INFY"].ltp == 110.0 and k.name == "kite"


def test_no_login_means_no_request(monkeypatch):
    k, _ = _kite(monkeypatch, lambda *a: 1 / 0, token=lambda: None)
    assert k.quotes(["INFY"])["INFY"].ltp == 1.0 and not k.errors


def test_login_and_setting(monkeypatch):
    assert checksum("k", "r", "s") == hashlib.sha256(b"krs").hexdigest()
    assert authorize_url("abc") == "https://kite.zerodha.com/connect/login?v=3&api_key=abc"
    monkeypatch.setenv("DD_QUOTES", "kite")
    assert Settings(_env_file=None).quotes == "kite"
