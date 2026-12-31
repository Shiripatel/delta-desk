"""Kite Connect login: opens Zerodha's own login page, catches the redirect on localhost, caches today's token.

Setup (once): create a Connect app at https://developers.kite.trade with redirect URL
http://127.0.0.1:8765/kite/callback, then put KITE_API_KEY and KITE_API_SECRET in .env.
Daily, before the market opens: `uv run deltadesk login kite`. Tokens end the next morning. A running server
picks up the new token by itself. The password and the PIN are typed on Zerodha's page and never reach this app.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.parse
import urllib.request
import webbrowser

from deltadesk.auth import save_token
from deltadesk.auth.upstox_login import _catch_code

REDIRECT = "http://127.0.0.1:8765/kite/callback"


def authorize_url(api_key: str) -> str:
    return "https://kite.zerodha.com/connect/login?" + urllib.parse.urlencode({"v": 3, "api_key": api_key})


def checksum(api_key: str, request_token: str, secret: str) -> str:
    return hashlib.sha256((api_key + request_token + secret).encode()).hexdigest()


def exchange(request_token: str, api_key: str, secret: str) -> str:
    body = urllib.parse.urlencode({"api_key": api_key, "request_token": request_token,
                                   "checksum": checksum(api_key, request_token, secret)}).encode()
    req = urllib.request.Request("https://api.kite.trade/session/token", data=body, headers={"X-Kite-Version": "3"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["data"]["access_token"]


def login(open_browser: bool = True) -> None:
    api_key, secret = os.environ.get("KITE_API_KEY", ""), os.environ.get("KITE_API_SECRET", "")
    if not api_key or not secret:
        raise SystemExit("Set KITE_API_KEY and KITE_API_SECRET in .env (see deltadesk/auth/kite_login.py)")
    url = authorize_url(api_key)
    print("Open this URL to log in to Kite:\n  " + url)
    if open_browser:
        webbrowser.open(url)
    got = _catch_code(REDIRECT, param="request_token", broker="Kite")
    if not got:
        raise SystemExit("Login timed out or the redirect did not carry a request token.")
    print(f"Kite access token saved to {save_token('kite', exchange(got, api_key, secret))} (valid until tomorrow morning).")
