"""Research teams: the task graph, the risk maths, a full Investment Committee run and its routes (synthetic data, no network)."""
import time

from deltadesk.markets.llm import LLM, LLMError
from deltadesk.markets.research import PRESETS, Research, layers, risk_numbers
from deltadesk.markets.service import MarketsService
from tests.test_server import _client


def test_layers_and_risk_numbers():
    rounds = layers(PRESETS["investment_committee"]["tasks"])
    assert [[t["id"] for t in r] for r in rounds] == [["task-bull", "task-bear"], ["task-risk"], ["task-decision"]]
    desk = layers(PRESETS["research_desk"]["tasks"])
    assert [len(r) for r in desk] == [1, 4, 1] and desk[2][0]["id"] == "task-rating"
    closes = [100 * (1 + 0.01 * ((i * 7) % 5 - 2)) for i in range(120)]
    r = risk_numbers(closes)
    assert r["available"] and r["n"] == 119 and r["cvar95_1d_pct"] >= r["var95_1d_pct"] > 0 and r["max_drawdown_pct"] <= 0
    assert risk_numbers(closes[:10])["available"] is False


def test_committee_run(tmp_path):
    rs = Research(MarketsService(), LLM("none"), tmp_path / "research.json")
    assert rs.resolve("what about HDFC Bank?") == "HDFCBANK" and rs.resolve("zzzz qqqq") is None
    run = rs.start("HDFCBANK", wait=True)
    assert run["status"] == "completed" and run["done"] == 4 and run["round"] == 3 and run["target"] == "HDFCBANK"
    by = {a["id"]: a for a in run["agents"]}
    assert all(a["status"] == "done" and a["report"] and a["steps"] for a in run["agents"])
    assert [s["tool"] for s in by["bear_advocate"]["steps"]][-1] == "risk_metrics" and "**Risk metrics**" in by["bear_advocate"]["report"]
    d = run["decision"]
    assert d["action"] in ("long", "wait", "avoid") and 35 <= d["confidence"] <= 85 and d["stop_pct"] <= -5 and d["target_pct"] == round(-2 * d["stop_pct"], 1)  # noqa: E501
    assert (d["size_pct"] > 0) == (d["action"] == "long") and d["size_pct"] <= 10
    assert run["report"].startswith("## Portfolio Manager") and run["report"].endswith("Not investment advice.")
    assert rs.start("hdfcbank")["id"] == run["id"]                      # a repeat inside ten minutes reuses the run
    again = Research(MarketsService(), LLM("none"), tmp_path / "research.json")   # finished runs survive a restart
    assert again.get(run["id"])["decision"] == d and again.history()[0]["action"] == d["action"]
    assert again.get(run["id"])["source"] == rs.m.council.bars.name
    again._runs[run["id"]].pop("source")
    assert again.start("HDFCBANK", wait=True)["id"] != run["id"]


def test_research_routes():
    with _client() as c:
        old = c.get("/research?q=INFY", follow_redirects=False)
        assert old.status_code == 307 and old.headers["location"] == "/quant?q=INFY"
        assert 'href="/quant" aria-current="page"' in c.get("/quant").text
        assert 'href="/quant/compare"' in c.get("/quant").text
        assert '/static/js/compare.js' in c.get("/quant/compare").text
        assert 'href="/screener" aria-current="page"' in c.get("/screener").text
        p = c.get("/research/presets").json()
        assert p["presets"][0]["name"] == "investment_committee" and p["presets"][0]["rounds"] == 3 and len(p["examples"]) == 4 and p["llm"] is False  # noqa: E501
        assert c.post("/research/run", json={"query": ""}).status_code == 400
        assert c.post("/research/run", json={"query": "RELIANCE", "preset": "nope"}).status_code == 400
        run = c.post("/research/run", json={"query": "Reliance"}).json()
        assert run["target"] == "RELIANCE" and len(run["agents"]) == 4
        for _ in range(100):
            run = c.get("/research/run/" + run["id"]).json()
            if run["status"] in ("completed", "failed"):
                break
            time.sleep(0.1)
        assert run["status"] == "completed" and run["decision"]["risk_stance"] in ("support", "conditional support", "oppose")
        assert c.get("/research/runs").json()[0]["id"] == run["id"] and c.get("/research/run/nope").status_code == 404


class _FakeLLM:
    """A scripted tool-calling model: each agent calls tools on its first turn and answers with its judgement on the next."""
    provider, model, available, supports_tools = "fake", "m", True, True
    PLAN = {"Bull-side": (["get_market_data", "nope"], '**Bull thesis bullets**\n- Price above average\n```json\n{"points": [{"text": "Momentum +9 %", "weight": 2}]}\n```'),  # noqa: E501
            "Bear-side": (["risk_metrics"], '**Bear risk bullets**\n- Rich\n```json\n{"points": [{"text": "P/E 40", "weight": 1}]}\n```'),
            "Chief Risk": (["peer_comparison"], '**Risk review conclusion**\n- Oppose\n```json\n{"stance": "oppose"}\n```'),
            "Portfolio": None}

    def label(self):
        return "fake · m"

    def chat(self, system, messages, max_tokens=700, temperature=0.2):
        raise LLMError("fake 500: down")

    def chat_tools(self, messages, tools, max_tokens=900, temperature=0.2, choice="auto"):
        role = next(k for k in self.PLAN if k in messages[0]["content"])
        if self.PLAN[role] is None:
            raise LLMError("fake 500: down")
        names, final = self.PLAN[role]
        if not any(m["role"] == "tool" for m in messages):
            return {"content": None, "tool_calls": [{"id": f"c{i}", "function": {"name": n, "arguments": "{}"}} for i, n in enumerate(names)]}  # noqa: E501
        return {"content": final, "tool_calls": []}


def test_agentic_run_model_judges_rules_guard(tmp_path):
    run = Research(MarketsService(), _FakeLLM(), tmp_path / "r.json").start("HDFCBANK", wait=True)
    by = {a["id"]: a for a in run["agents"]}
    assert run["status"] == "completed" and run["agentic"] and [by[k]["mode"] for k in by] == ["model", "model", "model", "rules"]
    assert [s["tool"] for s in by["bull_advocate"]["steps"]] == ["get_market_data"]            # only what the model asked for
    assert by["bull_advocate"]["output"] == "1 bull points · score 2" and "```" not in by["bull_advocate"]["report"]
    assert by["risk_officer"]["output"].startswith("oppose · cap 0.0 %")                       # the model's stance, the desk's sizing
    assert "rules used" in by["portfolio_manager"]["note"] and by["portfolio_manager"]["report"].startswith("**PM decision statement**")
    assert run["decision"]["action"] == "avoid" and run["decision"]["size_pct"] == 0.0


def test_research_desk_run(tmp_path):
    """TradingAgents-shaped preset: lead plans, four specialists in parallel, a five-point rating with its sources."""
    run = Research(MarketsService(), LLM("none"), tmp_path / "r.json").start("INFY", "research_desk", wait=True)
    assert run["status"] == "completed" and run["round"] == 3 and run["done"] == 6
    by = {a["id"]: a for a in run["agents"]}
    assert [s["tool"] for s in by["macro_strategy"]["steps"]] == ["macro_regime"] and "factor_stats" in [s["tool"] for s in by["quant_research"]["steps"]]  # noqa: E501
    d = run["decision"]
    assert d["rating"] in ("buy", "overweight", "hold", "underweight", "sell") and d["desk_score"] == sum(d["scores"].values())
    assert d["action"] == {"buy": "long", "overweight": "long", "hold": "wait"}.get(d["rating"], "avoid")
    assert (d["size_pct"] > 0) == (d["action"] == "long") and d["stop_pct"] <= -5 and d["target_pct"] == round(-2 * d["stop_pct"], 1)
    assert len(d["sources"]) >= 8 and {"agent", "tool", "preview"} <= set(d["sources"][0])
    assert run["report"].startswith("## Lead · rating") and "**Rating**" in by["research_rating"]["report"]
    assert all(by[k]["report"].startswith("**Verdict**") for k in ("equity_research", "macro_strategy", "quant_research", "risk_analysis"))


def test_committee_report_matches_risk_override(tmp_path):
    model = _FakeLLM()
    model.PLAN = {**model.PLAN, "Portfolio": (["council_vote"], 'Go long\n```json\n{"action":"long"}\n```')}
    run = Research(MarketsService(), model, tmp_path / "r.json").start("INFY", wait=True)
    assert run["decision"]["action"] == "wait" and run["decision"]["size_pct"] == 0
    assert "WAIT Infosys" in run["report"] and "Go long" not in run["report"]


class _DeskLLM(_FakeLLM):
    """Specialists all score +2 and the lead says buy, but risk analysis opposes: the rating must stop at hold."""
    PLAN = {"Lead · plan": (["get_market_data"], '**Starting point**\n- Up\n```json\n{"questions": {"equity": "Is P/E fair?"}}\n```'),
            "Equity Research": (["get_financial_statements"], '**Verdict**\n- Good\n```json\n{"score": 5, "points": [{"text": "ROE 20 %", "weight": 2}]}\n```'),  # noqa: E501
            "Macro Strategy": (["macro_regime"], '**Verdict**\n- Good\n```json\n{"score": 2}\n```'),
            "Quant Research": (["factor_stats"], '**Verdict**\n- Good\n```json\n{"score": 2}\n```'),
            "Risk Analysis": (["risk_metrics"], '**Verdict**\n- No\n```json\n{"stance": "oppose"}\n```'),
            "Lead · rating": (["council_vote"], '**Rating**\n- Buy\n```json\n{"rating": "buy", "confidence": 99}\n```')}


def test_research_desk_model_rating_capped_by_risk(tmp_path):
    run = Research(MarketsService(), _DeskLLM(), tmp_path / "r.json").start("INFY", "research_desk", wait=True)
    by = {a["id"]: a for a in run["agents"]}
    assert run["status"] == "completed" and all(a["mode"] == "model" for a in run["agents"])
    assert by["research_lead"]["report"].startswith("**Starting point**") and by["equity_research"]["output"] == "+2 · 1 point"
    d = run["decision"]
    assert d["scores"] == {"equity": 2, "macro": 2, "quant": 2} and d["rating"] == "hold" and d["action"] == "wait"
    assert d["confidence"] == 95 and d["size_pct"] == 0.0 and d["risk_stance"] == "oppose"
    assert "HOLD Infosys" in by["research_rating"]["report"]
    assert "capped at hold" in run["report"] and "**Rating**\n- Buy" not in run["report"]
