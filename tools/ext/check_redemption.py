#!/usr/bin/env python3
"""Check the reward-redemption side challenge's data (data/redemption/).

    python tools/ext/check_redemption.py

check(data_dir) returns a list of problems; an empty list means every check passed.
It confirms that pool codes are unique, spell nothing on the blocked list and fit each
POS's format, that every pool links to a real place and reward or to a restaurant case,
that the planted rows are there, and that the files hold only fake emails and phones.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Copied from tools/generate_data.py; keep them identical.
CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
BLOCKED_IN_CODES = (
    "FAG", "FGT", "DYK", "TRNY", "TRAP", "SHEM", "KKK", "NAZ", "NGR", "NGA", "KYK", "SPAZ",
    "CUNT", "CNT", "FUK", "FCK", "FUC", "FKN", "STFU", "WTF", "DTF", "CUM", "SEX", "XXX",
    "TWAT", "SLUT", "WHR", "RAPE", "ANAL", "PUSS", "WANK", "JEW", "GAY", "HATE", "H8", "KYS",
    "DEAD", "GUN", "666", "69", "420",
)
METHODS = ("in_app_code", "pool_code", "qr_scan")
STATUSES = ("unused", "issued", "used", "void")
FILES = {
    "pos_capabilities.csv": ["pos_system", "partner_places", "supports_discount_codes", "accepts_custom_code_format",
                             "pool_code_pattern", "can_scan_qr", "has_developer_api", "needs_internet", "verified", "notes"],
    "restaurant_cases.csv": ["case_id", "name", "kind", "locations", "neighborhood", "how_guests_pay", "who_enters_code",
                             "code_format_limits", "pool_code_pattern", "internet_at_terminal", "staff_turnover",
                             "reward_id", "reward_title", "notes"],
    "place_methods.csv": ["place_id", "place_name", "pos_system", "counter_device", "internet_at_counter", "staff_turnover",
                          "owner_wants", "method", "why", "offline_fallback", "caveat", "pool_ids"],
    "code_pools.csv": ["pool_id", "place_id", "case_id", "reward_id", "code", "status", "issued_at", "used_at", "note"],
}
IDENTITY_COLUMNS = ("member_ref", "member_id", "user_id", "email", "phone", "name_of_member", "device_id", "ip")

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check(data_dir) -> list[str]:
    data_dir = Path(data_dir)
    d = data_dir / "redemption"
    problems: list[str] = []

    def need(ok, msg):
        if not ok:
            problems.append(msg)

    for name in list(FILES) + ["README.md", "redemption_rules.md"]:
        if not (d / name).is_file():
            problems.append(f"missing data/redemption/{name}")
    if problems:
        return problems
    brief = data_dir.parent / "tracks" / "side-challenge-reward-redemption" / "README.md"
    need(brief.is_file(), "missing tracks/side-challenge-reward-redemption/README.md")

    tables = {}
    for name, cols in FILES.items():
        with (d / name).open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            need(reader.fieldnames == cols, f"{name}: columns are {reader.fieldnames}, expected {cols}")
            need(not any(c in IDENTITY_COLUMNS for c in reader.fieldnames or []), f"{name}: has a member identity column")
            tables[name] = list(reader)
    caps, cases, methods, codes = (tables[n] for n in FILES)

    # Fake-only emails and phones in every file in the folder (and the brief).
    for path in sorted(d.rglob("*")) + ([brief] if brief.is_file() else []):
        if path.is_dir() or path.suffix not in (".csv", ".json", ".jsonl", ".md"):
            continue
        text = path.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            need(bool(SAFE_DOMAIN.search(m.group(1))), f"{path.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            digits = re.sub(r"\D", "", m.group(0))
            need(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx: {m.group(0)}")
        for m in re.finditer(r"(?<![\w.-])\+?1?\d{10}(?![\w.-])", text):
            digits = m.group(0)[-10:]
            need(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx: {m.group(0)}")

    # Core files these link to.
    pos_profiles = _rows(data_dir / "privacy" / "pos_profiles.csv")
    places = {p["id"]: p for p in json.loads((data_dir / "shared" / "places.json").read_text(encoding="utf-8"))}
    rewards = {r["id"]: r for r in json.loads((data_dir / "shared" / "rewards.json").read_text(encoding="utf-8"))}
    core_codes = {r["code"] for r in _rows(data_dir / "privacy" / "redemptions.csv")}

    # pos_capabilities: one row per POS in pos_profiles.csv, each marked as an unverified assumption.
    pos_count = Counter(p["pos_system"] for p in pos_profiles)
    cap_by = {c["pos_system"]: c for c in caps}
    need(len(cap_by) == len(caps), "pos_capabilities: duplicate pos_system")
    need(set(cap_by) == set(pos_count), f"pos_capabilities: systems {sorted(cap_by)} != pos_profiles {sorted(pos_count)}")
    for c in caps:
        need(c["partner_places"] == str(pos_count.get(c["pos_system"], 0)), f"pos_capabilities {c['pos_system']}: partner_places")
        need(c["verified"] in ("no", "yes"), f"pos_capabilities {c['pos_system']}: verified must be yes or no")
        if c["verified"] == "no":
            need("Assumed" in c["notes"] and "check" in c["notes"].lower(),
                 f"pos_capabilities {c['pos_system']}: notes must say it's assumed and must be checked")
        if c["pool_code_pattern"]:
            try:
                re.compile(c["pool_code_pattern"])
            except re.error:
                problems.append(f"pos_capabilities {c['pos_system']}: bad pool_code_pattern")

    # restaurant_cases: the cases the call asked for.
    case_by = {c["case_id"]: c for c in cases}
    need(len(case_by) == len(cases), "restaurant_cases: duplicate case_id")
    need(5 <= len(cases) <= 8, f"restaurant_cases: {len(cases)} cases, expected about 6")
    need(not any(c["case_id"] in places or c["reward_id"] in rewards for c in cases), "restaurant_cases: an id collides with a core id")
    need(any("chain" in c["kind"] and "terminal" in c["how_guests_pay"] and re.search(r"server|manager", c["who_enters_code"], re.I)
             for c in cases), "restaurant_cases: no Darden-style chain where a server or manager types the code at a terminal")
    need(any(c["internet_at_terminal"] == "none" for c in cases), "restaurant_cases: no case without internet at the terminal")
    need(any(c["pool_code_pattern"].startswith("^[0-9]") for c in cases), "restaurant_cases: no case with numeric-only codes")
    for c in cases:
        need(c["internet_at_terminal"] in ("reliable", "spotty", "none"), f"restaurant_cases {c['case_id']}: internet_at_terminal")
        need(c["staff_turnover"] in ("low", "medium", "high"), f"restaurant_cases {c['case_id']}: staff_turnover")

    # place_methods: every partner place, a known method, pools exactly where the method is pool_code.
    meth_by = {m["place_id"]: m for m in methods}
    need(set(meth_by) == {p["place_id"] for p in pos_profiles} and len(methods) == len(pos_profiles),
         "place_methods: should have one row per place in pos_profiles.csv")
    need({m["method"] for m in methods} == set(METHODS), "place_methods: every method should be used at least once")
    for m in methods:
        need(m["method"] in METHODS, f"place_methods {m['place_name']}: unknown method {m['method']}")
        need(bool(m["why"]) and bool(m["offline_fallback"]), f"place_methods {m['place_name']}: why and offline_fallback needed")
        if m["internet_at_counter"] == "none":
            need(m["method"] == "in_app_code", f"place_methods {m['place_name']}: no internet, so the method should be in_app_code")
        if m["method"] == "pool_code":
            need(bool(cap_by.get(m["pos_system"], {}).get("pool_code_pattern")), f"place_methods {m['place_name']}: pool_code on a POS with no pool format")

    # code_pools.
    pool_owner: dict[str, tuple] = {}
    seen: set = set()
    status_count = Counter()
    for r in codes:
        pid, code, st = r["pool_id"], r["code"], r["status"]
        tag = f"code_pools {pid} {code}"
        status_count[st] += 1
        need(re.fullmatch(r"POOL-\d{3}", pid) is not None, f"{tag}: pool_id format")
        need(code not in seen, f"{tag}: duplicate code")
        seen.add(code)
        need(code not in core_codes, f"{tag}: same as a code in redemptions.csv")
        need(bool(code) and all(ch in CODE_ALPHABET for ch in code), f"{tag}: character outside the app's alphabet")
        need(not any(w in code for w in BLOCKED_IN_CODES), f"{tag}: spells a blocked word")
        need(st in STATUSES, f"{tag}: unknown status {st}")
        owner = (r["place_id"], r["case_id"], r["reward_id"])
        need(pool_owner.setdefault(pid, owner) == owner, f"{tag}: pool mixes places, cases or rewards")
        need(bool(r["place_id"]) != bool(r["case_id"]), f"{tag}: needs exactly one of place_id and case_id")
        pattern = ""
        if r["place_id"]:
            need(r["place_id"] in places, f"{tag}: unknown place_id")
            rw = rewards.get(r["reward_id"])
            need(rw is not None and rw["place_id"] == r["place_id"], f"{tag}: reward isn't one of that place's rewards")
            need(rw is None or rw["is_active"], f"{tag}: pool for an inactive reward")
            m = meth_by.get(r["place_id"])
            need(m is not None and m["method"] == "pool_code" and pid in m["pool_ids"].split(";"),
                 f"{tag}: place_methods doesn't list this pool")
            pattern = cap_by.get(m["pos_system"] if m else "", {}).get("pool_code_pattern", "")
        elif r["case_id"]:
            c = case_by.get(r["case_id"])
            need(c is not None, f"{tag}: unknown case_id")
            need(c is None or c["reward_id"] == r["reward_id"], f"{tag}: reward_id isn't the case's reward")
            pattern = c["pool_code_pattern"] if c else ""
        need(bool(pattern) and re.fullmatch(pattern, code) is not None, f"{tag}: doesn't fit the POS format {pattern!r}")
        # Status and times agree.
        if st == "unused":
            need(not r["issued_at"] and not r["used_at"], f"{tag}: unused code with times")
        elif st == "void":
            need(not r["used_at"] and bool(r["note"]), f"{tag}: void code needs a note and no used_at")
        elif st == "issued":
            need(bool(r["issued_at"]) and not r["used_at"], f"{tag}: issued code needs issued_at and no used_at")
        elif st == "used":
            try:
                a, b = dt.datetime.fromisoformat(r["issued_at"]), dt.datetime.fromisoformat(r["used_at"])
                need(dt.timedelta(0) < b - a <= dt.timedelta(minutes=15), f"{tag}: used outside its 15-minute window")
                need(a.utcoffset() is not None, f"{tag}: times need an explicit offset")
            except ValueError:
                problems.append(f"{tag}: bad timestamps")
    for m in methods:  # every listed pool exists, and every pool_code place with an active reward has one
        for pid in filter(None, m["pool_ids"].split(";")):
            need(pool_owner.get(pid, ("",))[0] == m["place_id"], f"place_methods {m['place_name']}: pool {pid} missing")
        if m["method"] == "pool_code":
            active = [rid for rid, rw in rewards.items() if rw["place_id"] == m["place_id"] and rw["is_active"]]
            need(len(m["pool_ids"].split(";") if m["pool_ids"] else []) == len(active),
                 f"place_methods {m['place_name']}: should have one pool per active reward")
    for c in cases:
        has_pool = any(o[1] == c["case_id"] for o in pool_owner.values())
        need(has_pool == bool(c["pool_code_pattern"]), f"restaurant_cases {c['case_id']}: pool should exist exactly when it takes codes")

    # Planted rows: one code voided before issue, one issued and never used (expired).
    need(status_count["void"] == 1, f"code_pools: expected 1 void code, found {status_count['void']}")
    need(status_count["issued"] == 1, f"code_pools: expected 1 issued-but-never-used code, found {status_count['issued']}")
    issued = [r for r in codes if r["status"] == "issued"]
    if issued:
        try:
            t = dt.datetime.fromisoformat(issued[0]["issued_at"])
            need(t + dt.timedelta(minutes=15) < dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc), "code_pools: issued code isn't expired")
            used_before = [dt.datetime.fromisoformat(r["issued_at"]) for r in codes if r["pool_id"] == issued[0]["pool_id"] and r["status"] == "used"]
            need(all(u < t for u in used_before), "code_pools: issued code should come after its pool's used codes")
        except ValueError:
            problems.append("code_pools: issued code has a bad issued_at")

    # The rules file covers what the call agreed.
    rules = (d / "redemption_rules.md").read_text(encoding="utf-8").lower()
    for phrase in ("i'm redeeming it now", "15 minutes", "single use", "staff see", "offline", "open questions",
                   "doesn't show up", "early", "market share"):
        need(phrase in rules, f"redemption_rules.md: doesn't mention {phrase!r}")
    readme = (d / "README.md").read_text(encoding="utf-8")
    need("assum" in readme.lower() and "developer" in readme.lower(), "README.md: must say the POS capabilities are assumptions to check")
    for r in codes:  # the README names the planted rows by pool, so it must match the data
        if r["status"] in ("void", "issued"):
            need(f"`{r['pool_id']}`" in readme, f"README.md: doesn't name {r['pool_id']}, where the {r['status']} code is")
    need(f"{len(codes)} single-use codes in {len(pool_owner)} pools" in readme, "README.md: code and pool counts are out of date")
    return problems


if __name__ == "__main__":
    fails = check(Path(__file__).resolve().parents[2] / "data")
    if fails:
        print(f"{len(fails)} problem(s):")
        for f in fails[:50]:
            print(" -", f)
        sys.exit(1)
    print("redemption: all checks passed.")
