"""Research teams: a small swarm of agents researches one stock and hands back a typed decision and a report.

The flow is a port of the swarm in HKUDS/Vibe-Trading (MIT licence, Copyright (c) 2026 Vibe-Trading Contributors):
a preset names agents and tasks, tasks form a graph through `depends_on`, each round runs the tasks whose inputs
are ready, every agent calls named tools and its report is handed to the tasks downstream. The first preset is
their Investment Committee: a bull-side and a bear-side researcher work in parallel, the chief risk officer
reviews both, the portfolio manager rules. Required outputs per agent follow that preset.

The second preset, Research Desk, follows the shape of TauricResearch/TradingAgents 1.0 (Apache-2.0): a lead agent
plans the research, four specialists (equity research, macro strategy, quant research, risk analysis) work in
parallel, and the lead rates the stock on a five-point scale (buy, overweight, hold, underweight, sell) with the
sources every number came from. Only the shape is ported; the prompts, tools and rules are Delta Desk's own.

What differs here: the tools read Delta Desk's own read model (bars, technicals, filings, peers, wire, council).

Two modes. With a tool-calling language model configured (llm.py: Groq, OpenRouter, DeepSeek, OpenAI) each agent is
a real agent: the model chooses which tools to call, reads the results and the upstream reports, writes its report
and returns its own judgement (the researchers their weighted points, the risk officer a stance, the portfolio
manager the action and a confidence). The desk keeps the guard rails as rules in both modes: stop distance and size
cap come from realised volatility, the target is twice the stop, and a long is refused when the risk officer
opposes. Without a model, or when a model call fails, the same agent is composed by rules (rules model v0).
Nothing here is calibrated against outcomes yet. Not advice.
"""
from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from deltadesk.markets.chat import find_symbol
from deltadesk.markets.llm import LLM, LLMError

PRESETS: dict[str, dict] = {
    "investment_committee": {
        "title": "Investment Committee",
        "description": "Long–short debate → risk review → PM final call.",
        "agents": [
            {"id": "bull_advocate", "role": "Bull-side Researcher",
             "tools": ["get_market_data", "technical_indicators", "get_financial_statements", "get_stock_news"],
             "brief": "Build the bullish case from technicals, fundamentals and sentiment. Sections: Bull thesis bullets; Technical detail; "  # noqa: E501
                      "Fundamental upside; Sentiment & flow support; Main risk to the bull case."},
            {"id": "bear_advocate", "role": "Bear-side Researcher",
             "tools": ["get_market_data", "technical_indicators", "get_financial_statements", "risk_metrics"],
             "brief": "Build the bear case: technical breakdown risk, valuation, fundamental deterioration, computed risk metrics. Sections: "  # noqa: E501
                      "Bear risk bullets; Technical breakdown risk; Valuation assessment; Risk metrics; What would disprove the bear case."},  # noqa: E501
            {"id": "risk_officer", "role": "Chief Risk Officer",
             "tools": ["risk_metrics", "peer_comparison"],
             "brief": "Review both cases independently. Sections: Risk review conclusion; Risk scorecard on bull points; Risk scorecard on "
                      "bear points; Blind-spot risks; Position sizing; Stop & hedge; Risk conditions."},
            {"id": "portfolio_manager", "role": "Portfolio Manager",
             "tools": ["council_vote"],
             "brief": "Make the final call. Sections: PM decision statement; Ruling on arguments; How risk input was used; Execution plan; "
                      "Targets & stops; Confidence & review triggers."},
        ],
        "tasks": [
            {"id": "task-bull", "agent_id": "bull_advocate", "depends_on": []},
            {"id": "task-bear", "agent_id": "bear_advocate", "depends_on": []},
            {"id": "task-risk", "agent_id": "risk_officer", "depends_on": ["task-bull", "task-bear"]},
            {"id": "task-decision", "agent_id": "portfolio_manager", "depends_on": ["task-risk"]},
        ],
    },
    "research_desk": {
        "title": "Research Desk",
        "description": "Lead plans → equity, macro, quant and risk in parallel → rating with sources.",
        "agents": [
            {"id": "research_lead", "role": "Lead · plan", "ask": "Which questions decide this stock?",
             "tools": ["get_market_data", "council_vote"],
             "brief": "Plan the research: one question for each specialist, built on what the price and the council already say. Sections: "  # noqa: E501
                      "Starting point; Questions for equity, macro, quant and risk."},
            {"id": "equity_research", "role": "Equity Research", "ask": "Are quality, growth and valuation better than peers?",
             "tools": ["get_financial_statements", "peer_comparison", "get_stock_news"],
             "brief": "Judge the business: quality, growth, valuation against sector peers, news. Sections: Verdict; Quality; Growth; "
                      "Valuation vs peers; News."},
            {"id": "macro_strategy", "role": "Macro Strategy", "ask": "Does the market and sector regime help or hurt?",
             "tools": ["macro_regime"],
             "brief": "Judge the backdrop: index trend, volatility regime, the stock's strength against its index and its sector. "
                      "Sections: Verdict; Index regime; Volatility; Relative strength."},
            {"id": "quant_research", "role": "Quant Research", "ask": "Do returns, trend and factors favour owning it?",
             "tools": ["get_market_data", "technical_indicators", "factor_stats"],
             "brief": "Judge the numbers: momentum, trend, mean reversion, beta and correlation to the index. Sections: Verdict; "
                      "Momentum & trend; Mean reversion; Beta & correlation."},
            {"id": "risk_analysis", "role": "Risk Analysis", "ask": "What could make this position lose, and how much?",
             "tools": ["risk_metrics", "get_stock_news"],
             "brief": "Judge what could make a position lose: tail loss, drawdown, volatility, bad news. Sections: Verdict; Loss scenarios; "  # noqa: E501
                      "Tail risk; Sizing & stop."},
            {"id": "research_rating", "role": "Lead · rating", "ask": "What is the rating, and which sources carry it?",
             "tools": ["council_vote"],
             "brief": "Rate the stock from the four specialist reports. Sections: Rating; What carried it; What argues against; Sizing; "
                      "Review triggers."},
        ],
        "tasks": [
            {"id": "task-plan", "agent_id": "research_lead", "depends_on": []},
            {"id": "task-equity", "agent_id": "equity_research", "depends_on": ["task-plan"]},
            {"id": "task-macro", "agent_id": "macro_strategy", "depends_on": ["task-plan"]},
            {"id": "task-quant", "agent_id": "quant_research", "depends_on": ["task-plan"]},
            {"id": "task-riskdesk", "agent_id": "risk_analysis", "depends_on": ["task-plan"]},
            {"id": "task-rating", "agent_id": "research_rating", "depends_on": ["task-plan", "task-equity", "task-macro", "task-quant", "task-riskdesk"]},  # noqa: E501
        ],
    },
}
for _a, _q in zip(PRESETS["investment_committee"]["agents"], ("Where do price trends, filings and news support the stock?",
                  "What could weaken the case or lead to losses?", "How large have the drawdowns been, and how much exposure could they justify?",  # noqa: E501
                  "How do the two cases compare after accounting for risk?"), strict=True):
    _a["ask"] = _q
RATINGS = ("sell", "underweight", "hold", "overweight", "buy")
EXAMPLES = [
    {"category": "Research teams", "title": "Investment Committee on HDFC Bank", "desc": "Bull and bear debate, risk review, PM call.", "query": "HDFCBANK"},  # noqa: E501
    {"category": "Research teams", "title": "Should the desk own Reliance?", "desc": "Four agents, one typed decision.", "query": "Reliance"},  # noqa: E501
    {"category": "Research teams", "title": "Stress-test the case for TCS", "desc": "VaR, drawdown, stop and size cap.", "query": "TCS"},
    {"category": "Research desk", "title": "Rate Infosys", "desc": "Plan, four specialists, one rating with sources.", "query": "INFY", "preset": "research_desk"},  # noqa: E501
]
SYSTEM = (
    "You are the {role} on Delta Desk's {team} for Indian markets. {brief}\n"
    "Write ONLY from the DATA block (JSON). Quote the numbers you use; if something is not in the data, say it is unavailable. "
    "The fields under 'computed' are final: restate them exactly, never change a stance, size, stop, target or confidence.\n"
    "FORMAT: markdown. One bold label per section (e.g. **Bull thesis bullets**) followed by 1 to 4 short bullets, each under 22 words. "
    "No headings, no preamble, no closing line. Under 220 words."
)
AGENT_SYSTEM = (
    "You are the {role} on Delta Desk's {team}, researching {name} ({target}, {sector}) on the Indian market. {brief}\n"
    "You have tools that read the desk's data for this stock. Decide which you need and call them before you answer; "
    "call a tool once, never guess a number. Use only numbers the tools or the upstream reports gave you; if something is missing, say so.\n"  # noqa: E501
    "{rule}\n"
    "FINAL ANSWER FORMAT: markdown, one bold label per section followed by 1 to 4 short bullets, each under 22 words, under 220 words in all. "  # noqa: E501
    "Then end with one fenced json block, exactly this shape: ```json\n{out}\n```"
)
OUT = {"bull_advocate": '{"points": [{"text": "evidence with its number", "weight": 2}]}',
       "bear_advocate": '{"points": [{"text": "risk with its number", "weight": 2}]}',
       "risk_officer": '{"stance": "support" | "conditional support" | "oppose"}',
       "portfolio_manager": '{"action": "long" | "wait" | "avoid", "confidence": 0-100}',
       "research_lead": '{"questions": {"equity": "...", "macro": "...", "quant": "...", "risk": "..."}}',
       "equity_research": '{"score": -2 to 2, "points": [{"text": "evidence with its number", "weight": 2}]}',
       "macro_strategy": '{"score": -2 to 2, "points": [{"text": "evidence with its number", "weight": 1}]}',
       "quant_research": '{"score": -2 to 2, "points": [{"text": "evidence with its number", "weight": 1}]}',
       "risk_analysis": '{"stance": "support" | "conditional support" | "oppose", "points": [{"text": "loss scenario with its number", "weight": 2}]}',  # noqa: E501
       "research_rating": '{"rating": "buy" | "overweight" | "hold" | "underweight" | "sell", "confidence": 0-100}'}
_SCORE = "Your judgement is the score: +2 clearly favours owning it, -2 clearly against, 0 mixed or missing data. List up to 5 points; do not pad."  # noqa: E501
RULE = {"bull_advocate": "In the json, list up to 6 points for the long case: weight 2 for strong evidence, 1 for moderate. Do not pad; weak cases get few points.",  # noqa: E501
        "bear_advocate": "In the json, list up to 6 points against owning it: weight 2 for a serious risk, 1 for a moderate one. Do not pad.",  # noqa: E501
        "risk_officer": "Sizing is fixed by the desk and must be stated, not changed: stop distance is the larger of 5 % and 1.65 x daily volatility x sqrt(10); "  # noqa: E501
                        "size cap is the smaller of 10 % and 100 / stop distance, and zero if you oppose. Your judgement is the stance.",
        "portfolio_manager": "The size cap, stop and target come from the risk review and are final. Your judgement is the action and how confident you are (0-100). "  # noqa: E501
                             "You cannot go long if the risk officer opposes.",
        "research_lead": "Do not judge the stock yet. Ask one question per specialist that the data can answer.",
        "equity_research": _SCORE, "macro_strategy": _SCORE, "quant_research": _SCORE,
        "risk_analysis": "Sizing is fixed by the desk and must be stated, not changed: stop distance is the larger of 5 % and 1.65 x daily volatility x sqrt(10); "  # noqa: E501
                         "size cap is the smaller of 10 % and 100 / stop distance, and zero if you oppose. Your judgement is the stance.",
        "research_rating": "The specialists' scores sum to the desk score (-6 to +6 from equity, macro and quant). Your judgement is the rating and "  # noqa: E501
                           "confidence; you cannot rate above hold when risk analysis opposes. Name the tool behind each number you cite."}
TOOL_DESC = {"get_market_data": "Price now, 1m / 3m / 1y returns, 50- and 200-day averages, 52-week range.",
             "technical_indicators": "Daily technical read: overall verdict, moving averages, RSI, ADX, MACD, verdict per timeframe.",
             "get_financial_statements": "Filings snapshot: P/E, P/B, EV/EBITDA, ROE, ROCE, debt, margins, 3-year growth, pros and cons.",
             "get_stock_news": "Latest headlines tagged to this stock with a good / bad / no-impact call each.",
             "risk_metrics": "Realised volatility, 1-day 95 % VaR and CVaR, max drawdown, worst day, distance from the high.",
             "peer_comparison": "Sector peers and their median P/E.",
             "council_vote": "The desk's ten rule agents voting on this stock at a 3-month horizon: stance and score.",
             "macro_regime": "NIFTY 50 trend (200-day average, 3-month return), India VIX, the stock's 3-month strength against the index and its sector peers.",  # noqa: E501
             "factor_stats": "Beta and correlation to NIFTY 50 over a year, 12-1 month momentum, 20-day z-score."}
MAX_TURNS = 6
LAYERS_MAX = 8
MAX_ACTIVE = 3
KEEP = 40
REUSE_S = 600.0


def _n(v, d: int = 1, suffix: str = "") -> str:
    return "—" if v is None else f"{v:,.{d}f}{suffix}"


def layers(tasks: list[dict]) -> list[list[dict]]:
    """Rounds of the task graph: a task runs in the first round after everything it depends on."""
    done: set[str] = set()
    left = list(tasks)
    out: list[list[dict]] = []
    while left and len(out) < LAYERS_MAX:
        ready = [t for t in left if set(t["depends_on"]) <= done]
        if not ready:
            raise ValueError("task graph has a cycle or an unknown dependency")
        out.append(ready)
        done |= {t["id"] for t in ready}
        left = [t for t in left if t["id"] not in done]
    return out


def risk_numbers(closes: list[float]) -> dict:
    """Asset-level risk from daily closes: realised volatility, 1-day 95 % historical VaR and CVaR, drawdown."""
    rets = [b / a - 1 for a, b in zip(closes[:-1], closes[1:], strict=False) if a]
    if len(rets) < 30:
        return {"available": False, "n": len(rets)}
    mean = sum(rets) / len(rets)
    sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (len(rets) - 1))
    srt = sorted(rets)
    k = max(1, int(len(srt) * 0.05))
    peak, mdd = closes[0], 0.0
    for c in closes:
        peak = max(peak, c)
        mdd = min(mdd, c / peak - 1)
    hi = max(closes)
    return {"available": True, "n": len(rets), "last": round(closes[-1], 2), "vol_daily_pct": round(sd * 100, 2), "vol_annual_pct": round(sd * math.sqrt(252) * 100, 1),  # noqa: E501
            "var95_1d_pct": round(-srt[k - 1] * 100, 2), "cvar95_1d_pct": round(-sum(srt[:k]) / k * 100, 2),
            "max_drawdown_pct": round(mdd * 100, 1), "worst_day_pct": round(srt[0] * 100, 2), "from_high_pct": round((closes[-1] / hi - 1) * 100, 1)}  # noqa: E501


class Research:
    def __init__(self, markets, llm: LLM | None = None, path: Path | str | None = None) -> None:
        self.m = markets
        self.llm = llm or LLM()
        self.path = Path(path or os.environ.get("DD_RESEARCH_STORE") or Path("data") / "research.json")
        self._runs: dict[str, dict] = {}
        self._lock = threading.Lock()
        try:
            for r in json.loads(self.path.read_text(encoding="utf-8")):
                self._runs[r["id"]] = r
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # ---- public --------------------------------------------------------------------------------------
    def presets(self) -> dict:
        return {"presets": [{"name": k, "title": p["title"], "description": p["description"],
                             "agents": [{"id": a["id"], "role": a["role"], "ask": a["ask"]} for a in p["agents"]], "rounds": len(layers(p["tasks"]))}  # noqa: E501
                            for k, p in PRESETS.items()],
                "examples": EXAMPLES, "model": self.llm.label(), "llm": self.llm.available, "agentic": self.llm.supports_tools}

    def resolve(self, query: str) -> str | None:
        q = (query or "").strip()
        if not q:
            return None
        if self.m.known(q.upper()) and self.m._name(q.upper())[1] == "stock":
            return q.upper()
        sym = find_symbol(q)
        if sym:
            return sym
        hits = [r for r in self.m.search(q, 5) if r.get("kind") == "stock"]
        return hits[0]["key"] if hits else None

    def start(self, query: str, preset: str = "investment_committee", wait: bool = False) -> dict:
        if preset not in PRESETS:
            raise ValueError(f"unknown preset {preset}")
        sym = self.resolve(query)
        if not sym:
            raise ValueError("no stock found in that request; name one, e.g. HDFCBANK or Reliance")
        p = PRESETS[preset]
        now = time.time()
        source = self.m.council.bars.name
        with self._lock:
            for r in self._runs.values():   # an identical recent run is reused, so repeat clicks cost nothing
                if r.get("source") != source or r.get("model") != self.llm.label():
                    continue
                if r["target"] == sym and r["preset"] == preset and r["status"] in ("running", "pending", "completed") and now - r["created"] < REUSE_S:  # noqa: E501
                    return self._view(r)
            if sum(1 for r in self._runs.values() if r["status"] in ("running", "pending")) >= MAX_ACTIVE:
                raise RuntimeError("three research runs are already in progress; try again in a moment")
            name, _, sector = self.m._name(sym)
            task_of = {t["agent_id"]: t["id"] for t in p["tasks"]}
            run = {"id": uuid.uuid4().hex[:12], "preset": preset, "title": p["title"], "query": query.strip()[:200], "target": sym, "name": name,  # noqa: E501
                   "sector": sector, "status": "pending", "round": 0, "rounds": len(layers(p["tasks"])), "created": now, "finished": None,
                   "source": source, "model": self.llm.label(), "agentic": self.llm.supports_tools,
                   "decision": None, "report": "", "error": "",
                   "agents": [{"id": a["id"], "role": a["role"], "task": task_of[a["id"]], "status": "waiting", "tool": "", "started": None,
                               "elapsed_s": None, "steps": [], "output": "", "report": "", "error": "", "mode": "", "note": ""} for a in p["agents"]]}  # noqa: E501
            self._runs[run["id"]] = run
        if wait:
            self._execute(run)
        else:
            threading.Thread(target=self._execute, args=(run,), daemon=True, name=f"research-{run['id']}").start()
        return self._view(run)

    def get(self, run_id: str) -> dict | None:
        with self._lock:
            r = self._runs.get(run_id)
            return self._view(r) if r else None

    def history(self, limit: int = 12) -> list[dict]:
        with self._lock:
            rows = sorted(self._runs.values(), key=lambda r: -r["created"])[:limit]
            return [{"id": r["id"], "target": r["target"], "name": r["name"], "title": r["title"], "status": r["status"], "created": r["created"],  # noqa: E501
                     "preset": r["preset"], "rating": (r.get("decision") or {}).get("rating"), "action": (r.get("decision") or {}).get("action"), "confidence": (r.get("decision") or {}).get("confidence")} for r in rows]  # noqa: E501

    @staticmethod
    def _view(r: dict) -> dict:
        out = json.loads(json.dumps(r, default=str))
        now = time.time()
        for a in out["agents"]:
            if a["status"] == "running" and a["started"]:
                a["elapsed_s"] = round(now - a["started"], 1)
        out["elapsed_s"] = round((r["finished"] or now) - r["created"], 1)
        out["done"] = sum(1 for a in out["agents"] if a["status"] in ("done", "failed"))
        return out

    # ---- runtime ---------------------------------------------------------------------------------------
    def _execute(self, run: dict) -> None:
        p = PRESETS[run["preset"]]
        agents = {a["id"]: a for a in p["agents"]}
        state = {a["id"]: a for a in run["agents"]}
        memo: dict[str, dict] = {}
        memo_lock = threading.Lock()
        results: dict[str, dict] = {}
        run["status"] = "running"
        try:
            for i, layer in enumerate(layers(p["tasks"]), 1):
                run["round"] = i

                def work(task: dict) -> None:
                    st = state[task["agent_id"]]
                    spec = agents[task["agent_id"]]
                    st["status"], st["started"] = "running", time.time()
                    try:
                        upstream = {d: results[d] for d in task["depends_on"]}
                        data, text, over = None, "", {}
                        if self.llm.supports_tools:
                            try:
                                data, text, over = self._agentic(spec, run, st, upstream, memo, memo_lock)
                            except (LLMError, ValueError) as exc:   # the agent falls back to rules and says so on its row
                                data, st["note"] = None, f"model call failed, rules used: {exc}"[:200]
                        st["mode"] = "rules" if data is None else "model"
                        called = {s["tool"] for s in st["steps"]}
                        data = data or {}
                        for t in spec["tools"]:   # what the guard-rail rules need; a step only when the rules agent fetches it first
                            if t not in data:
                                data[t] = self._tool(run["target"], t, None if t in called or st["mode"] == "model" else st, memo, memo_lock)  # noqa: E501
                        res = COMPOSE[spec["id"]](run, data, upstream, over)
                        # The structured decision includes the risk limits. A model draft
                        # can still describe its original proposal, including a vetoed long.
                        if "decision" not in res:
                            res["text"] = text or self._write(spec, run, data, upstream, res)
                        results[task["id"]] = res
                        st["report"], st["output"], st["status"] = res["text"], res["line"], "done"
                    except Exception as exc:  # noqa: BLE001 - one agent failing is shown on its row, the run reports it
                        st["status"], st["error"], st["output"] = "failed", str(exc)[:200], str(exc)[:200]
                        raise
                    finally:
                        st["tool"] = ""
                        st["elapsed_s"] = round(time.time() - st["started"], 1)
                with ThreadPoolExecutor(max_workers=len(layer)) as ex:
                    list(ex.map(work, layer))
            last = results[p["tasks"][-1]["id"]]
            run["decision"] = last.get("decision")
            if run["decision"] is not None and run["preset"] == "research_desk":   # citations: every tool call that fed the rating
                run["decision"]["sources"] = [{"agent": state[a["id"]]["role"], "tool": s["tool"], "status": s["status"], "preview": s["preview"]}  # noqa: E501
                                              for a in p["agents"] for s in state[a["id"]]["steps"]]
            run["report"] = "\n\n".join(f"## {a['role']}\n\n{state[a['id']]['report']}" for a in reversed(p["agents"])) + "\n\nNot investment advice."  # noqa: E501
            run["status"] = "completed"
        except Exception as exc:  # noqa: BLE001
            run["status"], run["error"] = "failed", str(exc)[:300]
        run["finished"] = time.time()
        self._save()

    def _agentic(self, spec: dict, run: dict, st: dict, upstream: dict, memo: dict, memo_lock: threading.Lock) -> tuple[dict, str, dict]:
        """The model drives: it picks tools, reads what they return, then writes the report and its judgement."""
        schemas = [{"type": "function", "function": {"name": k, "description": v, "parameters": {"type": "object", "properties": {}}}}
                   for k, v in TOOL_DESC.items()]
        ask = f"Research {run['name']} ({run['target']}) and report to the {run['title'].lower()}."
        for k, v in upstream.items():
            ask += f"\n\nUPSTREAM {k} ({v['line']}):\n{v['text'][:1500]}\nCOMPUTED: {json.dumps(v.get('computed', {}), default=str)[:900]}"
        msgs: list[dict] = [{"role": "system", "content": AGENT_SYSTEM.format(role=spec["role"], brief=spec["brief"], name=run["name"], target=run["target"], team=run["title"].lower(),  # noqa: E501
                                                                           sector=run["sector"] or "no sector", rule=RULE[spec["id"]], out=OUT[spec["id"]])},  # noqa: E501
                            {"role": "user", "content": ask}]
        data: dict[str, dict] = {}
        for turn in range(MAX_TURNS):
            last = turn == MAX_TURNS - 1
            m = self.llm.chat_tools(msgs, schemas, choice="none" if last else "auto")
            calls = [] if last else m["tool_calls"]
            if not calls:
                text = (m["content"] or "").strip()
                if not data and turn == 0:   # an answer with no evidence is not research
                    msgs += [{"role": "assistant", "content": text or "…"}, {"role": "user", "content": "Call the tools you need first, then answer."}]  # noqa: E501
                    continue
                if not text:
                    raise ValueError("the model returned no report")
                return data, *_split(text)
            msgs.append({"role": "assistant", "content": m["content"] or "", "tool_calls": calls})
            for c in calls:
                name = (c.get("function") or {}).get("name", "")
                if name in TOOLS:
                    hit = data[name] = self._tool(run["target"], name, st, memo, memo_lock)
                    content = json.dumps({k: v for k, v in hit.items() if k != "preview"}, ensure_ascii=False, default=str)[:2500]
                else:
                    content = json.dumps({"error": f"unknown tool {name}", "tools": list(TOOLS)})
                msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": content})
        raise ValueError("the model did not finish")

    def _tool(self, sym: str, tool: str, st: dict | None, memo: dict, memo_lock: threading.Lock) -> dict:
        step = {"tool": tool, "status": "running", "elapsed_ms": None, "preview": ""}
        if st is not None:
            st["steps"].append(step)
            st["tool"] = tool
        t0 = time.time()
        try:
            with memo_lock:
                hit = memo.get(tool)
            if hit is None:
                hit = TOOLS[tool](self.m, sym, memo)
                with memo_lock:
                    memo[tool] = hit
            step["status"], step["preview"] = "ok", hit.get("preview", "")
            return hit
        except Exception as exc:  # noqa: BLE001 - a failed tool is a step with an error; the agent works with what it has
            step["status"], step["preview"] = "error", str(exc)[:160]
            return {"available": False, "preview": str(exc)[:160]}
        finally:
            step["elapsed_ms"] = int((time.time() - t0) * 1000)

    def _write(self, spec: dict, run: dict, data: dict, upstream: dict, res: dict) -> str:
        if not self.llm.available:
            return res["text"]
        block = {"target": run["target"], "name": run["name"], "sector": run["sector"], "computed": res.get("computed", {}),
                 "points": res.get("points", []), "tools": {k: {x: y for x, y in v.items() if x != "raw"} for k, v in data.items()},
                 "upstream": {k: {"line": v["line"], "points": v.get("points", []), "computed": v.get("computed", {})} for k, v in upstream.items()}}  # noqa: E501
        try:
            text = self.llm.chat(SYSTEM.format(role=spec["role"], brief=spec["brief"], team=run["title"].lower()) + "\n\nDATA:\n" + json.dumps(block, ensure_ascii=False, default=str),  # noqa: E501
                                 [{"role": "user", "content": f"Write your report on {run['name']} ({run['target']})."}], max_tokens=600).strip()  # noqa: E501
            return text or res["text"]
        except LLMError:
            return res["text"]

    def _save(self) -> None:
        with self._lock:
            rows = sorted(self._runs.values(), key=lambda r: -r["created"])
            for r in rows[KEEP:]:
                self._runs.pop(r["id"], None)
            keep = [r for r in rows[:KEEP] if r["status"] in ("completed", "failed")]
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(keep, default=str), encoding="utf-8")
            except OSError:
                pass


# ---- tools: each returns facts plus a one-line preview for the step row ------------------------------------
def _closes(m, sym: str, memo: dict) -> list[float]:
    if "_closes" not in memo:
        memo["_closes"] = [b["close"] for b in m.bars(sym, "1y")["bars"] if b.get("close")]
    return memo["_closes"]


def t_market(m, sym: str, memo: dict) -> dict:
    c = _closes(m, sym, memo)
    if len(c) < 30:
        return {"available": False, "preview": f"{len(c)} daily bars, not enough"}
    q = m.quotes.quotes([sym]).get(sym)
    last = c[-1]
    ret = lambda n: round((last / c[-n - 1] - 1) * 100, 1) if len(c) > n else None  # noqa: E731
    sma = lambda n: round(sum(c[-n:]) / n, 2) if len(c) >= n else None  # noqa: E731
    hi, lo = max(c), min(c)
    return {"available": True, "last": round(last, 2), "change_pct": q.change_pct if q else None, "bars": len(c), "ret_1m": ret(21), "ret_3m": ret(63),  # noqa: E501
            "ret_1y": round((last / c[0] - 1) * 100, 1), "sma50": sma(50), "sma200": sma(200), "high_52w": round(hi, 2), "low_52w": round(lo, 2),  # noqa: E501
            "range_pos": round((last - lo) / (hi - lo), 2) if hi > lo else 0.5, "source": m.council.bars.name,
            "preview": f"{len(c)} daily bars · last {last:,.2f} · 3m {_n(ret(63), 1, ' %')}"}


def t_technicals(m, sym: str, memo: dict) -> dict:
    t = m.technicals(sym, "daily")
    sm = t.get("summary") or {}
    ind = {i["name"]: i for i in t.get("indicators", [])}
    val = lambda k: (ind.get(k) or {}).get("value")  # noqa: E731
    return {"available": bool(sm), "overall": sm.get("overall", "—"), "ma": (sm.get("moving_averages") or {}).get("verdict", "—"),
            "ind": (sm.get("indicators") or {}).get("verdict", "—"), "rsi": val("RSI (14)"), "adx": val("ADX (14)"),
            "macd": (ind.get("MACD (12,26)") or {}).get("action", "—"),
            "timeframes": [{"tf": s["label"], "verdict": s["verdict"]} for s in t.get("strip", [])],
            "preview": f"daily {sm.get('overall', '—')} · RSI {_n(val('RSI (14)'), 0)} · ADX {_n(val('ADX (14)'), 0)}"}


def t_statements(m, sym: str, memo: dict) -> dict:
    f = m.fundamentals(sym)
    if not f or f.get("error"):
        return {"available": False, "preview": "no filings from this data source"}
    s = f.get("snapshot") or {}
    keys = ("pe", "pb", "ev_ebitda", "roe", "roce", "debt_equity", "interest_coverage", "net_margin", "revenue_cagr_3y", "eps_cagr_3y",
            "dividend_yield", "market_cap_cr", "fcf_ttm_cr")
    return {"available": True, **{k: s.get(k) for k in keys}, "pros": (f.get("pros") or [])[:3], "cons": (f.get("cons") or [])[:3],
            "preview": f"P/E {_n(s.get('pe'))} · ROE {_n(s.get('roe'), 1, ' %')} · D/E {_n(s.get('debt_equity'), 2)}"}


def t_news(m, sym: str, memo: dict) -> dict:
    rows = m.news.feed(symbols=[sym], limit=8)["entries"]
    good, bad = sum(1 for h in rows if h["impact"] == "good"), sum(1 for h in rows if h["impact"] == "bad")
    return {"available": True, "count": len(rows), "good": good, "bad": bad, "headlines": [{"title": h["title"], "impact": h["impact"]} for h in rows[:4]],  # noqa: E501
            "preview": f"{len(rows)} headlines · {good} good · {bad} bad"}


def t_risk(m, sym: str, memo: dict) -> dict:
    r = risk_numbers(_closes(m, sym, memo))
    if not r["available"]:
        return {**r, "preview": "not enough bars for risk metrics"}
    return {**r, "preview": f"VaR 95 % 1d {r['var95_1d_pct']} % · max drawdown {r['max_drawdown_pct']} % · vol {r['vol_annual_pct']} %"}


def t_peers(m, sym: str, memo: dict) -> dict:
    p = m.peers(sym)
    pes = sorted(r["pe"] for r in p["rows"][1:] if r.get("pe"))
    med = (pes[len(pes) // 2] if len(pes) % 2 else (pes[len(pes) // 2 - 1] + pes[len(pes) // 2]) / 2) if pes else None
    return {"available": bool(p["rows"]), "sector": p["sector"], "peers": [r["symbol"] for r in p["rows"][1:]], "median_pe": med,
            "preview": f"{max(0, len(p['rows']) - 1)} peers in {p['sector'] or 'no sector'}" + (f" · median P/E {med:.1f}" if med else "")}


def t_council(m, sym: str, memo: dict) -> dict:
    c = m.council_run(sym, "3mo")
    v = c["verdict"]
    return {"available": True, "stance": v["stance"], "score": v["score"], "confidence": v["confidence"], "horizon": c["horizon_label"],
            "preview": f"council at 3 months: {v['stance']} {v['score']:+.2f}"}


INDEX = "NIFTY50"


def _rets(c: list[float]) -> list[float]:
    return [b / a - 1 for a, b in zip(c[:-1], c[1:], strict=False) if a]


def _r(c: list[float], n: int) -> float | None:
    return round((c[-1] / c[-n - 1] - 1) * 100, 1) if len(c) > n and c[-n - 1] else None


def t_macro(m, sym: str, memo: dict) -> dict:
    ix = [b["close"] for b in m.bars(INDEX, "1y")["bars"] if b.get("close")]
    c = _closes(m, sym, memo)
    if len(ix) < 60 or len(c) < 64:
        return {"available": False, "preview": "not enough index or stock bars"}
    sma200 = sum(ix[-200:]) / min(200, len(ix))
    vix = m.quotes.quotes(["INDIAVIX"]).get("INDIAVIX")
    peers = m.peers(sym, limit=5)
    rel = []
    for r in peers["rows"][1:]:
        pc = [b["close"] for b in m.bars(r["symbol"], "6m")["bars"] if b.get("close")]
        if _r(pc, 63) is not None:
            rel.append(_r(pc, 63))
    sector = round(sum(rel) / len(rel), 1) if rel else None
    ix3, me3 = _r(ix, 63), _r(c, 63)
    out = {"available": True, "index": INDEX, "index_last": round(ix[-1], 2), "index_above_200d": ix[-1] > sma200,
           "index_vs_200d_pct": round((ix[-1] / sma200 - 1) * 100, 1), "index_ret_3m": ix3, "vix": vix.ltp if vix else None,
           "stock_ret_3m": me3, "vs_index_3m": round(me3 - ix3, 1) if None not in (me3, ix3) else None,
           "sector": peers["sector"], "sector_ret_3m": sector, "vs_sector_3m": round(me3 - sector, 1) if None not in (me3, sector) else None}  # noqa: E501
    out["preview"] = (f"NIFTY {'above' if out['index_above_200d'] else 'below'} 200-day ({out['index_vs_200d_pct']:+.1f} %) · VIX {_n(out['vix'], 1)}"  # noqa: E501
                      f" · vs index {_n(out['vs_index_3m'], 1, ' pts')}")
    return out


def t_factors(m, sym: str, memo: dict) -> dict:
    ix = [b["close"] for b in m.bars(INDEX, "1y")["bars"] if b.get("close")]
    c = _closes(m, sym, memo)
    n = min(len(ix), len(c))
    if n < 60:
        return {"available": False, "preview": "not enough bars for factor statistics"}
    a, b = _rets(c[-n:]), _rets(ix[-n:])
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=False)) / (len(a) - 1)
    va, vb = (sum((x - mu) ** 2 for x in xs) / (len(xs) - 1) for xs, mu in ((a, ma), (b, mb)))
    beta = cov / vb if vb else None
    corr = cov / math.sqrt(va * vb) if va and vb else None
    mom = round((c[-22] / c[0] - 1) * 100, 1) if len(c) > 200 and c[0] else None   # 12-1: a year of return, skipping the last month
    w = c[-20:]
    mu = sum(w) / 20
    sd = math.sqrt(sum((x - mu) ** 2 for x in w) / 19)
    z = round((c[-1] - mu) / sd, 2) if sd else 0.0
    out = {"available": True, "index": INDEX, "days": len(a), "beta": round(beta, 2) if beta is not None else None,
           "correlation": round(corr, 2) if corr is not None else None, "momentum_12_1_pct": mom, "zscore_20d": z}
    out["preview"] = f"beta {_n(out['beta'], 2)} · corr {_n(out['correlation'], 2)} · 12-1 {_n(mom, 1, ' %')} · z {z:+.2f}"
    return out


TOOLS = {"get_market_data": t_market, "technical_indicators": t_technicals, "get_financial_statements": t_statements, "get_stock_news": t_news,  # noqa: E501
         "risk_metrics": t_risk, "peer_comparison": t_peers, "council_vote": t_council, "macro_regime": t_macro, "factor_stats": t_factors}  # noqa: E501


def _split(text: str) -> tuple[str, dict]:
    """A model answer is prose followed by one json block: return the prose and the parsed judgement ({} if unreadable)."""
    m = list(re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S))
    raw, cut = (m[-1].group(1), m[-1].start()) if m else (None, None)
    if raw is None:
        i = text.rfind("\n{")
        raw, cut = (text[i + 1:], i) if i >= 0 else (None, None)
    try:
        over = json.loads(raw) if raw else {}
    except ValueError:
        over = {}
    if not isinstance(over, dict):
        over = {}
    return (text[:cut].strip() if cut is not None and over else text), over


def _model_points(over: dict | None) -> list[dict] | None:
    raw = (over or {}).get("points")
    if not isinstance(raw, list):
        return None
    out = []
    for p in raw[:6]:
        if isinstance(p, dict) and str(p.get("text", "")).strip():
            w = 2 if str(p.get("weight")) in ("2", "high") else 1
            out.append({"text": str(p["text"]).strip()[:200], "weight": w, "confidence": "high" if w > 1 else "medium"})
    return out


# ---- agents: rules compose the points, the numbers and the fallback prose ----------------------------------
def _points(data: dict, side: str) -> list[dict]:
    """Evidence for one side, each point with the weight the committee gives it (high 2, medium 1)."""
    pts: list[dict] = []

    def add(text: str, w: int = 1) -> None:
        pts.append({"text": text, "weight": w, "confidence": "high" if w > 1 else "medium"})
    mk, ta, fs, nw = (data.get(k) or {} for k in ("get_market_data", "technical_indicators", "get_financial_statements", "get_stock_news"))
    bull = side == "bull"
    if mk.get("available"):
        last = mk["last"]
        for n, w in ((200, 2), (50, 1)):
            s = mk.get(f"sma{n}")
            if s and (last > s) == bull:
                add(f"Price {last:,.2f} is {'above' if bull else 'below'} its {n}-day average {s:,.2f}", w)
        r3 = mk.get("ret_3m")
        if r3 is not None and abs(r3) >= 5 and (r3 > 0) == bull:
            add(f"3-month return {r3:+.1f} %")
        if bull and mk["range_pos"] >= 0.85:
            add(f"Trading in the top of its 52-week range ({mk['range_pos'] * 100:.0f} %)")
        if not bull and mk["range_pos"] <= 0.25:
            add(f"Near the bottom of its 52-week range ({mk['range_pos'] * 100:.0f} %)")
    if ta.get("available"):
        ov = ta["overall"].lower()
        if ("buy" in ov) == bull and ov not in ("neutral", "—"):
            add(f"Daily technical read is {ta['overall']} (moving averages {ta['ma'].lower()}, indicators {ta['ind'].lower()})", 2 if "strong" in ov else 1)  # noqa: E501
        rsi = ta.get("rsi")
        if rsi is not None and rsi >= 70 and not bull:
            add(f"RSI {rsi:.0f} is stretched")
        if rsi is not None and rsi <= 30 and bull:
            add(f"RSI {rsi:.0f} is washed out")
    if fs.get("available"):
        checks = (("roe", 18, 10, "ROE {:.1f} %"), ("revenue_cagr_3y", 12, 5, "Revenue growth {:.1f} % a year over three years"),
                  ("eps_cagr_3y", 12, 0, "EPS growth {:.1f} % a year over three years"))
        for key, good, weak, label in checks:
            v = fs.get(key)
            if v is not None and ((bull and v >= good) or (not bull and v < weak)):
                add(label.format(v))
        de = fs.get("debt_equity")
        if de is not None and ((bull and de <= 0.5) or (not bull and de >= 1.5)):
            add(f"Debt to equity {de:.2f}")
        pe = fs.get("pe")
        if pe is not None and ((bull and pe < 18) or (not bull and pe > 40)):
            add(f"P/E {pe:.1f}× is {'modest' if bull else 'rich'}")
        for t in fs.get("pros" if bull else "cons", [])[:2]:
            add(str(t))
    if nw.get("available") and nw.get("good" if bull else "bad", 0) > nw.get("bad" if bull else "good", 0):
        add(f"Wire: {nw['good']} good-impact and {nw['bad']} bad-impact headlines")
    return pts[:6]


def _bullets(pts: list[dict], key: str = "confidence") -> str:
    return "\n".join(f"- {p['text']} ({p[key]})" for p in pts) or "- Nothing in the data argues this side."


def bull(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    mine = _model_points(over)
    pts = _points(data, "bull") if mine is None else mine
    mk, ta, fs, nw = (data.get(k) or {} for k in ("get_market_data", "technical_indicators", "get_financial_statements", "get_stock_news"))
    score = sum(p["weight"] for p in pts)
    text = (f"**Bull thesis bullets**\n{_bullets(pts)}\n\n"
            f"**Technical detail**\n- Daily read {ta.get('overall', '—')}; MACD {ta.get('macd', '—')}; RSI {_n(ta.get('rsi'), 0)}; ADX {_n(ta.get('adx'), 0)}\n"  # noqa: E501
            f"- 50-day {_n(mk.get('sma50'), 2)} · 200-day {_n(mk.get('sma200'), 2)} · 52-week high {_n(mk.get('high_52w'), 2)}\n\n"
            "**Fundamental upside**\n" + (f"- P/E {_n(fs.get('pe'))}× · ROE {_n(fs.get('roe'), 1, ' %')} · EPS growth {_n(fs.get('eps_cagr_3y'), 1, ' %')} a year"  # noqa: E501
                                          if fs.get("available") else "- Filings unavailable from this data source") + "\n\n"
            f"**Sentiment & flow support**\n- {nw.get('preview', 'no headlines')}\n\n"
            "**Main risk to the bull case**\n- A close below the 200-day average or a cut to earnings growth breaks it")
    return {"points": pts, "score": score, "computed": {"bull_score": score, "points": len(pts)}, "text": text,
            "line": f"{len(pts)} bull points · score {score}"}


def bear(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    mine = _model_points(over)
    pts = _points(data, "bear") if mine is None else mine
    rk, mk, ta, fs = (data.get(k) or {} for k in ("risk_metrics", "get_market_data", "technical_indicators", "get_financial_statements"))
    if mine is None and rk.get("available") and rk["max_drawdown_pct"] <= -25:
        pts.append({"text": f"Max drawdown {rk['max_drawdown_pct']} % inside the sample", "weight": 1, "confidence": "medium"})
    if mine is None and rk.get("available") and rk["vol_annual_pct"] >= 40:
        pts.append({"text": f"Realised volatility {rk['vol_annual_pct']} % a year", "weight": 1, "confidence": "medium"})
    for p in pts:
        p["severity"] = p["confidence"]
    score = sum(p["weight"] for p in pts)
    risk = (f"- 1-day 95 % VaR {rk['var95_1d_pct']} % · CVaR {rk['cvar95_1d_pct']} % (historical, {rk['n']} daily returns)\n"
            f"- Max drawdown {rk['max_drawdown_pct']} % · worst day {rk['worst_day_pct']} % · volatility {rk['vol_annual_pct']} % a year"
            if rk.get("available") else "- Risk metrics unavailable: not enough bars")
    text = (f"**Bear risk bullets**\n{_bullets(pts, 'severity')}\n\n"
            f"**Technical breakdown risk**\n- Daily read {ta.get('overall', '—')}; {_n(rk.get('from_high_pct'), 1, ' %')} from the 52-week high of {_n(mk.get('high_52w'), 2)}\n\n"  # noqa: E501
            "**Valuation assessment**\n" + (f"- P/E {_n(fs.get('pe'))}× · P/B {_n(fs.get('pb'), 2)} · EV/EBITDA {_n(fs.get('ev_ebitda'))}; no DCF is run here"  # noqa: E501
                                            if fs.get("available") else "- Filings unavailable, so no valuation read") + "\n\n"
            f"**Risk metrics**\n{risk}\n\n"
            "**What would disprove the bear case**\n- Price holding above the 200-day average with earnings growth intact")
    return {"points": pts, "score": score, "computed": {"bear_score": score, "points": len(pts)}, "text": text,
            "line": f"{len(pts)} bear points · score {score}"}


def risk_officer(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    b, s = up["task-bull"], up["task-bear"]
    rk, pe = data.get("risk_metrics") or {}, data.get("peer_comparison") or {}
    net = b["score"] - s["score"]
    vol = rk.get("vol_annual_pct")
    stance = "oppose" if net <= -2 else "support" if net >= 2 and (vol or 0) < 40 else "conditional support"
    said = str((over or {}).get("stance", "")).strip().lower()
    if said in ("support", "conditional support", "oppose"):   # the model's judgement; sizing below stays a rule
        stance = said
    # stop distance: the larger of 5 % and a 10-session 95 % move; size so a stop-out costs 1 % of the portfolio, capped at 10 %
    dist = max(5.0, 1.65 * (rk.get("vol_daily_pct") or 1.5) * math.sqrt(10))
    cap = 0.0 if stance == "oppose" else round(min(10.0, 100.0 / dist), 1)
    blind = []
    if not (b.get("points") and s.get("points")):
        blind.append("One side found no evidence in the data; the debate is thin")
    if not rk.get("available"):
        blind.append("Risk metrics could not be computed; sizing uses a default 1.5 % daily move")
    if pe.get("median_pe") is None:
        blind.append("No peer valuation from this data source")
    blind.append("Earnings dates, pledged shares and block deals are not in the desk's data")
    score = lambda pts: "\n".join(f"- {p['text']}: reliability {3 + p['weight']}/5" for p in pts[:4]) or "- No points to score"  # noqa: E731
    cond = {"support": "- None beyond the stop", "oppose": "- Revisit only after the bear points clear",
            "conditional support": "- Enter only while price holds its 200-day average; cut on the stop without averaging down"}[stance]
    text = (f"**Risk review conclusion**\n- {stance.capitalize()}: bull score {b['score']} against bear score {s['score']}"
            + (f", volatility {vol} % a year" if vol else "") + "\n\n"
            f"**Risk scorecard on bull points**\n{score(b.get('points', []))}\n\n**Risk scorecard on bear points**\n{score(s.get('points', []))}\n\n"  # noqa: E501
            "**Blind-spot risks**\n" + "\n".join(f"- {x}" for x in blind[:3]) + "\n\n"
            f"**Position sizing**\n- Not more than {cap:.1f} % of the portfolio (a stop-out then costs at most about 1 %)\n\n"
            f"**Stop & hedge**\n- Stop {dist:.1f} % below entry; no hedge priced, options data is not wired to this desk\n\n"
            f"**Risk conditions**\n{cond}")
    return {"points": blind, "text": text, "line": f"{stance} · cap {cap:.1f} % · stop -{dist:.1f} %",
            "computed": {"stance": stance, "size_cap_pct": cap, "stop_distance_pct": round(dist, 1), "bull_score": b["score"], "bear_score": s["score"],  # noqa: E501
                         "net": net, "risk": {k: v for k, v in rk.items() if k != "preview"}}}


def portfolio_manager(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    r = up["task-risk"]["computed"]
    cn = data.get("council_vote") or {}
    net, stance = r["net"], r["stance"]
    action = "avoid" if stance == "oppose" or net <= -2 else "long" if net >= 2 else "wait"
    said = str((over or {}).get("action", "")).strip().lower()
    if said in ("long", "wait", "avoid"):   # the model's call; a long against the risk office is refused
        action = "wait" if said == "long" and stance == "oppose" else said
    agree = cn.get("available") and {"long": "buy", "avoid": "sell", "wait": "hold"}[action] == cn.get("stance")
    conf = int(max(35, min(85, 50 + 6 * abs(net) + (8 if agree else -6 if cn.get("available") else 0))))
    try:
        conf = int(max(5, min(95, float((over or {})["confidence"]))))
    except (KeyError, TypeError, ValueError):
        pass
    entry = (r.get("risk") or {}).get("last")
    decision = {"action": action, "confidence": conf, "risk_stance": stance, "size_pct": r["size_cap_pct"] if action == "long" else 0.0,
                "stop_pct": -r["stop_distance_pct"], "target_pct": round(2 * r["stop_distance_pct"], 1), "horizon": "3 months",
                "bull_score": r["bull_score"], "bear_score": r["bear_score"], "council": cn.get("stance"), "entry": entry}
    first = decision["size_pct"] / 2
    plan = (f"- First tranche {first:.1f} %, add the second half after a close above entry +{r['stop_distance_pct'] / 2:.1f} %\n- Hard stop {decision['stop_pct']:.1f} %; "  # noqa: E501
            f"target +{decision['target_pct']:.1f} % (2 to 1)") if action == "long" else "- No position; re-run the committee when the scores change"  # noqa: E501
    text = (f"**PM decision statement**\n- {action.upper()} {run['name']}: bull {r['bull_score']} against bear {r['bear_score']}, risk office says {stance}\n\n"  # noqa: E501
            f"**Ruling on arguments**\n- Net score {net:+d}; a long needs +2 or better, an avoid −2 or worse\n"
            f"- Council at three months: {cn.get('stance', 'unavailable')}" + (" (agrees)" if agree else "") + "\n\n"
            f"**How risk input was used**\n- Size cap {r['size_cap_pct']:.1f} % and stop -{r['stop_distance_pct']:.1f} % accepted as given\n\n"  # noqa: E501
            f"**Execution plan**\n{plan}\n\n"
            f"**Targets & stops**\n- Stop {decision['stop_pct']:.1f} % · target +{decision['target_pct']:.1f} % · horizon {decision['horizon']}\n\n"  # noqa: E501
            f"**Confidence & review triggers**\n- Confidence {conf} %; review on a stop-out, a 200-day cross or new filings")
    return {"decision": decision, "computed": decision, "text": text, "line": f"{action} · confidence {conf} %"}


# ---- research desk: a lead plans, four specialists score -2..+2, the lead rates ----------------------------
def _clamp(v, lo: int, hi: int) -> int | None:
    try:
        return int(max(lo, min(hi, round(float(v)))))
    except (TypeError, ValueError):
        return None


def _desk(label: str, sections: list[tuple[str, list[str]]], pts: list[dict], score: int, over: dict | None) -> dict:
    mine = _model_points(over)
    pts = pts if mine is None else mine
    said = _clamp((over or {}).get("score"), -2, 2)
    score = score if said is None else said
    verdict = "favours owning it" if score > 0 else "argues against" if score < 0 else "mixed"
    body = "\n\n".join(f"**{h}**\n" + ("\n".join(f"- {x}" for x in xs) or "- Unavailable from this data source") for h, xs in sections)
    text = f"**Verdict**\n- {label} {score:+d}: {verdict}\n" + _bullets(pts) + "\n\n" + body
    line = f"{score:+d} · {len(pts)} point{'' if len(pts) == 1 else 's'}"
    return {"score": score, "points": pts, "text": text, "line": line, "computed": {"score": score}}


def _pt(text: str, w: int = 1) -> dict:
    return {"text": text, "weight": w, "confidence": "high" if w > 1 else "medium"}


def research_lead(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    mk, cn = data.get("get_market_data") or {}, data.get("council_vote") or {}
    r3 = mk.get("ret_3m")
    move = f"{r3:+.1f} % over three months" if r3 is not None else "an unknown three-month move"
    q = {"equity": f"Do filings and peers justify {move}?", "macro": "Is NIFTY 50 trending, and is the stock beating it and its sector?",
         "quant": "Do momentum, the 20-day stretch and beta support entry now?", "risk": "What 1-day and drawdown loss should a position expect?"}  # noqa: E501
    said = (over or {}).get("questions")
    if isinstance(said, dict):
        q.update({k: str(v)[:200] for k, v in said.items() if k in q and str(v).strip()})
    text = (f"**Starting point**\n- Last {_n(mk.get('last'), 2)}, {move}; council at three months {cn.get('stance', 'unavailable')}\n\n"
            "**Questions**\n" + "\n".join(f"- {k.capitalize()}: {v}" for k, v in q.items()))
    return {"text": text, "line": "4 questions · 4 specialists", "computed": {"questions": q}, "questions": q}


def equity_research(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    fs, pe, nw = (data.get(k) or {} for k in ("get_financial_statements", "peer_comparison", "get_stock_news"))
    pts, s = [], 0
    if fs.get("available"):
        if (fs.get("roe") or 0) >= 15:
            pts.append(_pt(f"ROE {fs['roe']:.1f} %"))
            s += 1
        elif fs.get("roe") is not None and fs["roe"] < 8:
            pts.append(_pt(f"ROE only {fs['roe']:.1f} %"))
            s -= 1
        g = fs.get("eps_cagr_3y")
        if g is not None and abs(g) >= 10:
            pts.append(_pt(f"EPS growth {g:+.1f} % a year over three years"))
            s += 1 if g > 0 else -1
        if fs.get("pe") and pe.get("median_pe"):
            prem = fs["pe"] / pe["median_pe"] - 1
            if abs(prem) >= 0.25:
                pts.append(_pt(f"P/E {fs['pe']:.1f} against a peer median {pe['median_pe']:.1f}", 2))
                s += -1 if prem > 0 else 1
    if nw.get("available") and nw["good"] != nw["bad"]:
        pts.append(_pt(f"Wire: {nw['good']} good and {nw['bad']} bad headlines"))
        s += 1 if nw["good"] > nw["bad"] else -1
    sections = [("Quality", [f"ROE {_n(fs.get('roe'), 1, ' %')} · ROCE {_n(fs.get('roce'), 1, ' %')} · D/E {_n(fs.get('debt_equity'), 2)}"] if fs.get("available") else []),  # noqa: E501
                ("Growth", [f"Revenue {_n(fs.get('revenue_cagr_3y'), 1, ' %')} · EPS {_n(fs.get('eps_cagr_3y'), 1, ' %')} a year, three years"] if fs.get("available") else []),  # noqa: E501
                ("Valuation vs peers", [f"P/E {_n(fs.get('pe'))} · peer median {_n(pe.get('median_pe'))} · {len(pe.get('peers') or [])} peers in {pe.get('sector') or 'no sector'}"]),  # noqa: E501
                ("News", [nw.get("preview", "no headlines")])]
    return _desk("Equity", sections, pts, max(-2, min(2, s)), over)


def macro_strategy(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    mc = data.get("macro_regime") or {}
    pts, s = [], 0
    if mc.get("available"):
        pts.append(_pt(f"NIFTY 50 {mc['index_vs_200d_pct']:+.1f} % against its 200-day average", 2))
        s += 1 if mc["index_above_200d"] else -1
        if mc.get("vix") is not None and (mc["vix"] >= 20 or mc["vix"] <= 13):
            pts.append(_pt(f"India VIX {mc['vix']:.1f}"))
            s += -1 if mc["vix"] >= 20 else 0
        for k, lab in (("vs_index_3m", "the index"), ("vs_sector_3m", "its sector")):
            v = mc.get(k)
            if v is not None and abs(v) >= 3:
                pts.append(_pt(f"{v:+.1f} points against {lab} over three months"))
                s += 1 if v > 0 else -1
    sections = [("Index regime", [f"NIFTY 50 {_n(mc.get('index_last'), 2)} · 3m {_n(mc.get('index_ret_3m'), 1, ' %')}"] if mc.get("available") else []),  # noqa: E501
                ("Volatility", [f"India VIX {_n(mc.get('vix'), 1)}"] if mc.get("available") else []),
                ("Relative strength", [f"Stock 3m {_n(mc.get('stock_ret_3m'), 1, ' %')} · sector {_n(mc.get('sector_ret_3m'), 1, ' %')}"] if mc.get("available") else [])]  # noqa: E501
    return _desk("Macro", sections, pts, max(-2, min(2, s)), over)


def quant_research(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    mk, ta, fx = (data.get(k) or {} for k in ("get_market_data", "technical_indicators", "factor_stats"))
    pts, s = [], 0
    mom = fx.get("momentum_12_1_pct")
    if mom is not None and abs(mom) >= 10:
        pts.append(_pt(f"12-1 month momentum {mom:+.1f} %", 2))
        s += 1 if mom > 0 else -1
    if mk.get("available") and mk.get("sma200"):
        up200 = mk["last"] > mk["sma200"]
        pts.append(_pt(f"Price {'above' if up200 else 'below'} its 200-day average {mk['sma200']:,.2f}"))
        s += 1 if up200 else -1
    z = fx.get("zscore_20d")
    if z is not None and abs(z) >= 2:
        pts.append(_pt(f"20-day z-score {z:+.2f}: stretched"))
        s += -1 if z > 0 else 1
    sections = [("Momentum & trend", [f"Daily read {ta.get('overall', '—')} · RSI {_n(ta.get('rsi'), 0)} · ADX {_n(ta.get('adx'), 0)} · 3m {_n(mk.get('ret_3m'), 1, ' %')}"]),  # noqa: E501
                ("Mean reversion", [f"20-day z-score {_n(z, 2)}"] if fx.get("available") else []),
                ("Beta & correlation", [f"Beta {_n(fx.get('beta'), 2)} · correlation {_n(fx.get('correlation'), 2)} to NIFTY 50 over {fx.get('days', 0)} days"] if fx.get("available") else [])]  # noqa: E501
    return _desk("Quant", sections, pts, max(-2, min(2, s)), over)


def risk_analysis(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    rk, nw = data.get("risk_metrics") or {}, data.get("get_stock_news") or {}
    pts = []
    if rk.get("available"):
        pts.append(_pt(f"A 1-in-20 day loses {rk['var95_1d_pct']} % or more; the average of those days {rk['cvar95_1d_pct']} %", 2))
        if rk["max_drawdown_pct"] <= -20:
            pts.append(_pt(f"Max drawdown {rk['max_drawdown_pct']} % inside a year"))
        if rk["vol_annual_pct"] >= 35:
            pts.append(_pt(f"Volatility {rk['vol_annual_pct']} % a year"))
    if nw.get("bad"):
        pts.append(_pt(f"{nw['bad']} bad-impact headlines on the wire"))
    mine = _model_points(over)
    pts = pts if mine is None else mine
    heavy = sum(1 for p in pts if p["weight"] > 1) + len(pts) / 2
    stance = "oppose" if heavy >= 3.5 else "conditional support" if heavy >= 2 else "support"
    said = str((over or {}).get("stance", "")).strip().lower()
    if said in ("support", "conditional support", "oppose"):
        stance = said
    dist = max(5.0, 1.65 * (rk.get("vol_daily_pct") or 1.5) * math.sqrt(10))
    cap = 0.0 if stance == "oppose" else round(min(10.0, 100.0 / dist), 1)
    text = (f"**Verdict**\n- {stance.capitalize()}\n\n**Loss scenarios**\n{_bullets(pts, 'confidence')}\n\n"
            "**Tail risk**\n" + (f"- VaR 95 % 1-day {rk['var95_1d_pct']} % · CVaR {rk['cvar95_1d_pct']} % · worst day {rk['worst_day_pct']} %"  # noqa: E501
                                  if rk.get("available") else "- Unavailable: not enough bars") + "\n\n"
            f"**Sizing & stop**\n- At most {cap:.1f} % of the portfolio · stop {dist:.1f} % below entry")
    return {"points": pts, "text": text, "line": f"{stance} · cap {cap:.1f} % · stop -{dist:.1f} %",
            "computed": {"stance": stance, "size_cap_pct": cap, "stop_distance_pct": round(dist, 1), "last": rk.get("last")}}


def research_rating(run: dict, data: dict, up: dict, over: dict | None = None) -> dict:
    sc = {k: up[t]["score"] for k, t in (("equity", "task-equity"), ("macro", "task-macro"), ("quant", "task-quant"))}
    rk = up["task-riskdesk"]["computed"]
    total = sum(sc.values())
    i = 4 if total >= 3 else 3 if total >= 1 else 2 if total == 0 else 1 if total >= -2 else 0
    said = str((over or {}).get("rating", "")).strip().lower()
    if said in RATINGS:
        i = RATINGS.index(said)
    capped = rk["stance"] == "oppose" and i > 2
    if capped:
        i = 2
    rating = RATINGS[i]
    action = "long" if i >= 3 else "wait" if i == 2 else "avoid"
    cn = data.get("council_vote") or {}
    agree = cn.get("available") and {"long": "buy", "avoid": "sell", "wait": "hold"}[action] == cn.get("stance")
    conf = _clamp((over or {}).get("confidence"), 5, 95) or int(max(35, min(85, 50 + 5 * abs(total) + (6 if agree else 0))))
    size = rk["size_cap_pct"] if i == 4 else round(rk["size_cap_pct"] / 2, 1) if i == 3 else 0.0
    decision = {"action": action, "rating": rating, "confidence": conf, "risk_stance": rk["stance"], "size_pct": size,
                "stop_pct": -rk["stop_distance_pct"], "target_pct": round(2 * rk["stop_distance_pct"], 1), "horizon": "3 months",
                "desk_score": total, "scores": sc, "council": cn.get("stance"), "entry": rk.get("last")}
    lead = lambda k: next((p["text"] for p in sorted(up["task-" + k]["points"], key=lambda p: -p["weight"])), "no evidence in the data")  # noqa: E731
    best = max(sc, key=lambda k: sc[k] if total >= 0 else -sc[k])
    worst = min(sc, key=lambda k: sc[k] if total >= 0 else -sc[k])
    limit = "\n- Risk analysis opposed taking a position, so the final rating is capped at hold." if capped else ""
    text = (f"**Rating**\n- {rating.upper()} {run['name']}: desk score {total:+d} (equity {sc['equity']:+d}, macro {sc['macro']:+d}, quant {sc['quant']:+d}); "  # noqa: E501
            f"risk {rk['stance']}{limit}\n\n**What carried it**\n- {best.capitalize()} {sc[best]:+d}: {lead(best)}\n\n"
            f"**What argues against**\n- {worst.capitalize()} {sc[worst]:+d}: {lead(worst)}; council at three months {cn.get('stance', 'unavailable')}\n\n"  # noqa: E501
            f"**Sizing**\n- {size:.1f} % of the portfolio · stop {decision['stop_pct']:.1f} % · target +{decision['target_pct']:.1f} %\n\n"
            f"**Review triggers**\n- Confidence {conf} %; re-run on new filings, a 200-day cross or a stop-out")
    return {"decision": decision, "computed": decision, "text": text, "line": f"{rating} · confidence {conf} %"}


COMPOSE = {"research_lead": research_lead, "equity_research": equity_research, "macro_strategy": macro_strategy, "quant_research": quant_research,  # noqa: E501
           "risk_analysis": risk_analysis, "research_rating": research_rating,
           "bull_advocate": bull, "bear_advocate": bear, "risk_officer": risk_officer, "portfolio_manager": portfolio_manager}
