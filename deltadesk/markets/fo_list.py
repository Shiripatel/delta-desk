"""The F&O stock list: every NSE stock with live futures and options, reviewed automatically every 15 days.

NSE changes the list of stocks eligible for derivatives under SEBI's criteria (market cap, traded value, quarter-
sigma order size, market-wide position limit), adding and dropping names during the year. The list is built from
the Upstox instrument master (a public daily file, no credentials, not a scrape of nseindia.com): every stock
that has a futures contract is in F&O. A review downloads the master, compares it with the stored list and
records what was added and removed. Reviews run when the stored list is older than REVIEW_DAYS (the cache warmer
checks every pass) or when the owner forces one. Without a network, the list bundled with the package is used.
"""
from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

REVIEW_DAYS = 15
KEEP_CHANGES = 24
SEED = Path(__file__).with_name("fo_seed.json")
# sectors for F&O stocks outside the index universe; a stock in neither shows under Other
SECTORS = {s: k for k, v in {
    "Financials": """360ONE ABCAPITAL ANANDRATHI ANGELONE BANDHANBNK BANKINDIA BSE CAMS CDSL CUB GROWW ICICILIFE INDIANB KARURVYSYA KFINTECH
        LTF MAHABANK MANAPPURAM MCX MFSL MOTILALOFS NAM-INDIA PAYTM PNBHOUSING POLICYBZR RBLBANK UJJIVANSFB UNIONBANK
        YESBANK""",
    "Industrials": """APARINDS BDL COCHINSHIP DATAPATTNS DELHIVERY ENRIN GMRAIRPORT GVT&D HBLENGINE KAYNES KEI MAZDOCK NBCC POWERINDIA
        PREMIERENE RVNL SUZLON SYRMA TDPOWERSYS WAAREEENER""",
    "Auto": """ATHERENERG FORCEMOT HYUNDAI SONACOMS TIINDIA TMPV UNOMINDA""",
    "Pharma": """ACUTAAS ALKEM BIOCON GLENMARK LAURUSLABS MANKIND WOCKPHARMA""",
    "Healthcare": """FORTIS""",
    "Consumer": """AMBER BLUESTARCO CROMPTON ETERNAL KALYANKJIL LENSKART NYKAA PAGEIND PGEL SWIGGY VMM""",
    "FMCG": """CUPID GODFRYPHLP PATANJALI RADICO""",
    "Materials": """APLAPOLLO COROMANDEL HINDZINC LLOYDSME NATIONALUM NAVINFLUOR NMDC SAIL SOLARINDS SUPREMEIND""",
    "Energy": """OIL PETRONET""",
    "Utilities": """ADANIENSOL NHPC""",
    "Telecom": """IDEA INDUSTOWER""",
    "Realty": """LODHA PHOENIXLTD PRESTIGE""",
    "IT": """KPITTECH LTM OFSS SAGILITY TATAELXSI""",
}.items() for s in v.split()}


def from_master(rows: list[dict]) -> list[dict]:
    """Stocks with futures in the instrument master: symbol, company name and the nearest contract's lot size."""
    names = {r.get("trading_symbol"): r.get("name") for r in rows if r.get("segment") == "NSE_EQ"}
    best: dict[str, dict] = {}
    for r in rows:
        if r.get("segment") != "NSE_FO" or r.get("instrument_type") != "FUT" or r.get("underlying_type") != "EQUITY":
            continue
        sym = str(r.get("underlying_symbol") or "").strip()
        if sym and (sym not in best or (r.get("expiry") or 0) < (best[sym].get("expiry") or 0)):
            best[sym] = r
    return [{"symbol": s, "name": str(names.get(s) or s).title(), "lot": int(r.get("lot_size") or 0)} for s, r in sorted(best.items())]


def download() -> tuple[list[dict], str]:
    from deltadesk.markets.upstox_master import InstrumentMaster
    m = InstrumentMaster(max_age_hours=12)
    if not m.load(download=True):
        raise RuntimeError("instrument master unavailable")
    return from_master(m.rows), "Upstox instrument master"


class FoList:
    def __init__(self, path: Path | str | None = None, fetch: Callable[[], tuple[list[dict], str]] | None = None,
                 seed: Path | None = SEED) -> None:
        self.path = Path(path or Path("data") / "fo_list.json")
        self.fetch = fetch or download
        self._lock = threading.Lock()
        self.data = self._read(self.path) or self._read(seed) or {"reviewed_at": 0, "source": "", "stocks": [], "changes": []}
        self._by = {s["symbol"]: s for s in self.data["stocks"]}

    @staticmethod
    def _read(p: Path | None) -> dict | None:
        try:
            d = json.loads(Path(p).read_text(encoding="utf-8")) if p else None
            return d if isinstance(d, dict) and isinstance(d.get("stocks"), list) else None
        except (OSError, ValueError):
            return None

    def due(self, now: float | None = None) -> bool:
        return (now or time.time()) - float(self.data.get("reviewed_at") or 0) >= REVIEW_DAYS * 86400

    def review(self, force: bool = False, now: float | None = None) -> dict:
        """Refresh from the master when due (or forced); record added and removed names. Never raises on a bad fetch."""
        now = now or time.time()
        with self._lock:
            if not force and not self.due(now):
                return {"reviewed": False, "reason": "not due"}
            try:
                stocks, source = self.fetch()
            except Exception as exc:  # noqa: BLE001 - keep the last good list
                return {"reviewed": False, "reason": f"fetch failed: {exc}"[:200]}
            if len(stocks) < 50:   # a truncated download must not wipe the list
                return {"reviewed": False, "reason": f"only {len(stocks)} stocks in the download"}
            old, new = set(self._by), {s["symbol"] for s in stocks}
            added, removed = sorted(new - old), sorted(old - new)
            changes = list(self.data.get("changes") or [])
            if self._by and (added or removed):
                changes.insert(0, {"date": _day(now), "added": added, "removed": removed})
            self.data = {"reviewed_at": now, "source": source, "stocks": stocks, "changes": changes[:KEEP_CHANGES]}
            self._by = {s["symbol"]: s for s in stocks}
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
            return {"reviewed": True, "count": len(stocks), "added": added, "removed": removed}

    def get(self, symbol: str) -> dict | None:
        return self._by.get(symbol.upper())

    def view(self, sector: Callable[[str], str] | None = None) -> dict:
        at = float(self.data.get("reviewed_at") or 0)
        rows = [{**s, "sector": (sector(s["symbol"]) if sector else "") or SECTORS.get(s["symbol"], "")} for s in self.data["stocks"]]
        return {"count": len(rows), "source": self.data.get("source", ""), "reviewed_at": at, "reviewed": _day(at) if at else None,
                "next_review": _day(at + REVIEW_DAYS * 86400) if at else None, "review_days": REVIEW_DAYS,
                "changes": self.data.get("changes", [])[:6], "stocks": rows}


def _day(ts: float) -> str:
    return datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%d")
