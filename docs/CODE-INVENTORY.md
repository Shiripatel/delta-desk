# Delta Desk code inventory

Generated from tracked source by `python3 tools/check_docs.py --write`. Do not edit by hand.
This describes static declarations, not a running service, tested provider, or live execution.
See [API](API.md), [database](DATABASE.md), [architecture](ARCHITECTURE.md) and [maintenance](DOCS-MAINTENANCE.md).

## HTTP and WebSocket decorators

Decorated dependencies show explicit OWNER bindings only, not every authorization or safety check.

| Method | Path | Handler | Source | Decorator dependencies |
| --- | --- | --- | --- | --- |
| GET | /admin/traffic | admin_traffic | deltadesk/server/app.py | — |
| POST | /agent/chat | agent_chat | deltadesk/server/app.py | — |
| GET | /agent/model | agent_model | deltadesk/server/app.py | — |
| GET | /alerts | alerts_list | deltadesk/server/app.py | — |
| POST | /alerts | alerts_add | deltadesk/server/app.py | OWNER |
| GET | /alerts/channel | alerts_channel | deltadesk/server/app.py | — |
| GET | /alerts/log | alerts_log | deltadesk/server/app.py | — |
| POST | /alerts/run | alerts_run | deltadesk/server/app.py | OWNER |
| POST | /alerts/test | alerts_test | deltadesk/server/app.py | OWNER |
| DELETE | /alerts/{rule_id} | alerts_remove | deltadesk/server/app.py | OWNER |
| GET | /chart | chart_page | deltadesk/server/app.py | — |
| GET | /decisions | decisions | deltadesk/server/app.py | — |
| POST | /decisions/{did}/approve | approve | deltadesk/server/app.py | OWNER |
| POST | /decisions/{did}/reject | reject | deltadesk/server/app.py | OWNER |
| GET | /desk | legacy_quant_page | deltadesk/server/app.py | — |
| GET | /favicon.ico | favicon | deltadesk/server/app.py | — |
| GET | /healthz | healthz | deltadesk/server/app.py | — |
| POST | /kill | kill | deltadesk/server/app.py | OWNER |
| GET | /limits | limits | deltadesk/server/app.py | — |
| GET | /markets/ai | m_ai | deltadesk/server/app.py | — |
| GET | /markets/bars | m_bars | deltadesk/server/app.py | — |
| GET | /markets/council | m_council | deltadesk/server/app.py | — |
| GET | /markets/domains | m_domains | deltadesk/server/app.py | — |
| GET | /markets/fo | m_fo | deltadesk/server/app.py | — |
| POST | /markets/fo/review | m_fo_review | deltadesk/server/app.py | OWNER |
| GET | /markets/fundamentals/{symbol} | m_fundamentals | deltadesk/server/app.py | — |
| GET | /markets/index/{code} | m_index | deltadesk/server/app.py | — |
| GET | /markets/indicators | m_indicators | deltadesk/server/app.py | — |
| GET | /markets/indices | m_indices | deltadesk/server/app.py | — |
| GET | /markets/peers/{symbol} | m_peers | deltadesk/server/app.py | — |
| GET | /markets/radar | m_radar | deltadesk/server/app.py | — |
| POST | /markets/refresh-constituents | m_refresh | deltadesk/server/app.py | OWNER |
| GET | /markets/search | m_search | deltadesk/server/app.py | — |
| GET | /markets/source | m_source | deltadesk/server/app.py | — |
| GET | /markets/ta/{symbol} | m_ta | deltadesk/server/app.py | — |
| GET | /markets/technicals/{symbol} | m_technicals | deltadesk/server/app.py | — |
| GET | /markets/track | m_track | deltadesk/server/app.py | — |
| GET | /markets/watchlist | m_watchlist | deltadesk/server/app.py | — |
| POST | /markets/watchlist/preset/{code} | m_watchlist_preset | deltadesk/server/app.py | OWNER |
| GET | /markets/watchlist/presets | m_watchlist_presets | deltadesk/server/app.py | — |
| GET | /markets/watchlist/stats | m_watchlist_stats | deltadesk/server/app.py | — |
| DELETE | /markets/watchlist/{name} | m_watchlist_delete | deltadesk/server/app.py | OWNER |
| POST | /markets/watchlist/{name} | m_watchlist_create | deltadesk/server/app.py | OWNER |
| POST | /markets/watchlist/{name}/rename/{new} | m_watchlist_rename | deltadesk/server/app.py | OWNER |
| DELETE | /markets/watchlist/{name}/{symbol} | m_watchlist_remove | deltadesk/server/app.py | OWNER |
| POST | /markets/watchlist/{name}/{symbol} | m_watchlist_add | deltadesk/server/app.py | OWNER |
| GET | /news/feed | n_feed | deltadesk/server/app.py | — |
| GET | /news/item | n_item | deltadesk/server/app.py | — |
| GET | /owner | owner | deltadesk/server/app.py | — |
| GET | /owner/logout | owner_logout | deltadesk/server/app.py | — |
| GET | /research | legacy_quant_page | deltadesk/server/app.py | — |
| GET | /research/presets | research_presets | deltadesk/server/app.py | — |
| POST | /research/run | research_run | deltadesk/server/app.py | — |
| GET | /research/run/{run_id} | research_get | deltadesk/server/app.py | — |
| GET | /research/runs | research_runs | deltadesk/server/app.py | — |
| GET | /sniper/config | sniper_config | deltadesk/server/app.py | — |
| POST | /sniper/config | sniper_config_set | deltadesk/server/app.py | OWNER |
| GET | /state | state | deltadesk/server/app.py | — |
| WEBSOCKET | /stream | stream | deltadesk/server/app.py | — |
| POST | /waitlist | waitlist_join | deltadesk/server/app.py | — |
| GET | /waitlist/stats | waitlist_stats | deltadesk/server/app.py | — |

## Page route table

| Path | File |
| --- | --- |
| / | web/pages/home.html |
| /watchlist | web/pages/watchlist.html |
| /heatmap | web/pages/heatmap.html |
| /news | web/pages/news.html |
| /sniper | web/pages/sniper.html |
| /quant | web/pages/quant.html |
| /quant/compare | web/pages/compare.html |
| /screener | web/pages/screener.html |
| /analysis | web/pages/analysis.html |
| /technical | web/pages/technical.html |
| /beta | web/pages/beta.html |
| /legal | web/pages/legal.html |

## Typed contracts (annotated fields)

| Class | Fields |
| --- | --- |
| Instrument | token, symbol, underlying, kind, strike, expiry, lot_size |
| Tick | ts, token, ltp, bid, ask, volume, oi |
| Bar | ts, open, high, low, close, volume |
| ChainRow | strike, expiry, ce_ltp, pe_ltp, ce_oi, pe_oi, ce_iv, pe_iv, ce_delta, pe_delta, gamma, vega, theta |
| Snapshot | ts, underlying, spot, fut, vix, expiry, t_years, atm, chain, bars_1m, prev_bars_1m, feed_latency_ms, instruments |
| RegimeCall | regime, p, adx, realised_vol, features |
| ChainStats | atm_iv, iv_rank, pcr_oi, max_pain, call_wall, put_wall, expected_move_pts, expected_move_pct, skew, iv_minus_rv |
| Zone | id, kind, lo, hi, source, direction, compatible, structures, armed, fired_at |
| DayPlan | date, underlying, pdh, pdl, pdc, pivot, bc, tc, bias, zones, notes |
| Trigger | ts, zone, spot, quality, why |
| Leg | side, symbol, kind, strike, lots, limit |
| Signal | name, label, vote, reading, why, value, active |
| Confluence | ts, signals, active, required, agree, direction, ready, why, entry, stop, target, atr, blocked |
| CandidateTrade | id, ts, structure, zone_id, source, spot_dir, spot_entry, spot_stop, spot_target, legs, lot_size, stop, target, confidence, regime, why, valid_until |
| RiskVerdict | risk_ok, reasons, margin, margin_after, max_loss, net_delta, net_vega |
| Decision | id, ts, trade, risk, threshold, state |
| Fill | ts, symbol, side, qty, price |
| Position | symbol, kind, strike, qty, avg, ltp, delta, theta_day, vega |
| OrderState | ts, mode, open_orders, positions, realised, unrealised, fills_today |
| AgentStatus | name, version, ok, ms, summary, error |
| CycleReport | ts, seq, ms, agents |

## Settings / risk limits (names only)

### Limits

- `account`
- `margin_cap`
- `max_loss_per_trade`
- `daily_drawdown`
- `max_lots`
- `max_open_structures`
- `net_vega_min`
- `net_vega_max`
- `net_delta_abs_max`
- `trading_window`

### Settings

- `DD_FEED`
- `DD_QUOTES`
- `DD_MODE`
- `DD_UNDERLYING`
- `DD_LOT_SIZE`
- `DD_STRIKE_STEP`
- `DD_STRIKES_EACH_SIDE`
- `DD_CYCLE_SECONDS`
- `DD_CONFIDENCE_THRESHOLD`
- `DD_AUTO_APPROVE`
- `DD_SNIPER_MONITORS`
- `DD_SNIPER_REQUIRED`
- `DD_SNIPER_COOLDOWN_MIN`
- `DD_RISK_FREE`
- `DD_LIMITS`

## Test modules (presence, not results)

- `tests/test_agent_chat.py`
- `tests/test_ai_rank.py`
- `tests/test_beta.py`
- `tests/test_chain.py`
- `tests/test_council.py`
- `tests/test_fundamentals.py`
- `tests/test_greeks.py`
- `tests/test_markets.py`
- `tests/test_monitors.py`
- `tests/test_news_chat.py`
- `tests/test_pipeline.py`
- `tests/test_research.py`
- `tests/test_server.py`
- `tests/test_ta_view.py`
- `tests/test_technicals.py`
- `tests/test_track.py`
- `tests/test_traffic.py`
- `tests/test_upstox.py`
- `tests/test_yahoo.py`
- `tests/backtest.test.mjs`
