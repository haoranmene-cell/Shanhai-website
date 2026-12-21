"""Submit one synthetic order via Wi-Fi and look up the same ID via Mac CRM."""
import http.cookiejar
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAC = "http://127.0.0.1:4223"
LAN = sys.argv[1].rstrip("/")
LOGIN = ROOT / ".local-preview" / "local-login.json"
CONTACT = "lan-check@example.invalid"
STATE = ROOT / ".local-preview" / "preview.sqlite3"

def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

def request(agent, origin, path, data=None, csrf=None):
    headers = {"Accept": "application/json", "Cache-Control": "no-cache"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers.update(Origin=origin, **{"Content-Type": "application/json"})
    if csrf:
        headers["X-CSRF-Token"] = csrf
    req = urllib.request.Request(origin + path, headers=headers, data=body)
    try:
        response = agent.open(req, timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if "application/json" in response.headers.get("Content-Type","") else raw

def login(origin):
    password = json.loads(LOGIN.read_text())["v3-admin"]
    agent = client()
    code, auth = request(agent, origin, "/api/admin/login", {"username":"v3-admin", "password":password})
    assert code == 200 and auth["role"] == "admin"
    return agent, auth["csrf"]

def find(agent, origin, order_id):
    route = "/api/admin/order-page?" + urllib.parse.urlencode({"q":order_id})
    code, page = request(agent, origin, route)
    assert code == 200 and page["total"] == 1
    order = page["orders"][0]
    assert order["id"] == order_id and order["contact"] == CONTACT
    return order

if __name__ == "__main__":
    visitor = client()
    assert request(visitor, LAN, "/")[0] == 200
    assert request(visitor, LAN, "/admin")[0] == 200
    assert request(visitor, LAN, "/api/admin/order-page")[0] == 401
    code, settings = request(visitor, LAN, "/api/inquiry-settings")
    assert code == 200
    travel_day = (date.fromisoformat(settings["min"]) + timedelta(days=7)).isoformat()
    code, tokens = request(visitor, LAN, "/api/booking-token")
    assert code == 200
    code, receipt = request(visitor, LAN, "/api/booking", {
        "date": travel_day, "people": 2, "contact": CONTACT, "product": "intro",
    }, tokens["csrf"])
    assert code == 201 and receipt["status"] == "received"
    order_id = receipt["id"]
    assert re.fullmatch(r"SH-[0-9A-F]{10}", order_id)

    mac, mac_csrf = login(MAC)
    assert find(mac, MAC, order_id)["status"] == "新询单"
    assert find(mac, MAC, order_id)["trip"] == travel_day  # a second, uncached CRM read
    wifi_admin, wifi_csrf = login(LAN)
    assert find(wifi_admin, LAN, order_id)["people"] == 2
    with sqlite3.connect(STATE.resolve().as_uri() + "?mode=ro", uri=True) as db:
        assert db.execute("SELECT contact FROM orders WHERE id=?", (order_id,)).fetchone() == (CONTACT,)
    assert request(mac, MAC, "/api/admin/logout", {}, mac_csrf)[0] == 200
    assert request(wifi_admin, LAN, "/api/admin/logout", {}, wifi_csrf)[0] == 200
    print("PASS Wi-Fi submission, Mac CRM lookup, uncached refresh, shared SQLite row, admin login and logout", order_id)

