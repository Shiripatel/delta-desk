"""One-page technical view: resampling, pivots from the last completed session, candlestick patterns, factors, route."""
from datetime import UTC, datetime
from types import SimpleNamespace

from deltadesk.markets.service import MarketsService
from deltadesk.markets.ta_view import TFS, factors, levels, patterns, resample, view
from tests.test_server import _client

IST_0915 = int(datetime(2026, 12, 29, 3, 45, tzinfo=UTC).timestamp())   # 09:15 IST on 29 Dec 2026


def _bar(ts, o, h, lo, c, v=1000):
    return {"ts": ts, "open": o, "high": h, "low": lo, "close": c, "volume": v}


def test_resample_merges_aligned_buckets():
    one = [_bar(IST_0915 + 60 * i, 100 + i, 101 + i, 99 + i, 100.5 + i) for i in range(6)]
    three = resample(one, 3)
    assert len(three) == 2 and three[0]["open"] == 100 and three[0]["close"] == 102.5
    assert three[0]["high"] == 103 and three[0]["low"] == 99 and three[0]["volume"] == 3000
    assert resample(one, 1) is one


def test_levels_use_last_completed_session():
    day1 = [_bar(IST_0915 + 3600 * i, 100, 110, 90, 105) for i in range(6)]
    day2 = [_bar(IST_0915 + 86400 + 3600 * i, 105, 108, 100, 106) for i in range(6)]
    during_day2 = IST_0915 + 86400 + 4 * 3600
    lv = levels(day1 + day2, weekly=False, now=during_day2)
    assert lv["session"] == "2026-12-29"
    p = (110 + 90 + 105) / 3
    assert {x["name"]: x["value"] for x in lv["levels"]}["P"] == round(p, 2)
    before_day3 = IST_0915 + 2 * 86400 - 3600   # the next morning before the open: day 2 is complete
    assert levels(day1 + day2, weekly=False, now=before_day3)["session"] == "2026-12-30"
    assert levels(day1, weekly=False, now=IST_0915)["available"] is False


def test_patterns_find_marubozu_and_engulfing():
    bars = [_bar(IST_0915 + 3600 * i, 100 - i, 100.6 - i, 98.6 - i, 99 - i) for i in range(20)]   # a steady decline, small red bodies
    a = bars[-1]
    bars.append(_bar(a["ts"] + 3600, a["close"] - 0.2, a["open"] + 1.5, a["close"] - 0.3, a["open"] + 1.4))   # engulfs the last red bar
    found = patterns(bars)
    assert found[0]["name"] == "Bullish engulfing" and found[0]["bias"] == "bullish" and found[0]["ts"] == bars[-1]["ts"]
    flat = [_bar(IST_0915 + 3600 * i, 100, 100.5, 99.5, 100.2) for i in range(20)]
    flat.append(_bar(flat[-1]["ts"] + 3600, 100, 104, 100, 104))   # all body, four times the usual size
    assert patterns(flat)[0]["name"] == "Marubozu"


def test_factors_and_view_on_every_timeframe(monkeypatch):
    # The 600 one-minute synthetic bars must span a completed IST session.
    # Fix both clocks locally so this assertion does not depend on CI's run time.
    clock = SimpleNamespace(time=lambda: IST_0915)
    monkeypatch.setattr("deltadesk.markets.council.time", clock)
    monkeypatch.setattr("deltadesk.markets.ta_view.time", clock)
    m = MarketsService()
    for tf in TFS:
        d = view(m, "RELIANCE", tf)
        assert d["tf"] == tf and not d.get("error") and 30 <= len(d["bars"]) <= 220, tf
        assert [f["name"] for f in d["factors"]] == ["Trend", "Momentum", "Volatility", "Volume"]
        assert all(len(f["rows"]) == 3 and all({"k", "v", "note"} <= set(r) for r in f["rows"]) for f in d["factors"])
        assert d["levels"]["available"] and [x["name"] for x in d["levels"]["levels"]] == ["S3", "S2", "S1", "P", "R1", "R2", "R3"]
        assert all(p["bias"] in ("bullish", "bearish", "neutral") for p in d["patterns"])
    assert view(m, "RELIANCE", "nope")["tf"] == "1h"
    assert factors([_bar(IST_0915 + 60 * i, 1, 1, 1, 1, 0) for i in range(10)])[0]["label"] == "Not enough bars"


def test_route_and_page():
    with _client() as c:
        d = c.get("/markets/ta/HDFCBANK?tf=15m").json()
        assert d["symbol"] == "HDFCBANK" and d["label"] == "15 minutes" and len(d["tfs"]) == 8
        page = c.get("/technical").text
        assert '/static/js/technical.js' in page and 'id="factors"' in page
        assert "location.href='/technical?s='" in c.get("/analysis").text   # the Technical tab opens this page
