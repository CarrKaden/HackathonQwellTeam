#!/usr/bin/env python3
"""Generate the data for the optional reward-redemption side challenge (data/redemption/).

Reads the core files data/privacy/pos_profiles.csv, data/shared/places.json,
data/shared/rewards.json and data/privacy/redemptions.csv (it never rewrites them) and writes:

    data/redemption/pos_capabilities.csv   what each POS in pos_profiles.csv is assumed to support
    data/redemption/restaurant_cases.csv   six fictional sit-down restaurants, none of them partners yet
    data/redemption/place_methods.csv      the redemption method suggested for each of the 40 partner places
    data/redemption/code_pools.csv         pre-made single-use codes for places whose POS needs them

README.md and redemption_rules.md in the same folder are written by hand, not by this script.

Standard library only. It uses its own random stream (seed 20261214 + 601) and never the
wall clock, so the output is the same on every run:

    python tools/ext/gen_redemption.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import random
from collections import Counter
from pathlib import Path

OFFSET = 601
R = random.Random(20261214 + OFFSET)

# Copied from tools/generate_data.py; keep them identical. (Don't import that module: it
# would run the core generator's random stream.)
CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # the app's alphabet: no 0/O/1/I
BLOCKED_IN_CODES = (
    "FAG", "FGT", "DYK", "TRNY", "TRAP", "SHEM", "KKK", "NAZ", "NGR", "NGA", "KYK", "SPAZ",
    "CUNT", "CNT", "FUK", "FCK", "FUC", "FKN", "STFU", "WTF", "DTF", "CUM", "SEX", "XXX",
    "TWAT", "SLUT", "WHR", "RAPE", "ANAL", "PUSS", "WANK", "JEW", "GAY", "HATE", "H8", "KYS",
    "DEAD", "GUN", "666", "69", "420",
)
DIGITS = "".join(c for c in CODE_ALPHABET if c.isdigit())  # "23456789", for POS that take numbers only

CST = dt.timezone(dt.timedelta(hours=-6))  # America/Chicago in November
TRIAL_DAYS = [dt.date(2026, 11, 16) + dt.timedelta(days=i) for i in range(14)]  # Mon Nov 16 to Sun Nov 29
WINDOW_MINUTES = 15

ALNUM8 = r"^[A-Z0-9]{8}$"
POOL_CODE_LENGTH = 8  # pool codes are 8 characters unless the POS needs something shorter

ASSUMED = "Assumed for the exercise and not verified."

# What each POS is assumed to support. These are guesses about real vendors, made for the
# exercise. Every row must be checked against the vendor's own documentation and developer
# program before anyone relies on it. pool_code_pattern is the code format QWELL would load
# into the POS's discount feature; empty means the pack doesn't plan a code pool there.
CAPABILITIES = {
    "Square": {
        "supports_discount_codes": "yes",
        "accepts_custom_code_format": "unknown: assumed no bulk import of single-use codes for in-person sales",
        "pool_code_pattern": "",
        "can_scan_qr": "yes",
        "has_developer_api": "yes",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} Check Square's developer documentation and developer program. The pack assumes discounts "
                 "are set up as presets at the register, and that the counter phone or tablet can scan a QR with its "
                 "camera. If Square's API can create a one-time discount when a member taps redeem, the in-app code "
                 "could appear in the POS directly. That would be an integration, and it costs dev time.",
    },
    "Toast": {
        "supports_discount_codes": "yes",
        "accepts_custom_code_format": "letters and digits (assumed); the pack's pools use 8 characters",
        "pool_code_pattern": ALNUM8,
        "can_scan_qr": "unknown",
        "has_developer_api": "partner program",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} The team is checking a Toast developer account now. Confirm in Toast's developer "
                 "documentation and partner program whether discount codes can be loaded in bulk, whether a code can "
                 "be limited to one use, how codes behave in offline mode, and what API access a nonprofit partner "
                 "can get.",
    },
    "Clover": {
        "supports_discount_codes": "with an add-on",
        "accepts_custom_code_format": "unknown: assumed an app from Clover's app market is needed for single-use codes",
        "pool_code_pattern": "",
        "can_scan_qr": "yes",
        "has_developer_api": "yes",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} Check Clover's developer documentation and app market. The pack assumes the register "
                 "app has preset discounts, that single-use codes need an add-on, and that most Clover devices can "
                 "scan a QR.",
    },
    "Shopify POS": {
        "supports_discount_codes": "yes",
        "accepts_custom_code_format": "letters and digits, long codes allowed (assumed); the pack's pools use 8 characters",
        "pool_code_pattern": ALNUM8,
        "can_scan_qr": "yes",
        "has_developer_api": "yes",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} Check Shopify's developer documentation. The pack assumes discount codes made in the "
                 "store's admin, including codes created in bulk, can be applied at the POS and limited to one use.",
    },
    "Lightspeed": {
        "supports_discount_codes": "yes",
        "accepts_custom_code_format": "unknown",
        "pool_code_pattern": "",
        "can_scan_qr": "unknown",
        "has_developer_api": "yes",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} Check Lightspeed's developer documentation for the retail and restaurant products "
                 "separately; they may differ.",
    },
    "SpotOn": {
        "supports_discount_codes": "yes",
        "accepts_custom_code_format": "unknown",
        "pool_code_pattern": "",
        "can_scan_qr": "unknown",
        "has_developer_api": "partner program",
        "needs_internet": "partly",
        "notes": f"{ASSUMED} Check SpotOn's developer documentation and partner program. The pack treats code "
                 "entry and QR scanning as unknown, so SpotOn places fall back to a QR on a counter tablet or the "
                 "in-app code.",
    },
    "cash register only": {
        "supports_discount_codes": "no",
        "accepts_custom_code_format": "no code entry",
        "pool_code_pattern": "",
        "can_scan_qr": "no",
        "has_developer_api": "no",
        "needs_internet": "no",
        "notes": f"{ASSUMED} Ask each owner what their register can do. A plain register can't take or check a "
                 "code, so staff read the QW- code and the running timer on the member's phone.",
    },
    "phone or tablet, no POS app": {
        "supports_discount_codes": "no",
        "accepts_custom_code_format": "no POS; a code can be checked on a web page instead",
        "pool_code_pattern": "",
        "can_scan_qr": "yes",
        "has_developer_api": "no",
        "needs_internet": "yes",
        "notes": f"{ASSUMED} No POS vendor is involved. Check with each owner which device sits at the counter. "
                 "A phone or tablet camera can scan a QR that opens QWELL's verify link, and its browser can open "
                 "QWELL's staff page.",
    },
}
CAP_FIELDS = ["pos_system", "partner_places", "supports_discount_codes", "accepts_custom_code_format", "pool_code_pattern",
              "can_scan_qr", "has_developer_api", "needs_internet", "verified", "notes"]

# Fictional sit-down restaurants. None of them is a partner, so they aren't in places.json;
# each has one reward defined here so a pool can be made for it.
RESTAURANT_CASES = [
    {
        "case_id": "RC01", "name": "Heron & Hearth Kitchen", "kind": "full-service chain",
        "locations": "14 in Texas, 2 in Austin", "neighborhood": "Mueller",
        "how_guests_pay": "The server brings the check, takes the guest's card to a terminal at the server station "
                          "and brings back the slip. Guests never see the POS.",
        "who_enters_code": "The server types the code at the server station before running the card. A discount "
                           "over $10 needs a manager's card swipe.",
        "code_format_limits": "Head office loads every discount code. Letters and digits, 8 characters, single use. "
                              "A new batch takes about two business days to load.",
        "pool_code_pattern": ALNUM8, "code_length": 8, "code_chars": CODE_ALPHABET,
        "internet_at_terminal": "reliable", "staff_turnover": "high",
        "reward_id": "RCR01", "reward_title": "Free dessert with an entrée",
        "notes": "The Darden-style case from the December 7 call. A single location can't create codes, so QWELL's "
                 "pool has to go through head office ahead of time and be topped up before it runs out.",
        "pool_size": 24,
    },
    {
        "case_id": "RC02", "name": "Prickly Pear Cantina", "kind": "independent sit-down restaurant",
        "locations": "1 in Austin", "neighborhood": "East Cesar Chavez",
        "how_guests_pay": "The server brings a handheld card reader to the table and the guest pays there.",
        "who_enters_code": "The server, on the handheld, at the table.",
        "code_format_limits": "Letters and digits, up to 12 characters. The owner creates codes in the back office.",
        "pool_code_pattern": r"^[A-Z0-9]{1,12}$", "code_length": 8, "code_chars": CODE_ALPHABET,
        "internet_at_terminal": "spotty", "staff_turnover": "medium",
        "reward_id": "RCR02", "reward_title": "Free queso with two entrées",
        "notes": "The member can show the code to the server at the table. The handheld loses wifi on the patio on "
                 "busy nights, so this case needs the offline fallback.",
        "pool_size": 16,
    },
    {
        "case_id": "RC03", "name": "Night Owl Diner", "kind": "24-hour diner",
        "locations": "1 in Austin", "neighborhood": "North Loop",
        "how_guests_pay": "The server takes the check and the card to the register by the kitchen pass.",
        "who_enters_code": "The server keys the code into the register, and the shift lead approves it.",
        "code_format_limits": "An older POS. Discount codes are numbers only, up to 5 digits.",
        "pool_code_pattern": r"^[0-9]{1,5}$", "code_length": 5, "code_chars": DIGITS,
        "internet_at_terminal": "reliable", "staff_turnover": "high",
        "reward_id": "RCR03", "reward_title": "Free slice of pie",
        "notes": "QWELL's QW- codes won't fit this POS. The pool uses 5-digit codes made from the digits in the "
                 "app's alphabet (2 to 9), with the blocked list applied, so 666 and 69 never appear.",
        "pool_size": 14,
    },
    {
        "case_id": "RC04", "name": "Bluestem Supper Club", "kind": "fine dining",
        "locations": "1 in Austin", "neighborhood": "Zilker",
        "how_guests_pay": "The check comes in a folder. The server runs the card at a terminal in the back.",
        "who_enters_code": "Only a manager enters discounts, at the POS station in the back office.",
        "code_format_limits": "Letters and digits, up to 10 characters. The POS keeps its code list on a local "
                              "server in the office.",
        "pool_code_pattern": r"^[A-Z0-9]{1,10}$", "code_length": 8, "code_chars": CODE_ALPHABET,
        "internet_at_terminal": "none", "staff_turnover": "low",
        "reward_id": "RCR04", "reward_title": "Free appetizer with two entrées",
        "notes": "The terminal is on the restaurant's local network only; card payments go out over a separate line "
                 "and the POS sends its records once a night. Nothing at the terminal can check a code online. The "
                 "member's phone still runs the timer and records the tap. The manager checks the code on the phone, "
                 "crosses it off the printed pool sheet and enters it. The POS refuses a second use locally, and "
                 "QWELL learns the code was used when the nightly export is read.",
        "pool_size": 12,
    },
    {
        "case_id": "RC05", "name": "Paper Crane Noodle House", "kind": "family-style sit-down restaurant",
        "locations": "1 in Austin", "neighborhood": "Bouldin Creek",
        "how_guests_pay": "Guests pay at the host stand on the way out.",
        "who_enters_code": "The host, on the countertop tablet at the host stand.",
        "code_format_limits": "The tablet's POS app takes preset discounts only and can't hold a list of codes. The "
                              "tablet has a camera and a browser.",
        "pool_code_pattern": "", "code_length": 0, "code_chars": "",
        "internet_at_terminal": "reliable", "staff_turnover": "medium",
        "reward_id": "RCR05", "reward_title": "Free dumplings with a meal",
        "notes": "No pool. The host can scan the member's QR, or check the QW- code on QWELL's staff page and ring "
                 "the reward up as a preset discount.",
        "pool_size": 0,
    },
    {
        "case_id": "RC06", "name": "Riverbend Brewpub", "kind": "brewpub with tabs",
        "locations": "1 in Austin", "neighborhood": "Windsor Park",
        "how_guests_pay": "Guests open a tab with a card. The bartender closes the tab and runs the card at the end "
                          "of the visit.",
        "who_enters_code": "The bartender, on the bar's POS tablet, before closing the tab.",
        "code_format_limits": "Letters and digits, up to 8 characters. A discount can't be added after the card is run.",
        "pool_code_pattern": r"^[A-Z0-9]{1,8}$", "code_length": 8, "code_chars": CODE_ALPHABET,
        "internet_at_terminal": "reliable", "staff_turnover": "medium",
        "reward_id": "RCR06", "reward_title": "Free soft pretzel",
        "notes": "A member may tap redeem when they order and close the tab hours later. The bartender has to add "
                 "the code to the open tab within the 15 minutes, well before the card is run.",
        "pool_size": 10,
    },
]
CASE_FIELDS = ["case_id", "name", "kind", "locations", "neighborhood", "how_guests_pay", "who_enters_code",
               "code_format_limits", "pool_code_pattern", "internet_at_terminal", "staff_turnover", "reward_id",
               "reward_title", "notes"]
CASE_HOURS = {"RC01": (17, 22), "RC02": (17, 22), "RC03": (0, 24), "RC04": (18, 22), "RC06": (16, 23)}

METHOD_FIELDS = ["place_id", "place_name", "pos_system", "counter_device", "internet_at_counter", "staff_turnover",
                 "owner_wants", "method", "why", "offline_fallback", "caveat", "pool_ids"]
POOL_FIELDS = ["pool_id", "place_id", "case_id", "reward_id", "code", "status", "issued_at", "used_at", "note"]

CAMERA_DEVICES = ("phone", "countertop tablet")  # devices assumed to have a camera and a browser
BUSY_HOURS = {"7-10 am": (7, 10), "11 am-2 pm": (11, 14), "5-9 pm": (17, 21), "weekend mornings": (8, 12),
              "late night": (21, 24)}
FALLBACK = ("If the connection drops, staff check the code and the running timer on the member's phone and write "
            "the code, and nothing else, on a tally sheet to enter later.")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def choose_method(p: dict, cap: dict) -> tuple[str, str]:
    """The suggested method for one place and the reason, in a fixed order of rules."""
    pos, device = p["pos_system"], p["counter_device"]
    if p["internet_at_counter"] == "none":
        return "in_app_code", ("There's no internet at the counter. The timer runs on the member's phone and the reward "
                               "is used when they tap, so staff can honor the QW- code by checking it and the running "
                               "timer on the phone. A pool code or a QR verify link would need a connection to stay "
                               "single-use.")
    if cap["supports_discount_codes"] == "no" and cap["can_scan_qr"] == "no":
        return "in_app_code", ("A plain cash register can't take or check a code. Staff read the QW- code and the "
                               "running timer on the member's phone, check it on QWELL's staff page from any phone if "
                               "they can, and ring the reward up as a discount or a no-charge item.")
    if cap["pool_code_pattern"]:
        return "pool_code", (f"{pos} is assumed to hold a list of single-use discount codes (see pos_capabilities.csv). "
                             "QWELL loads a pool of codes ahead of time in the format the POS takes. Staff type the "
                             "code the app shows, and the discount appears in the POS's own reports.")
    if device in CAMERA_DEVICES:
        return "qr_scan", (f"The counter {device} has a camera and a browser. Scanning the member's QR opens QWELL's "
                           "verify link, which checks the code and marks it used, with nothing to type.")
    if cap["can_scan_qr"] == "yes":
        return "qr_scan", (f"{pos} is assumed to scan a QR on the counter {device}. The scan opens QWELL's verify link, "
                           "which checks the code and marks it used, with nothing to type.")
    return "in_app_code", (f"Neither {pos} nor the counter {device} is known to take a code list or open a link. Staff "
                           "check the QW- code on QWELL's staff page from any phone, or by eye with the running timer.")


def caveats(p: dict, method: str, has_pool: bool) -> str:
    out = []
    if method == "pool_code" and not has_pool:
        out.append("This place has no active reward right now, so it has no pool.")
    if p["internet_at_counter"] == "spotty" and method != "in_app_code":
        out.append("The connection here is spotty, so staff need to know the fallback.")
    wants = p["owner_wants"]
    if wants == "under 10 seconds per redemption" and method == "pool_code":
        out.append("The owner wants redemptions under 10 seconds; time how long typing an 8-character code takes.")
    if wants == "works when wifi is down" and method != "in_app_code":
        out.append("The owner asked for something that works when wifi is down, so demo the fallback.")
    if wants == "simple enough for a first-day cashier" or p["staff_turnover"] == "high":
        out.append("Staff change often here; a one-line instruction card at the register helps a new hire.")
    if wants == "a monthly total, nothing more":
        out.append("The owner wants a monthly total and nothing more; the partner report already gives one.")
    return " ".join(out)


def make_code(chars: str, length: int, taken: set) -> str:
    while True:
        code = "".join(R.choice(chars) for _ in range(length))
        if any(w in code for w in BLOCKED_IN_CODES) or code in taken:
            continue
        taken.add(code)
        return code


def trial_times(n: int, hours: tuple[int, int], weekends_only: bool = False) -> list[dt.datetime]:
    days = [d for d in TRIAL_DAYS if d.weekday() >= 5] if weekends_only else TRIAL_DAYS
    out = []
    for _ in range(n):
        d = R.choice(days)
        t = dt.datetime(d.year, d.month, d.day, R.randrange(*hours), R.randint(0, 59), R.randint(0, 59), tzinfo=CST)
        out.append(t)
    return sorted(out)


def build(data_dir: Path) -> dict:
    data_dir = Path(data_dir)
    out_dir = data_dir / "redemption"
    pos_rows = read_csv(data_dir / "privacy" / "pos_profiles.csv")
    rewards = json.loads((data_dir / "shared" / "rewards.json").read_text(encoding="utf-8"))
    redemptions = read_csv(data_dir / "privacy" / "redemptions.csv")

    # 1. One capabilities row per POS that partners actually use, most common first.
    counts = Counter(p["pos_system"] for p in pos_rows)
    missing = [k for k in counts if k not in CAPABILITIES]
    if missing:
        raise SystemExit(f"gen_redemption: no capabilities written for {missing}; add them to CAPABILITIES")
    cap_rows = [{"pos_system": k, "partner_places": n, **CAPABILITIES[k], "verified": "no"}
                for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    caps = {c["pos_system"]: c for c in cap_rows}

    # 2. Suggested method per place, and a pool per active reward wherever the method is pool_code.
    nov_used = Counter(r["reward_id"] for r in redemptions if r["status"] == "used" and r["created_at"].startswith("2026-11"))
    taken: set = set(r["code"] for r in redemptions)  # membership only; never iterated
    method_rows, pools = [], []
    for p in pos_rows:
        method, why = choose_method(p, caps[p["pos_system"]])
        pool_ids = []
        if method == "pool_code":
            for rw in rewards:
                if rw["place_id"] != p["place_id"] or not rw["is_active"]:
                    continue
                pool_id = f"POOL-{len(pools) + 1:03d}"
                pool_ids.append(pool_id)
                n = nov_used[rw["id"]]
                # About five weeks of last month's redemptions, at least 10, at most the reward's stock.
                size = max(10, min(math.ceil(n * 1.25), rw["stock"] or 999))
                used = min(size - 3, round(n * 14 / 30 * R.uniform(0.8, 1.2)))
                hours = BUSY_HOURS[p["busiest_hours"]]
                pools.append({"pool_id": pool_id, "place_id": p["place_id"], "case_id": "", "reward_id": rw["id"],
                              "size": size, "used": used, "hours": hours,
                              "weekends": p["busiest_hours"] == "weekend mornings",
                              "chars": CODE_ALPHABET, "length": POOL_CODE_LENGTH})
        method_rows.append({**p, "method": method, "why": why, "offline_fallback":
                            ("This is already the offline method." if method == "in_app_code" and p["internet_at_counter"] == "none"
                             else FALLBACK),
                            "caveat": caveats(p, method, bool(pool_ids)), "pool_ids": ";".join(pool_ids)})
    for c in RESTAURANT_CASES:
        if not c["pool_size"]:
            continue
        pools.append({"pool_id": f"POOL-{len(pools) + 1:03d}", "place_id": "", "case_id": c["case_id"],
                      "reward_id": c["reward_id"], "size": c["pool_size"], "used": R.randint(3, 8),
                      "hours": CASE_HOURS[c["case_id"]], "weekends": False,
                      "chars": c["code_chars"], "length": c["code_length"]})

    # 3. The codes. Pools were made on Monday, November 16, 2026 for a two-week trial that
    #    ended Sunday, November 29. Codes are issued in pool order, so the first ones in each
    #    pool are the used ones. Two rows are planted: one code voided before it was issued,
    #    and one code issued to a member who never came in (its 15 minutes ran out).
    void_pool = next(pl["pool_id"] for pl in pools if pl["case_id"] == "RC01")
    issued_pool = pools[0]["pool_id"]
    code_rows = []
    for pl in pools:
        codes = [make_code(pl["chars"], pl["length"], taken) for _ in range(pl["size"])]
        times = trial_times(pl["used"], pl["hours"], pl["weekends"])
        base = {"pool_id": pl["pool_id"], "place_id": pl["place_id"], "case_id": pl["case_id"], "reward_id": pl["reward_id"]}
        for i, code in enumerate(codes):
            row = {**base, "code": code, "status": "unused", "issued_at": "", "used_at": "", "note": ""}
            if i < len(times):
                t = times[i]
                row.update(status="used", issued_at=t.isoformat(),
                           used_at=(t + dt.timedelta(seconds=R.randint(60, 14 * 60))).isoformat())
            elif i == len(times) and pl["pool_id"] == issued_pool:
                t = dt.datetime(2026, 11, 28, 12, 41, 7, tzinfo=CST)
                if times and t <= times[-1]:  # codes go out in pool order, so it comes after the used ones
                    t = times[-1] + dt.timedelta(minutes=53)
                row.update(status="issued", issued_at=t.isoformat(),
                           note="Issued when a member tapped redeem, never entered at the counter. Its 15 minutes ran "
                                "out at " + (t + dt.timedelta(minutes=WINDOW_MINUTES)).strftime("%H:%M") + ".")
            elif i == len(times) and pl["pool_id"] == void_pool:
                row.update(status="void",
                           note="Voided before it was issued: a server typed it into the POS during setup to test the "
                                "discount, so head office withdrew it.")
            code_rows.append(row)

    write_csv(out_dir / "pos_capabilities.csv", cap_rows, CAP_FIELDS)
    write_csv(out_dir / "restaurant_cases.csv", RESTAURANT_CASES, CASE_FIELDS)
    write_csv(out_dir / "place_methods.csv", method_rows, METHOD_FIELDS)
    write_csv(out_dir / "code_pools.csv", code_rows, POOL_FIELDS)
    return {
        "pos_systems": len(cap_rows), "restaurant_cases": len(RESTAURANT_CASES), "place_methods": len(method_rows),
        "methods": dict(sorted(Counter(m["method"] for m in method_rows).items())),
        "pools": len(pools), "pool_codes": len(code_rows),
        "pool_code_status": dict(sorted(Counter(r["status"] for r in code_rows).items())),
    }


if __name__ == "__main__":
    print(json.dumps(build(Path(__file__).resolve().parents[2] / "data"), indent=2))
