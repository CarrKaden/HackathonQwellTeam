#!/usr/bin/env python3
"""Smoke test for the reward-redemption side challenge's endpoints (/redemption/...).

    python tools/ext/_try.py redemption_pools --smoke tools/ext/smoke_redemption.py

smoke(call, base) returns a list of problems. It hits every endpoint and checks the rules:
single use (409), expiry (410), unknown codes (404), counts without codes, and that nothing
about a member is kept or returned. It reads data/redemption/code_pools.csv only to find
the planted void and expired codes.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import time
from pathlib import Path

POOLS_CSV = Path(__file__).resolve().parents[2] / "data" / "redemption" / "code_pools.csv"
SUMMARY_KEYS = {"pool_id", "place_id", "case_id", "name", "reward_id", "reward_title", "counts"}


def smoke(call, base) -> list[str]:
    fails: list[str] = []

    def expect(ok, msg):
        if not ok:
            fails.append(msg)

    with POOLS_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    st, caps = call(base, "GET", "/redemption/pos-capabilities")
    expect(st == 200 and caps.get("pos_systems") and "Assumed" in caps.get("note", ""), f"GET pos-capabilities -> {st}")
    expect(all(c.get("verified") is False for c in caps.get("pos_systems", [])), "pos-capabilities: rows should say verified false")

    st, rc = call(base, "GET", "/redemption/restaurant-cases")
    cases = rc.get("cases", []) if st == 200 else []
    expect(len(cases) >= 6, f"GET restaurant-cases -> {st}, {len(cases)} cases")
    expect(any(c["internet_at_terminal"] == "none" for c in cases), "restaurant-cases: no case without internet")
    expect(any(str(c["pool_code_pattern"] or "").startswith("^[0-9]") for c in cases), "restaurant-cases: no numeric-only case")

    # Every partner place gets a method, and all three methods turn up.
    st, places = call(base, "GET", "/places")
    seen = set()
    for p in places if st == 200 else []:
        s, m = call(base, "GET", f"/redemption/places/{p['id']}/method")
        if s != 200 or not m.get("why") or not m.get("offline_fallback"):
            fails.append(f"GET method for {p['name']} -> {s}")
            continue
        seen.add(m["method"])
        if m["internet_at_counter"] == "none":
            expect(m["method"] == "in_app_code", f"{p['name']}: no internet at the counter should mean in_app_code")
        if m["method"] == "pool_code" and m["pools"]:
            expect(all(x["pool_id"].startswith("POOL-") for x in m["pools"]), f"{p['name']}: bad pool list")
    expect(seen == {"in_app_code", "pool_code", "qr_scan"}, f"methods seen: {sorted(seen)}")
    st, _ = call(base, "GET", "/redemption/places/00000000-0000-4000-8000-000000000000/method")
    expect(st == 404, f"method for an unknown place -> {st}")

    # Pools: counts only, never codes.
    st, pools = call(base, "GET", "/redemption/pools")
    expect(st == 200 and len(pools) >= 10, f"GET pools -> {st}")
    all_codes = {r["code"] for r in rows}
    text = json.dumps(pools)
    expect(not any(f'"{c}"' in text for c in all_codes), "GET pools leaks a code")
    expect(all(set(p) <= SUMMARY_KEYS for p in pools), "GET pools returns more than counts")
    place_pools = [p for p in pools if p["place_id"] and p["counts"]["unused"] >= 4]
    if not place_pools:
        return fails + ["no place pool with 4 unused codes left to test with"]
    pool = place_pools[0]["pool_id"]
    st, before = call(base, "GET", f"/redemption/pools/{pool}")
    expect(st == 200 and set(before) <= SUMMARY_KEYS and "codes" not in before, f"GET pool {pool} -> {st} {sorted(before)}")
    st, _ = call(base, "GET", "/redemption/pools/POOL-999")
    expect(st == 404, f"GET unknown pool -> {st}")

    # Issue: 15 minutes, nothing about the member kept or echoed.
    st, got = call(base, "POST", f"/redemption/pools/{pool}/issue",
                   {"member_ref": "m_smoke123", "email": "smoke@example.org", "name": "Smoke Test"})
    expect(st == 201 and got.get("code"), f"POST issue -> {st} {got}")
    if st != 201:
        return fails
    code = got["code"]
    leak = json.dumps(got)
    expect(not any(x in leak for x in ("m_smoke123", "smoke@example.org", "Smoke Test")), "issue response echoes the member")
    expect(not any("member" in k or k == "email" for k in got), f"issue response has member fields: {sorted(got)}")
    window = dt.datetime.fromisoformat(got["expires_at"]) - dt.datetime.fromisoformat(got["issued_at"])
    expect(window == dt.timedelta(minutes=15), f"issue window is {window}, expected 15 minutes")
    st, after = call(base, "GET", f"/redemption/pools/{pool}")
    expect(after["counts"]["unused"] == before["counts"]["unused"] - 1 and after["counts"]["issued_active"] == before["counts"]["issued_active"] + 1,
           f"counts after issue: {before['counts']} -> {after['counts']}")
    expect("m_smoke123" not in json.dumps(after) and code not in json.dumps(after), "pool counts show the member or the code")

    # Use: once, then 409; typed in lowercase with spaces still matches.
    st, used = call(base, "POST", f"/redemption/pools/{pool}/use", {"code": code})
    expect(st == 200 and used.get("status") == "used" and used.get("reward_title"), f"POST use -> {st} {used}")
    expect(not any(k in used for k in ("member_ref", "member", "email", "name")), "use response shows member fields")
    st, again = call(base, "POST", f"/redemption/pools/{pool}/use", {"code": "  " + code[:4].lower() + " " + code[4:].lower()})
    expect(st == 409 and again.get("error") == "already_used", f"second use -> {st} {again}")

    # 404s and 400s.
    st, r = call(base, "POST", f"/redemption/pools/{pool}/use", {"code": "NOTACODE"})
    expect(st == 404 and r.get("error") == "unknown_code", f"unknown code -> {st}")
    never = [x["code"] for x in rows if x["pool_id"] == pool and x["status"] == "unused"][-1]
    st, r = call(base, "POST", f"/redemption/pools/{pool}/use", {"code": never})
    expect(st == 404 and r.get("error") == "unknown_code", f"a code that was never issued -> {st} (should look unknown)")
    st, _ = call(base, "POST", f"/redemption/pools/{pool}/use", {})
    expect(st == 400, f"use with no code -> {st}")
    st, _ = call(base, "POST", "/redemption/pools/POOL-999/issue", {})
    expect(st == 404, f"issue on an unknown pool -> {st}")
    st, _ = call(base, "POST", "/redemption/pools/POOL-999/use", {"code": code})
    expect(st == 404, f"use on an unknown pool -> {st}")
    for bad in (0, 901, "60", True):
        st, _ = call(base, "POST", f"/redemption/pools/{pool}/issue", {"window_seconds": bad})
        expect(st == 400, f"issue with window_seconds={bad!r} -> {st}")
    st, _ = call(base, "GET", f"/redemption/pools/{pool}/issue")
    expect(st == 405, f"GET on issue -> {st}")

    # Planted rows: the code issued on Nov 28 and never used is expired; the voided code is refused.
    planted_issued = next(x for x in rows if x["status"] == "issued")
    st, r = call(base, "POST", f"/redemption/pools/{planted_issued['pool_id']}/use", {"code": planted_issued["code"]})
    expect(st == 410 and r.get("error") == "expired", f"planted expired code -> {st} {r.get('error')}")
    planted_void = next(x for x in rows if x["status"] == "void")
    st, r = call(base, "POST", f"/redemption/pools/{planted_void['pool_id']}/use", {"code": planted_void["code"]})
    expect(st == 410 and r.get("error") == "void", f"planted void code -> {st} {r.get('error')}")

    # A live code past its window gets 410.
    st, short = call(base, "POST", f"/redemption/pools/{pool}/issue", {"window_seconds": 1})
    expect(st == 201, f"issue with a 1-second window -> {st}")
    if st == 201:
        time.sleep(1.6)
        st, r = call(base, "POST", f"/redemption/pools/{pool}/use", {"code": short["code"]})
        expect(st == 410 and r.get("error") == "expired", f"use after the window -> {st} {r.get('error')}")

    # A numeric pool (a POS that takes digits only) issues digits.
    case_pools = {c["case_id"]: c["pool_id"] for c in cases if c.get("pool_id")}
    numeric = next((c for c in cases if str(c["pool_code_pattern"] or "").startswith("^[0-9]")), None)
    if numeric and numeric["case_id"] in case_pools:
        st, n = call(base, "POST", f"/redemption/pools/{case_pools[numeric['case_id']]}/issue", {})
        expect(st == 201 and isinstance(n.get("code"), str) and n["code"].isdigit(), f"numeric pool issue -> {st} {n.get('code')!r}")

    # Empty the smallest pool, then the next issue is refused.
    st, pools = call(base, "GET", "/redemption/pools")
    small = min((p for p in pools if p["counts"]["unused"] > 0), key=lambda p: p["counts"]["unused"])
    for _ in range(small["counts"]["unused"]):
        call(base, "POST", f"/redemption/pools/{small['pool_id']}/issue", {})
    st, r = call(base, "POST", f"/redemption/pools/{small['pool_id']}/issue", {})
    expect(st == 409 and r.get("error") == "pool_empty", f"issue from an empty pool -> {st} {r}")
    return fails


if __name__ == "__main__":
    print("Run through the in-process helper:\n  python tools/ext/_try.py redemption_pools --smoke tools/ext/smoke_redemption.py")
