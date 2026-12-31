import json

from deltadesk.markets.watchlist import Watchlist


def test_saved_lists_follow_renamed_symbols(tmp_path):
    p = tmp_path / "w.json"
    p.write_text(json.dumps({"Mine": ["ZOMATO", "INFY", "ETERNAL", "LTIM"]}))
    assert Watchlist(p).lists["Mine"] == ["ETERNAL", "INFY", "LTM"]
