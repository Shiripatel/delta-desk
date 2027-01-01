"""The open interest scan and its record, offline."""
import json
from datetime import UTC, date, datetime, timedelta

from deltadesk.markets import oi_scan as sc
from deltadesk.markets.oi import OiBook
from deltadesk.markets.quotes_yahoo import last_close_before
from tests.test_oi import DAYS, SAT, _c

E1, E2 = "2027-01-25", "2027-02-23"


def _row(label="Long buildup", pct=1.0, strong=True):
    return {"label": label, "pct": pct, "strong": strong, "oi_pct": 5, "price": 1, "oi": 1, "vol_x": 2}


def test_readings_need_all_three_to_be_strong_and_skip_rollover():
    old = [_c(str(date(2026, 12, 1) + timedelta(days=i)), 1, 0) for i in range(27)]
    cash = [*old, *[_c(d, 1, 0) for d in DAYS]]
    cash[-1][5] = 20                                                       # twice the usual volume on the last day
    fut = [_c(d, 100 + 2 * i, 1000 + 100 * i) for i, d in enumerate(DAYS)]
    r = sc.readings([fut, fut], cash, E1)
    assert r["2026-12-29"]["label"] == "Rollover" and not r["2026-12-29"]["strong"]
    assert r["2027-01-01"]["label"] == "Long buildup" and r["2027-01-01"]["strong"] and r["2027-01-01"]["oi"] == 2800
    assert r["2026-12-31"]["label"] == "Long buildup" and not r["2026-12-31"]["strong"]      # ordinary volume
    assert sc.readings([fut], cash, "2027-01-01")["2027-01-01"]["label"] == "Rollover"       # expiry day itself


def test_scorecard_takes_the_side_less_nifty_and_costs():
    days = {"1": {"nifty": 0, "stocks": {"A": _row(), "B": _row("Short buildup", -2), "C": _row(strong=False)}},
            "2": {"nifty": 1.0, "stocks": {"A": _row("", 3.0), "B": _row("", -1.0), "C": _row("", 0)}}}
    strong = {r["label"]: r["after"] for r in sc.scorecard(days, True)}
    assert strong["Long buildup"][0] == {"h": 1, "cases": 1, "days": 1, "avg": 1.9, "won": 100, "verdict": "Unproven"}
    assert strong["Short buildup"][0]["avg"] == 1.9                        # fell 2 % against NIFTY, and a short gains
    assert strong["Long buildup"][1]["cases"] == 0                         # three days have not passed yet
    assert sc.scorecard(days, False)[0]["after"][0]["cases"] == 2


def test_verdict_counts_days_not_only_cases():
    good = [0.5, 0.3] * 20
    assert sc.verdict(5000, good[:39], 1) == "Unproven" and sc.verdict(299, good, 1) == "Unproven"
    assert sc.verdict(300, good, 1) == "Helps" and sc.verdict(300, [1.0, -1.0] * 20, 1) == "Doesn't help"


def _scan(tmp_path, now=SAT, down=()):
    import gzip
    ms = lambda d: int(datetime.fromisoformat(d + "T10:00:00+00:00").timestamp() * 1000)  # noqa: E731
    rows = [{"segment": "NSE_FO", "instrument_type": "FUT", "instrument_key": f"{s}{i}", "underlying_symbol": s, "underlying_key": f"EQ{s}",
             "underlying_type": "INDEX" if s == "NIFTY" else "EQUITY", "expiry": ms(e), "lot_size": 1, "trading_symbol": s}
            for s in ("NIFTY", "AAA", "BBB") for i, e in enumerate((E1, E2))]

    def get(url):
        if "assets" in url:
            return gzip.compress(json.dumps(rows).encode())
        if any(f"/{x}" in url for x in down):
            raise OSError("down")
        return json.dumps({"data": {"candles": [_c(d, 100 + i, 1000 + 100 * i) for i, d in enumerate(DAYS)][::-1]}}).encode()
    return sc.OiScan(OiBook(get=get, now=lambda: now), tmp_path / "scan.json", per_second=0)


def test_run_stores_each_session_once(tmp_path):
    s = _scan(tmp_path)
    assert s.view()["groups"] == []
    assert s.run() == ["2026-12-30", "2026-12-31", "2027-01-01"]           # starts after the December expiry
    v = _scan(tmp_path).view()                                             # read back from disk
    assert v["asof"] == "2027-01-01" and [r["symbol"] for r in v["groups"][0]["rows"]] == ["AAA", "BBB"]
    assert _scan(tmp_path).run() == []


def test_half_an_answer_or_an_unfinished_day_is_not_stored(tmp_path):
    assert _scan(tmp_path / "a", down=("AAA",)).run() == []
    noon = datetime(2027, 1, 1, 6, 30, tzinfo=UTC).timestamp()
    assert _scan(tmp_path / "b", now=noon).run() == ["2026-12-30", "2026-12-31"]


def test_index_previous_close_is_the_session_before():
    t = [1798688700 + 86400 * i for i in range(3)]
    res = {"meta": {"gmtoffset": 19800, "regularMarketTime": t[2] + 20000}, "timestamp": t,
           "indicators": {"quote": [{"close": [10.0, 11.0, None]}]}}
    assert last_close_before(res) == 11.0 and last_close_before({"meta": {}}) is None
