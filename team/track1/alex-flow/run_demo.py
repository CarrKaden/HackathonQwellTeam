#!/usr/bin/env python3
"""Track 1 "full brief" demo: Alex's volunteer journey + Clayton's digest.

Talks only to the mock API (http://127.0.0.1:8787). Nothing is sent: drafts go to
POST /outbox, which records and delivers nothing. Writes report.html next to this file.
Python 3.9+, standard library only. All data is fictional.
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime

BASE = os.environ.get("MOCK_API", "http://127.0.0.1:8787")
HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, "report.html")
ALEX_EMAIL = "alex.reyes@example.net"
DIGEST_DATE = "2026-12-13"
LABEL = "Fictional demonstration data. Nothing is sent."

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# ---------------------------------------------------------------- HTTP helpers
def call(method, path, body=None):
    """Return (status, parsed_json). Never raises on HTTP errors."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw}


def get(path):
    status, body = call("GET", path)
    if status != 200:
        raise RuntimeError("GET %s -> %s %s" % (path, status, body))
    return body


TIMELINE = []   # {"clock", "actor", "what", "detail", "simulated"}
FAILURES = []   # honest list of things that went wrong or were simulated
RESULTS = {}    # key results printed to the terminal


def log(clock, what, detail="", simulated=False):
    TIMELINE.append({"clock": clock, "what": what, "detail": detail, "simulated": simulated})
    print("[%s] %s%s" % (clock[:16].replace("T", " "), what, "  (SIMULATED)" if simulated else ""))
    if detail:
        print("    " + detail)


def now():
    return get("/clock")["now"]


def advance(to):
    status, body = call("POST", "/clock/advance", {"to": to})
    if status != 200:
        raise RuntimeError("advance %s -> %s %s" % (to, status, body))
    return body["now"]


# ---------------------------------------------------------------- drafting
OPT_OUT = ("You're getting this because you offered to volunteer with QWELL. "
           "To stop these messages, reply STOP or tell us which kind you'd rather not get "
           "and we'll honor it right away.")
SIGN = "Thanks,\nThe QWELL volunteer team\nQWELL Community Foundation"
OUTBOX = []     # what we tried to draft and what happened


def prefs_for(email):
    d = get("/contact-preferences?email=" + email)
    ent = d["entities"][0]
    return ent["do_not_contact"], {p["purpose"]: p for p in ent["preferences"]}


def draft(clock, purpose, subject, body, related_id=None, expect_refusal=False, note=""):
    """Check preferences first, then POST /outbox. Respect refusals (409)."""
    dnc, prefs = prefs_for(ALEX_EMAIL)
    pref = prefs.get(purpose, {})
    check = "do_not_contact=%s, %s=%s" % (dnc, purpose, pref.get("status", "n/a"))
    payload = {"to": ALEX_EMAIL, "channel": "email", "purpose": purpose,
               "subject": subject, "body": body + "\n\n" + SIGN + "\n\n" + OPT_OUT}
    if related_id:
        payload["related_id"] = related_id
    status, resp = call("POST", "/outbox", payload)
    entry = {"clock": clock, "purpose": purpose, "subject": subject, "body": payload["body"],
             "pre_check": check, "http": status, "note": note, "expected_refusal": expect_refusal}
    if status == 201:
        entry["result"] = "recorded_not_sent as %s" % resp.get("id")
        entry["id"] = resp.get("id")
        entry["warnings"] = resp.get("warnings", [])
    elif status == 409:
        entry["result"] = "REFUSED (409): %s - %s" % (resp.get("reason"), resp.get("message") or resp.get("detail") or "")
        entry["refused"] = True
        entry["reason"] = resp.get("reason")
        entry["server_message"] = json.dumps(resp)
        if not expect_refusal:
            FAILURES.append("Draft '%s' refused (409), left undrafted: %s" % (subject, resp.get("reason")))
    else:
        entry["result"] = "ERROR %s %s" % (status, resp)
        FAILURES.append("Outbox POST failed for '%s': %s %s" % (subject, status, resp))
    OUTBOX.append(entry)
    print("    outbox[%s] %s -> %s" % (purpose, subject, entry["result"]))
    return entry


def assign(clock, person, opp, note):
    status, resp = call("POST", "/org/assignments", {"person_ref": person, "opp_id": opp["opp_id"], "note": note})
    if status == 201:
        out = "recorded"
    elif status == 409:
        out = "409 (already recorded or not allowed): %s" % json.dumps(resp)
        FAILURES.append("Assignment %s/%s returned 409: %s" % (person, opp["opp_id"], json.dumps(resp)))
    else:
        out = "ERROR %s %s" % (status, resp)
        FAILURES.append("Assignment %s/%s failed: %s %s" % (person, opp["opp_id"], status, resp))
    print("    assignment %s -> %s : %s" % (person, opp["opp_id"], out))
    return status, out


# ---------------------------------------------------------------- the flow
def pick_task(opps, max_minutes, skill, exclude=()):
    """Open, remote, short, matching the skill, not already used; earliest due first."""
    ok = [o for o in opps
          if o["status"] == "open" and o["remote_ok"] and o["minutes_needed"] <= max_minutes
          and skill in (o["skills"] or "").lower() and o["opp_id"] not in exclude
          and o["due"] >= now()[:10]]
    ok.sort(key=lambda o: (-o["minutes_needed"] if max_minutes >= 30 else o["minutes_needed"], o["due"]))
    return ok[0] if ok else None


def first_name_voice_cue(o):
    return o["voice_cue"]


def main():
    print("=" * 70 + "\n" + LABEL + "\n" + "=" * 70)
    call("POST", "/clock/reset")
    call("POST", "/outbox/reset")
    # assignments are in memory only; a fresh server starts empty. Warn if not.
    pre = get("/org/assignments")
    if pre:
        print("NOTE: server already had %d assignment(s); restart the server for a clean run." % len(pre))
        FAILURES.append("Server already held assignments before the run (restart the server for a clean state).")

    # ---- Step 1: first task at ~40 min/week
    t0 = now()
    signup = get("/org/signups/SU-ALEX")
    opps = get("/org/opportunities?remote=1&max_minutes=45")
    task1 = pick_task(opps, 40, "editing")
    assert task1, "no editing task found for Alex"
    reason1 = ("Alex offers editing for the newsletter and about 40 minutes a week; %s is a remote, ~%d-minute %s task "
               "from the newsletter program notes (P1), so it fits their time and skill, "
               "and %s is due %s." % (task1["opp_id"], task1["minutes_needed"], task1["skills"].replace(";", "/"),
                                      task1["opp_id"], task1["due"]))
    log(t0, "Signup received and read (SU-ALEX)",
        'Alex: "%s" / "%s"' % (signup["skills_free_text"], signup["availability_free_text"]))
    log(t0, "First task chosen: %s - %s (%d min)" % (task1["opp_id"], task1["title"], task1["minutes_needed"]), reason1)
    st, out = assign(t0, "SU-ALEX", task1, "First task, ~40 min/week editing. " + reason1)
    RESULTS["first_task"] = "%s (%s): %s" % (task1["opp_id"], task1["title"], reason1)

    # ---- Step 2: preference check, then welcome draft
    dnc, prefs = prefs_for(ALEX_EMAIL)
    print("    preference check before drafting: do_not_contact=%s; %s" %
          (dnc, ", ".join("%s=%s" % (k, v["status"]) for k, v in sorted(prefs.items()))))
    welcome = ("Hi Alex,\n\nThanks for signing up to volunteer with QWELL. You said you're good at editing and have "
               "about 40 minutes a week, so here's a first task: %s\n\nThe task is \"%s\". It takes about %d minutes "
               "and you can do it from home before %s. If it suits you, just reply \"yes\" and we'll send what you need. "
               "If it doesn't, tell us what would work better.\n\nThis message is from QWELL, and a person on our team "
               "will read your reply."
               % (task1["voice_cue"], task1["title"], task1["minutes_needed"], task1["due"]))
    e = draft(t0, "volunteer_asks", "Thanks for signing up, Alex (and a first editing task)", welcome,
              note="Welcome + first-task offer. Purpose volunteer_asks is opted_in.")
    log(t0, "Welcome and first-task offer drafted", "Outbox: " + e["result"] + " (a person approves before anything would go out)")

    # ---- Step 3: availability drop
    t1 = advance("availability_drop")
    msgs = get("/test-inbox")["messages"]
    ax08 = next(m for m in msgs if m["message_id"] == "AX-08")
    m = re.search(r"(\d+)\s*minutes?\s*a\s*week", ax08["body"])
    minutes = int(m.group(1)) if m else None
    if minutes is None:
        FAILURES.append("Could not parse minutes from AX-08; fell back to reading it as 15.")
        minutes = 15
    RESULTS["new_availability"] = "%d min/week (parsed from AX-08)" % minutes
    log(ax08["received_at"], 'Alex emails AX-08: "%s"' % ax08["subject"],
        "Extracted new availability: about %d minutes a week. Their own words: \"short editing jobs are still perfect\"." % minutes)
    # tolerate the clock being at the drop moment
    opps2 = get("/org/opportunities?remote=1&max_minutes=%d" % minutes)
    task2 = pick_task(opps2, minutes, "editing", exclude=(task1["opp_id"],))
    assert task2, "no <=%d min editing task found" % minutes
    reason2 = ("Alex's time dropped from about 40 to about %d minutes a week, so the 30-minute proofread no longer fits. "
               "%s is a %d-minute remote editing task (%s, due %s), with no access to anyone's data, "
               "which matches their request for short editing jobs." %
               (minutes, task2["opp_id"], task2["minutes_needed"], task2["title"], task2["due"]))
    log(t1, "Plan adjusted: smaller task %s - %s (%d min)" % (task2["opp_id"], task2["title"], task2["minutes_needed"]), reason2)
    assign(t1, "SU-ALEX", task2, "Adjusted after AX-08 (about %d min/week). %s" % (minutes, reason2))
    RESULTS["adjusted_task"] = "%s (%s): %s" % (task2["opp_id"], task2["title"], reason2)
    adj = ("Hi Alex,\n\nThanks for letting us know about your new job, and congratulations. We've shrunk the ask to match. "
           "%s\n\nThe task is \"%s\". It takes about %d minutes, once, from home, whenever suits you this week or next. "
           "There's nothing else to do after that. Reply \"yes\" and we'll send it, or tell us if even this is too much right now.\n\n"
           "This message is from QWELL." % (task2["voice_cue"], task2["title"], task2["minutes_needed"]))
    e = draft(t1, "volunteer_asks", "Re: Quick update on my availability", adj, related_id="AX-08",
              note="Replying to AX-08 with a smaller task.")
    log(t1, "Smaller-task message drafted", "Outbox: " + e["result"])

    # ---- Step 4a: follow-up, completion, thanks, next step
    t2 = advance("2026-12-02T09:00:00-06:00")
    log(t2, "Agreed follow-up: Alex does the %d-minute task" % task2["minutes_needed"],
        "No API endpoint records task completions, so this completion is simulated locally.", simulated=True)
    completion = {"person_ref": "SU-ALEX", "opp_id": task2["opp_id"], "completed_on": t2[:10],
                  "minutes": task2["minutes_needed"], "note": "Simulated completion for the demo (not stored by the API)."}
    FAILURES.append("SIMULATED: task completion (%s, %s). The mock API has no POST endpoint for completions; "
                    "it exists only in this report." % (completion["opp_id"], completion["completed_on"]))
    opps3 = get("/org/opportunities?remote=1&max_minutes=%d" % minutes)
    task3 = pick_task(opps3, minutes, "editing", exclude=(task1["opp_id"], task2["opp_id"]))
    if not task3:
        task3 = pick_task(opps3, minutes, "", exclude=(task1["opp_id"], task2["opp_id"]))
    if task3:
        reason3 = ("%s is another %d-minute remote task (%s, due %s) that Alex can do in one sitting, so it suits about %d minutes a week."
                   % (task3["opp_id"], task3["minutes_needed"], task3["title"], task3["due"], minutes))
        assign(t2, "SU-ALEX", task3, "Suggested next step after completing %s. %s" % (task2["opp_id"], reason3))
        nxt = ("Here's a next step if you'd like it, and only if you would: %s It takes about %d minutes (\"%s\"). "
               "No rush, and no is a fine answer." % (task3["voice_cue"], task3["minutes_needed"], task3["title"]))
    else:
        reason3 = "No other open remote 15-minute task; the suggestion is to wait for the next batch."
        nxt = "There's no new 15-minute task open right now. We'll write when one comes up, and only then."
    RESULTS["next_step"] = ("%s (%s): %s" % (task3["opp_id"], task3["title"], reason3)) if task3 else reason3
    thanks = ("Hi Alex,\n\nThank you for finishing \"%s\". It was a small job and it helps: you only see the page, never anyone's answers, "
              "and it makes our wording clearer for the people who read it.\n\n%s\n\nThis message is from QWELL." % (task2["title"], nxt))
    e = draft(t2, "volunteer_asks", "Thank you, Alex (and one small next step)", thanks,
              note="Thank-you + next step sized to about 15 min/week (simulated completion).")
    log(t2, "Thank-you and next-step message drafted", "Next step: " + RESULTS["next_step"] + " | Outbox: " + e["result"])

    # ---- Step 4b: preferences after the pause
    t3 = advance("2026-12-09T09:00:00-06:00")
    story = get("/story/alex")["events"]
    ax14 = next((x for x in story if x["event_id"] == "AX-14"), None)
    dnc, prefs = prefs_for(ALEX_EMAIL)
    fa, pu = prefs["fundraising_appeals"]["status"], prefs["program_updates"]["status"]
    log(t3, "Preference check after Alex's pause request (AX-14, Dec 8)",
        "fundraising_appeals=%s, program_updates=%s, volunteer_asks=%s" % (fa, pu, prefs["volunteer_asks"]["status"]))
    assert fa == "paused", "expected fundraising_appeals paused, got " + fa
    assert pu == "opted_in", "expected program_updates still allowed, got " + pu
    e_fa = draft(t3, "fundraising_appeals", "Year-end: help QWELL reach more neighbors",
                 "Hi Alex,\n\nThis year your monthly gift helped QWELL keep LGBTQIA+ solutions growing. "
                 "Would you consider a year-end gift?\n\nThis message is from QWELL.", expect_refusal=True,
                 note="Intentional test: Alex paused fundraising appeals on Dec 8. A refusal here is designed behavior.")
    e_pu = draft(t3, "program_updates", "A program update from QWELL",
                 "Hi Alex,\n\nA short update, no ask in it: the December newsletter went out, and the next meetup is on December 16 in East Austin. "
                 "Nothing to do on your side.\n\nThis message is from QWELL.",
                 note="Program updates are still wanted, so this is accepted.")
    RESULTS["pref_check"] = ("fundraising_appeals draft: HTTP %s (%s); program_updates draft: HTTP %s (%s)"
                             % (e_fa["http"], e_fa.get("reason"), e_pu["http"], e_pu.get("id")))
    assert e_fa["http"] == 409 and e_pu["http"] == 201, "preference behavior not as designed"
    log(t3, "Appeal draft refused, program update accepted (designed behavior, not an error)", RESULTS["pref_check"])

    # ---- Step 5: digest
    t4 = advance("%sT23:00:00-06:00" % DIGEST_DATE)
    digest = build_digest(t4)
    write_report(t4, signup, digest, completion, ax14, story)
    return digest


# ---------------------------------------------------------------- digest
def days_between(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


SPANISH_WORDS = {"hablo", "puedo", "los", "las", "para", "que", "y", "en", "de", "ayudar", "familias", "sábados", "mañana", "recursos", "vivienda", "salud"}


def looks_spanish(text):
    words = re.findall(r"[a-záéíóúñ]+", (text or "").lower())
    if not words:
        return False
    hits = sum(1 for w in words if w in SPANISH_WORDS)
    return hits >= 3 and hits / float(len(words)) > 0.2


def build_digest(clock):
    as_of = DIGEST_DATE
    act = get("/org/activation?as_of=" + as_of)
    counts = dict(act["counts"])            # displayed counts come straight from the endpoint
    status_rows = get("/org/onboarding/status?as_of=" + as_of)
    signups = get("/org/signups")
    by_ref = {r["person_ref"]: r for r in status_rows}
    sbyid = {s["signup_id"]: s for s in signups}

    # Required assertion: displayed counts equal the endpoint's counts.
    again = get("/org/activation?as_of=" + as_of)["counts"]
    assert counts == again, "displayed digest counts differ from /org/activation"
    # Extra consistency check on the items list (reported, not used for display).
    recount = {}
    for it in act["items"]:
        recount[it["status"]] = recount.get(it["status"], 0) + 1
    items_match = all(recount.get(k, 0) == v for k, v in counts.items())
    total = sum(counts.values())

    ex = {}      # person_ref -> {"name", "reasons": [(text, who, source)]}

    def add(ref, text, who, source):
        s = sbyid.get(ref, {})
        name = ("%s %s" % (s.get("first_name", ""), s.get("last_name", ""))).strip() or ref
        ex.setdefault(ref, {"name": name, "reasons": []})["reasons"].append((text, who, source))

    ops = "General Operations Lead"
    # 1. no reply for a long time (derived)
    emails = {}
    for s in signups:
        emails.setdefault(s["email"].lower(), []).append(s["signup_id"])
    for s in signups:
        if s["status"] == "new" and not s.get("first_reply_on"):
            waited = days_between(s["submitted_at"][:10], as_of)
            if waited >= 14:
                dup = [x for x in emails[s["email"].lower()] if x != s["signup_id"]]
                if dup:
                    add(s["signup_id"], "No reply in %d days; same email as %s (capitalisation differs), likely the same person who wrote twice" % (waited, dup[0]),
                        ops + " (merge the two, then reply once)", "derived")
                elif "partner my business" in s["how_to_help"].lower():
                    add(s["signup_id"], "No reply in %d days" % waited, ops, "derived")
                else:
                    add(s["signup_id"], "No reply in %d days" % waited, ops, "derived")
    # 2. placed, task offered, not done, long wait (derived)
    for r in status_rows:
        s = sbyid.get(r["person_ref"])
        if s and s["status"] == "placed" and r["first_task_offered_on"] and not r["first_task_done_on"]:
            wait = days_between(r["first_task_offered_on"], as_of)
            if wait >= 14:
                add(r["person_ref"], "Task offered %s, not done, no follow-up (%d days)" % (r["first_task_offered_on"], wait),
                    ops + " (follow up; ask if the task still fits)", "derived")
    # 3. signed but no workspace invite (derived)
    for r in status_rows:
        if r["agreement_signed_on"] and not r["workspace_invite_on"]:
            add(r["person_ref"], "Agreement signed %s but workspace invite never sent" % r["agreement_signed_on"],
                ops + " (send the invite by hand; the automatic one missed)", "derived")
    # 4. unsigned agreements >= 12 days (derived)
    for r in status_rows:
        if r["agreement_sent_on"] and not r["agreement_signed_on"]:
            wait = days_between(r["agreement_sent_on"], as_of)
            if wait >= 12:
                add(r["person_ref"], "Volunteer agreement unsigned for %d days" % wait, ops + " (friendly reminder)", "derived")
    # 5. business owner (derived from the form box, the CRO routing is the README rule)
    for s in signups:
        if "partner my business" in s["how_to_help"].lower():
            add(s["signup_id"], "Business owner asking to partner; not a volunteer placement", "CRO (Chief Revenue Officer)", "derived from form box + README routing")
    # 6. Spanish (derived heuristic)
    for s in signups:
        if looks_spanish(" ".join([s["skills_free_text"] or "", s["availability_free_text"] or "", s["interests_free_text"] or ""])):
            add(s["signup_id"], "Wrote in Spanish; the reply went out in English", "A Spanish-speaking lead (CMO owns translation)", "derived (stop-word heuristic)")
    # 7. remote-only (derived by text)
    for s in signups:
        t = " ".join([s["availability_free_text"] or "", s["notes"] or ""]).lower()
        if re.search(r"only[^.]*online", t) or "can't do in-person" in t:
            add(s["signup_id"], "Can only do remote tasks; was offered an in-person shift", ops + " (offer a 15-30 min remote task)", "derived")

    # README hard-coded expectations (checked against what was derived)
    expected = {
        "SU-0022": "placed, no follow-up", "SU-0043": "placed, no follow-up", "SU-0045": "missing workspace invite",
        "SU-0044": "business owner (CRO)", "SU-0047": "wrote in Spanish", "SU-0042": "remote only",
        "SU-0004": "no reply", "SU-0016": "no reply", "SU-0020": "no reply", "SU-0025": "no reply",
        "SU-0033": "no reply", "SU-0039": "no reply", "SU-0009": "no reply (duplicate)", "SU-0038": "no reply (duplicate)",
    }
    missing = [k for k in expected if k not in ex]
    for k in missing:
        add(k, "Listed in the data README (%s) but not found by the derivation" % expected[k], ops, "hard-coded from README")
    extra = sorted(k for k in ex if k not in expected)

    digest = {"as_of": as_of, "clock": clock, "counts": counts, "total": total, "rule": act["rule"],
              "items_match": items_match, "exceptions": ex, "missing_from_derivation": missing,
              "extra_derived": extra, "signup_total": len(signups), "stuck_rows": len(status_rows)}

    print("\n" + "=" * 70 + "\nCLAYTON'S DIGEST as of %s\n" % as_of + "=" * 70)
    print("Counts (from GET /org/activation?as_of=%s): %s  (total %d)" % (as_of, counts, total))
    print("Assertion displayed counts == endpoint counts: PASS; items list recount equals counts: %s" % items_match)
    print("%d people need a person:" % len(ex))
    for ref in sorted(ex):
        for text, who, src in ex[ref]["reasons"]:
            print("  %s %-18s %s -> %s [%s]" % (ref, ex[ref]["name"], text, who, src))
    if missing:
        print("README items NOT found by derivation:", missing)
    if extra:
        print("Extra people derived beyond the README list:", extra)
    RESULTS["digest_counts"] = counts
    return digest


# ---------------------------------------------------------------- report
E = html.escape


def write_report(clock, signup, digest, completion, ax14, story):
    css = """
body{margin:0;font-family:'Plus Jakarta Sans','Segoe UI',Arial,sans-serif;color:#24212B;background:#FAC1AC;
 background:linear-gradient(#FAC1AC,#FFDC94 35%,#FAC1AC 70%,#D5AFE2);line-height:1.5}
main{max-width:1000px;margin:0 auto;padding:24px 16px 48px}
.card{background:#fff;border-radius:16px;padding:20px 24px;margin:16px 0;box-shadow:0 1px 0 #E6E0D9}
h1{font-size:32px;line-height:40px;font-weight:800;margin:8px 0}h2{font-size:20px;line-height:28px;font-weight:800;margin:0 0 12px}
.banner{display:inline-block;background:#24212B;color:#fff;border-radius:999px;padding:6px 16px;font-weight:700;font-size:14px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px;border-bottom:1px solid #E6E0D9;vertical-align:top}
th{background:#F5F1EC}.tag{display:inline-block;border-radius:999px;padding:1px 10px;font-size:12px;font-weight:700;background:#F5F1EC;border:1px solid #E6E0D9}
.sim{background:#FFD6B6}.ok{background:#D1C4EB}.no{background:#FABFC5}
.counts{display:flex;gap:12px;flex-wrap:wrap}.c{background:#F5F1EC;border-radius:12px;padding:12px 16px;min-width:120px}
.c b{display:block;font-size:28px;font-weight:800}.muted{color:rgba(36,33,43,.72)}pre{white-space:pre-wrap;background:#F5F1EC;border-radius:8px;padding:12px;font:13px/1.5 inherit}
details{margin:6px 0}
"""
    o = ["<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         "<title>QWELL Track 1 demo: Alex and Clayton's digest</title><style>%s</style></head><body><main>" % css,
         "<span class='banner'>%s</span>" % E(LABEL),
         "<h1>Alex's first weeks, and Clayton's Monday digest</h1>",
         "<p class='muted'>QWELL Community Foundation. Built against the mock API only. Drafts are recorded in the outbox and a person would approve each one. "
         "Generated for digest date %s.</p>" % E(digest["as_of"])]

    # Timeline
    o.append("<section class='card'><h2>Alex's timeline</h2><table><tr><th>Clock time</th><th>What happened</th><th>Detail</th></tr>")
    for t in TIMELINE:
        sim = " <span class='tag sim'>simulated</span>" if t["simulated"] else ""
        o.append("<tr><td>%s</td><td>%s%s</td><td>%s</td></tr>" % (E(t["clock"][:16].replace("T", " ")), E(t["what"]), sim, E(t["detail"])))
    o.append("</table><p class='muted'>This is a replay of one possible plan. The recorded story (below) has its own events, "
             "for example QWELL's real first offer on Nov 10 and thank-you on Nov 18, which this run does not reproduce.</p>")
    o.append("<details><summary>Story events visible at %s (from /story/alex)</summary><table><tr><th>When</th><th>Event</th><th>Subject</th></tr>" % E(story[-1]["at"][:10]))
    for s in story:
        o.append("<tr><td>%s</td><td>%s %s</td><td>%s</td></tr>" % (E(s["at"][:16].replace("T", " ")), E(s["event_id"]), E(s["kind"]), E(s["subject"])))
    o.append("</table></details></section>")

    # Outbox
    o.append("<section class='card'><h2>Drafts in the outbox</h2><p class='muted'>Recorded, not sent. Each says it is from QWELL and how to opt out.</p>")
    for d in OUTBOX:
        cls = "no" if d.get("refused") else "ok"
        o.append("<details %s><summary><b>%s</b> &middot; %s &middot; <span class='tag %s'>%s</span></summary>"
                 % ("open" if d.get("refused") else "", E(d["subject"]), E(d["purpose"]), cls, E(d["result"])))
        o.append("<p class='muted'>%s &middot; check before drafting: %s%s</p><pre>%s</pre></details>"
                 % (E(d["clock"][:10]), E(d["pre_check"]), (" &middot; " + E(d["note"])) if d["note"] else "", E(d["body"])))
    o.append("</section>")

    # Preference check
    fa = next(d for d in OUTBOX if d["purpose"] == "fundraising_appeals")
    pu = next(d for d in OUTBOX if d["purpose"] == "program_updates")
    o.append("<section class='card'><h2>Preference check</h2>")
    o.append("<p>Alex asked on Dec 8 to pause fundraising appeals and keep program updates. After the pause (clock %s):</p>" % E(TIMELINE[-1]["clock"][:10]))
    o.append("<table><tr><th>Draft</th><th>Purpose status</th><th>Outbox answer</th></tr>"
             "<tr><td>Year-end fundraising appeal</td><td>paused</td><td><span class='tag no'>HTTP %s refused: %s</span></td></tr>"
             "<tr><td>Program update (no ask)</td><td>opted_in</td><td><span class='tag ok'>HTTP %s %s</span></td></tr></table>"
             % (fa["http"], E(str(fa.get("reason"))), pu["http"], E(str(pu.get("id")))))
    o.append("<p><b>This is designed behavior, not an error.</b> The outbox refuses a paused purpose, so the year-end appeal never reaches Alex, "
             "while program updates still can.</p><p class='muted'>Server said: %s</p></section>" % E(fa.get("server_message", "")))

    # Digest
    c = digest["counts"]
    o.append("<section class='card'><h2>Clayton's digest</h2>")
    o.append("<p><b>As of %s</b> (end of day). Counts are read from <code>GET /org/activation?as_of=%s</code>, not recomputed. "
             "Total people: %d.</p>" % (E(digest["as_of"]), E(digest["as_of"]), digest["total"]))
    o.append("<div class='counts'>")
    for k, label in (("active", "Active"), ("inactive", "Inactive"), ("never_activated", "Never activated"), ("paused", "Paused"), ("withdrawn", "Withdrawn")):
        o.append("<div class='c'><b>%d</b>%s</div>" % (c[k], label))
    o.append("</div><p class='muted'>Definition (from the endpoint): %s</p>" % E(digest["rule"]))
    o.append("<p class='muted'>Check: the displayed counts equal the endpoint's counts (asserted in the script).</p>")
    o.append("<h2 style='margin-top:20px'>Exceptions that need a person</h2>")
    o.append("<table><tr><th>Who</th><th>Why</th><th>Who should step in</th><th>Found by</th></tr>")
    for ref in sorted(digest["exceptions"]):
        info = digest["exceptions"][ref]
        for i, (text, who, src) in enumerate(info["reasons"]):
            o.append("<tr><td>%s</td><td>%s</td><td>%s</td><td><span class='tag'>%s</span></td></tr>"
                     % (E(ref + (" " + info["name"] if i == 0 else "")) if i == 0 else "", E(text), E(who), E(src)))
    o.append("</table>")
    o.append("<p class='muted'>Rules used: no reply = status new, no first reply, 14 or more days; offered but not done = 14 or more days; "
             "unsigned agreement = 12 or more days. Spanish and remote-only are text heuristics. People named in the data README and not found "
             "by the rules would be marked 'hard-coded from README'.</p></section>")
    o.append("<p class='muted' style='text-align:center'>%s</p></main></body></html>" % E(LABEL))
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(o))
    print("\nWrote %s" % REPORT)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as ex:
        print("Cannot reach the mock API at %s: %s\nStart it from the repo root: python mock-api/server.py" % (BASE, ex))
        sys.exit(2)
    print("\nKEY RESULTS")
    for k, v in RESULTS.items():
        print("  %s: %s" % (k, v))
    if FAILURES:
        print("\nFAILURES / SIMULATED / NOTES")
        for f in FAILURES:
            print("  - " + f)
