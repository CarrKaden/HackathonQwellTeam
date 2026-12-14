"""Mock API routes for the optional reward-redemption side challenge (prefix /redemption/).

    GET  /redemption/pos-capabilities            what each POS is assumed to support (unverified)
    GET  /redemption/places/{place_id}/method    the method suggested for one partner place, and why
    GET  /redemption/restaurant-cases            six fictional sit-down restaurants
    GET  /redemption/pools                       every pool, with counts only (?place_id= or ?case_id=)
    GET  /redemption/pools/{pool_id}             one pool's counts; never a list of codes
    POST /redemption/pools/{pool_id}/issue       hand out the next unused code for 15 minutes
    POST /redemption/pools/{pool_id}/use         body {"code": "..."}: use it once

Pool state lives in memory and resets when the server restarts. No member identity is
accepted, stored or returned: /issue ignores whatever the body says about the member.
"""
from __future__ import annotations

import csv
import datetime as dt

WINDOW_SECONDS = 15 * 60
CST = dt.timezone(dt.timedelta(hours=-6))
POOL = r"(?P<pool_id>[A-Za-z0-9-]+)"

ASSUMPTIONS = ("Assumed for the exercise and not verified. Check each row against the vendor's own developer "
               "documentation and developer program before relying on it.")
METHOD_LABELS = {"in_app_code": "In-app code shown at the counter", "pool_code": "Pre-made pool code typed by staff",
                 "qr_scan": "QR scan"}


def _how(method: str, place_id: str, pool_ids: list[str]) -> str:
    if method == "pool_code":
        pool = pool_ids[0] if pool_ids else "{pool_id}"
        return (f"The member taps redeem; the app calls POST /redemption/pools/{pool}/issue and shows the pool code with "
                "its timer. Staff type the code into the POS's discount field. In the mock, POST "
                f"/redemption/pools/{pool}/use stands in for the POS accepting it.")
    if method == "qr_scan":
        return (f"The member taps redeem (POST /redemptions) and shows a QR for the QW- code. Scanning it opens a verify "
                f"link whose page calls GET /staff/places/{place_id}/codes/{{code}} and then POST .../redeem.")
    return (f"The member taps redeem (POST /redemptions) and shows the QW- code with its timer. Staff check it at GET "
            f"/staff/places/{place_id}/codes/{{code}} and POST .../redeem, or by eye when the counter is offline.")


def _parse(ts: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(ts)
    return t if t.tzinfo else t.replace(tzinfo=CST)


def register(route, ctx):
    LOCK, now = ctx["LOCK"], ctx["now"]
    caps = ctx["csv"]("redemption/pos_capabilities.csv")
    cases = ctx["csv"]("redemption/restaurant_cases.csv")
    methods = {m["place_id"]: m for m in ctx["csv"]("redemption/place_methods.csv")}
    rewards = {r["id"]: r for r in ctx["json"]("shared/rewards.json")}
    places = {p["id"]: p for p in ctx["json"]("shared/places.json")}
    case_by = {c["case_id"]: c for c in cases}

    # Read the pools with the csv module directly: ctx["csv"] would turn a numeric code like "73874" into an int.
    with (ctx["DATA"] / "redemption" / "code_pools.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    pools: dict[str, dict] = {}
    for r in rows:
        p = pools.setdefault(r["pool_id"], {"pool_id": r["pool_id"], "place_id": r["place_id"] or None,
                                            "case_id": r["case_id"] or None, "reward_id": r["reward_id"], "codes": []})
        issued = _parse(r["issued_at"]) if r["issued_at"] else None
        p["codes"].append({"code": r["code"], "status": r["status"], "issued_at": r["issued_at"] or None,
                           "expires_at": (issued + dt.timedelta(seconds=WINDOW_SECONDS)).isoformat() if issued else None,
                           "used_at": r["used_at"] or None})
    case_pool = {p["case_id"]: pid for pid, p in pools.items() if p["case_id"]}

    def reward_of(p):
        if p["case_id"]:
            c = case_by[p["case_id"]]
            return {"reward_id": c["reward_id"], "reward_title": c["reward_title"], "reward_description": None}
        rw = rewards.get(p["reward_id"], {})
        return {"reward_id": p["reward_id"], "reward_title": rw.get("title"), "reward_description": rw.get("description")}

    def where(p):
        if p["case_id"]:
            return {"place_id": None, "case_id": p["case_id"], "name": case_by[p["case_id"]]["name"]}
        return {"place_id": p["place_id"], "case_id": None, "name": places.get(p["place_id"], {}).get("name")}

    def state(c, t):
        if c["status"] == "issued" and _parse(c["expires_at"]) <= t:
            return "expired"
        return c["status"]

    def summary(p, t):
        n = {"total": len(p["codes"]), "unused": 0, "issued_active": 0, "expired": 0, "used": 0, "void": 0}
        for c in p["codes"]:
            s = state(c, t)
            n["issued_active" if s == "issued" else s] += 1
        rw = reward_of(p)
        return {"pool_id": p["pool_id"], **where(p), "reward_id": rw["reward_id"], "reward_title": rw["reward_title"],
                "counts": n}

    def staff_view(p, c, t):
        """What the person at the counter or terminal sees: the reward and the code's state, never the member."""
        rw = reward_of(p)
        return {"pool_id": p["pool_id"], "code": c["code"], "status": state(c, t), "reward_title": rw["reward_title"],
                "reward_description": rw["reward_description"], "expires_at": c["expires_at"], "used_at": c["used_at"]}

    @route("GET", r"/redemption/pos-capabilities")
    def pos_capabilities(q, body):
        out = []
        for c in caps:
            row = {k: v for k, v in c.items() if k != "verified"}
            row["verified"] = c["verified"] == "yes"
            out.append(row)
        return 200, {"note": ASSUMPTIONS, "pos_systems": out}

    @route("GET", r"/redemption/places/(?P<place_id>[0-9a-f-]+)/method")
    def place_method(q, body, place_id):
        m = methods.get(place_id)
        if not m:
            return 404, {"error": "not_found"}
        pool_ids = [x for x in (m["pool_ids"] or "").split(";") if x]
        return 200, {
            "place_id": place_id, "place_name": m["place_name"], "pos_system": m["pos_system"],
            "counter_device": m["counter_device"], "internet_at_counter": m["internet_at_counter"],
            "staff_turnover": m["staff_turnover"], "owner_wants": m["owner_wants"],
            "method": m["method"], "method_label": METHOD_LABELS[m["method"]], "why": m["why"],
            "how": _how(m["method"], place_id, pool_ids), "offline_fallback": m["offline_fallback"],
            "caveat": m["caveat"] or None,
            "pools": [{"pool_id": pid, "reward_id": pools[pid]["reward_id"], "reward_title": reward_of(pools[pid])["reward_title"]}
                      for pid in pool_ids if pid in pools],
            "capabilities_verified": False,
        }

    @route("GET", r"/redemption/restaurant-cases")
    def restaurant_cases(q, body):
        return 200, {"note": "Fictional sit-down restaurants. None of them is a GREATER partner yet.",
                     "cases": [{**c, "pool_id": case_pool.get(c["case_id"])} for c in cases]}

    @route("GET", r"/redemption/pools")
    def list_pools(q, body):
        with LOCK:
            t = now()
            items = [summary(p, t) for p in pools.values()
                     if (not q.get("place_id") or p["place_id"] == q["place_id"])
                     and (not q.get("case_id") or p["case_id"] == q["case_id"])]
        return 200, items

    @route("GET", r"/redemption/pools/" + POOL)
    def get_pool(q, body, pool_id):
        with LOCK:
            p = pools.get(pool_id)
            return (200, summary(p, now())) if p else (404, {"error": "not_found"})

    @route("POST", r"/redemption/pools/" + POOL + r"/issue")
    def issue(q, body, pool_id):
        """Member side, after "I'm redeeming it now": hand out the next unused code. Nothing about
        the member is taken from the body or kept. window_seconds (1 to 900) is only for demoing expiry."""
        window = (body or {}).get("window_seconds", WINDOW_SECONDS)
        if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= WINDOW_SECONDS:
            return 400, {"error": "window_seconds_must_be_1_to_900"}
        with LOCK:
            p = pools.get(pool_id)
            if not p:
                return 404, {"error": "not_found"}
            c = next((c for c in p["codes"] if c["status"] == "unused"), None)
            if not c:
                return 409, {"error": "pool_empty", "pool_id": pool_id}
            t = now()
            c.update(status="issued", issued_at=t.isoformat(), expires_at=(t + dt.timedelta(seconds=window)).isoformat())
            rw = reward_of(p)
            return 201, {"pool_id": pool_id, **where(p), "reward_id": rw["reward_id"], "reward_title": rw["reward_title"],
                         "code": c["code"], "status": "issued", "issued_at": c["issued_at"], "expires_at": c["expires_at"],
                         "window_seconds": window,
                         "note": "Show the code with a visible timer counted on the phone. No member identity is stored with it."}

    @route("POST", r"/redemption/pools/" + POOL + r"/use")
    def use(q, body, pool_id):
        """Counter side: the code typed at the POS or terminal. Works once. A code that was never
        issued looks the same as an unknown code, so guessing reveals nothing."""
        code = (body or {}).get("code")
        if not isinstance(code, str) or not code.strip():
            return 400, {"error": "code_required"}
        code = code.strip().upper().replace(" ", "").replace("-", "")
        with LOCK:
            p = pools.get(pool_id)
            if not p:
                return 404, {"error": "not_found"}
            c = next((c for c in p["codes"] if c["code"] == code), None)
            if not c or c["status"] == "unused":
                return 404, {"error": "unknown_code"}
            t = now()
            if c["status"] == "void":
                return 410, {"error": "void", **staff_view(p, c, t)}
            if c["status"] == "used":
                return 409, {"error": "already_used", **staff_view(p, c, t)}
            if state(c, t) == "expired":
                return 410, {"error": "expired", **staff_view(p, c, t)}
            c.update(status="used", used_at=t.isoformat())
            return 200, staff_view(p, c, t)
