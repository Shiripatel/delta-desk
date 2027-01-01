"""Open interest by day and by strike, offline: labels, rollover, today's candle, the chain and one contract."""
import gzip
import json
from datetime import UTC, date, datetime

from deltadesk.markets import oi
from tests.test_server import _client

SAT = datetime(2027, 1, 2, 6, 0, tzinfo=UTC).timestamp()
THU_NOON = datetime(2026, 12, 31, 6, 30, tzinfo=UTC).timestamp()
DAYS = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01"]


def _c(day, close, oi_, t="00:00:00"):
    return [f"{day}T{t}+05:30", close, close, close, close, 10, oi_]


def _ms(y, m, d):
    return int(datetime(y, m, d, 10, 0, tzinfo=UTC).timestamp() * 1000)


def _master():
    base = {"segment": "NSE_FO", "underlying_symbol": "ABC", "lot_size": 100}
    rows = [{**base, "instrument_key": f"F{i}", "instrument_type": "FUT", "expiry": e, "trading_symbol": f"ABC FUT {i}"}
            for i, e in enumerate((_ms(2027, 1, 25), _ms(2027, 2, 23)))]
    for k in range(50, 151, 5):
        rows += [{**base, "instrument_key": f"{s}{k}", "instrument_type": s, "strike_price": float(k), "expiry": _ms(2027, 1, 25),
                  "trading_symbol": f"ABC {k} {s}"} for s in ("CE", "PE")]
    return gzip.compress(json.dumps([*rows, {"segment": "NSE_EQ"}]).encode())


def _get(url):
    if url == oi.MASTER:
        return _master()
    key = url.split("historical-candle/")[1].split("/")[0]
    if key.startswith("F"):
        rows = [_c(d, 100 + i, 1000 + 100 * i) for i, d in enumerate(DAYS)]
    elif key == "CE55":
        raise OSError("one contract down")
    else:
        big = {"CE110": 9000, "PE90": 8000}.get(key, 1000)
        rows = [_c(d, 10 - i, big + 100 * i) for i, d in enumerate(DAYS)]
    return json.dumps({"data": {"candles": rows[::-1]}}).encode()


def _book(now=SAT, get=_get):
    return oi.OiBook(get=get, now=lambda: now)


def test_labels():
    assert [oi.label(*x) for x in ((1, 5), (-1, 5), (1, -5), (-1, -5), (1, 0.1), (None, 5))] == [
        "Long buildup", "Short buildup", "Short covering", "Long unwinding", "Little change", ""]
    assert oi.label(0.5, 50, "opt") == "Little change"      # an option moves half a percent on nothing


def test_rollover_is_the_last_tuesday_before():
    assert oi.last_rollover(date(2027, 1, 25)) == date(2026, 12, 29) and oi.last_rollover(date(2027, 2, 23)) == date(2027, 1, 26)


def test_chain_walls_and_futures():
    v = _book().view("abc", None, 101.0)
    assert v["expiry"] == "2027-01-25" and len(v["strikes"]) == 21 and v["asof"] == "2027-01-01"
    assert v["call_wall"] == 110 and v["put_wall"] == 90
    row = next(x for x in v["strikes"] if x["strike"] == 110)
    assert row["ce"]["chg"] == 100 and [x[1] for x in row["ce"]["days"]] == [None, 100, 100, 100, 100] and row["ce"]["over"]["oi_chg"] == 400  # noqa: E501
    assert "ce" not in next(x for x in v["strikes"] if x["strike"] == 55)       # left out, never invented
    days = v["futures"]["days"]
    assert days[-1]["oi"] == 2800 and days[-1]["oi_chg"] == 200 and days[-1]["label"] == "Long buildup"     # two expiries added up
    assert [d["label"] for d in days[:2]] == ["Rollover", "Rollover"]
    assert _book().view("NOPE")["error"]


def test_strike_detail():
    s = _book().strike("ABC", "2027-01-25", 110, "ce")
    assert len(s["days"]) == 5 and len(s["points"]) == 5 and s["days"][-1]["label"] == "Little change"   # OI rose 1 %: too small to read
    assert _book().strike("ABC", "2027-01-25", 111, "CE") is None


def test_today_comes_from_the_intraday_service():
    def get(url):
        if "/intraday/" in url:
            return json.dumps({"data": {"candles": [_c("2026-12-31", 12, 1500)]}}).encode()
        return json.dumps({"data": {"candles": [_c("2026-12-30", 10, 1000)]}}).encode()
    assert [c[6] for c in _book(THU_NOON, get).candles("X")] == [1000, 1500]
    calls = []
    b = _book(SAT, lambda u: calls.append(u) or _get(u))
    b.candles("F0")
    b.candles("F0")
    assert len(calls) == 1                                  # cached, and nothing intraday on a Saturday


def test_page_and_routes():
    with _client() as c:
        page = c.get("/oi").text
        assert 'id="chain"' in page and "/static/js/oi.js" in page and 'href="/oi" aria-current="page"' in page and 'href="/oi"' in c.get("/").text  # noqa: E501


def test_service_never_mixes_made_up_prices_with_real_oi():
    from deltadesk.markets.service import MarketsService
    m = MarketsService()
    m.oi = _book()
    assert m.quotes.name == "synthetic" and m.oi_view("ABC")["spot"] == 104


def test_scan_route_and_controls():
    with _client() as c:
        assert set(c.get("/markets/oi-scan").json()) >= {"groups", "score", "rule"} and 'id="scGroups"' in c.get("/oi?view=scan").text
