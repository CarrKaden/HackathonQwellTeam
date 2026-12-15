"""QWELL Ops central API.

    POST /v1/inbound            the central endpoint: every entry point lands here
    POST /entry/web/signup      entry point: website volunteer form
    POST /entry/sms/twilio      entry point: Twilio SMS webhook (dry run, never sends)
    POST /entry/gift-notice     entry point: pasted or forwarded gift notice
    GET  /v1/people/{ref}       one person: contacts, consents, signups, messages
    GET  /v1/review-queue       what needs a person, urgent first
    POST /v1/review-queue/{id}/resolve
    GET  /health

Run: DATABASE_URL=postgresql:///qwell_ops .venv/bin/uvicorn main:app --app-dir api --port 8900
"""
from contextlib import asynccontextmanager
from typing import List, Optional

from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
from pipeline import Inbound, Sender, handle


@asynccontextmanager
async def lifespan(app):
    db.migrate()
    yield


app = FastAPI(title="QWELL Ops central API", version="0.1", lifespan=lifespan)


STATIC = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def ui():
    return FileResponse(STATIC / "index.html")


@app.get("/logo", include_in_schema=False)
def logo():
    return FileResponse(Path(__file__).parent.parent / "brand" / "qwell-logo.png")


@app.get("/v1/people")
def people():
    with db.conn() as c:
        return c.execute("""
          SELECT p.person_ref, p.first_name, p.last_name, p.pronouns, p.preferred_contact,
                 (SELECT string_agg(value_raw, ', ') FROM contact_points WHERE person_id=p.id) AS contacts,
                 (SELECT json_object_agg(purpose, status) FROM consents WHERE person_id=p.id) AS consents,
                 (SELECT minutes_per_week FROM signups WHERE person_id=p.id ORDER BY id DESC LIMIT 1) AS minutes_per_week,
                 (SELECT skills FROM signups WHERE person_id=p.id AND skills IS NOT NULL ORDER BY id DESC LIMIT 1) AS skills,
                 (SELECT count(*) FROM inbound_events WHERE person_id=p.id) AS events
          FROM people p ORDER BY p.id DESC""").fetchall()


class Approver(BaseModel):
    resolved_by: str


@app.post("/v1/gifts/{gid}/approve")
def approve_gift(gid: int, r: Approver):
    with db.conn() as c:
        g = c.execute("SELECT * FROM gifts WHERE id=%s", (gid,)).fetchone()
        if not g:
            raise HTTPException(404, "No such gift")
        if g["status"] != "pending":
            raise HTTPException(409, f"Gift is {g['status']}; only pending gifts can be approved.")
        c.execute("UPDATE gifts SET status='approved', approved_by=%s WHERE id=%s", (r.resolved_by, gid))
        db.audit(c, r.resolved_by, "gift_approved", gift_id=gid)
        return {"ok": True}


@app.post("/v1/reset", include_in_schema=False)
def reset(request: Request):
    # Visitors through the public Cloudflare tunnel can't wipe the demo; only this laptop can.
    if request.headers.get("cf-connecting-ip"):
        raise HTTPException(403, "Reset is only available on the presenter's laptop.")
    with db.conn() as c:
        c.execute("TRUNCATE completions, audit_log, review_queue, messages, gifts, inbound_events, signups, consents, contact_points, people RESTART IDENTITY CASCADE")
    try:
        mock("POST", "/outbox/reset", {})
    except HTTPException:
        pass
    return {"ok": True}


@app.get("/health")
def health():
    with db.conn() as c:
        c.execute("SELECT 1")
    return {"ok": True, "database": "postgres"}


# ---- The central endpoint ------------------------------------------------

@app.post("/v1/inbound")
def inbound(ev: Inbound):
    with db.conn() as c:
        return handle(c, ev)


# ---- Entry points: thin adapters that build an Inbound and call the core ---

class WebSignup(BaseModel):
    first_name: str
    last_name: Optional[str] = None
    pronouns: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    zip: Optional[str] = None
    how_to_help: List[str] = []
    skills: Optional[str] = None
    availability: Optional[str] = None
    interests: Optional[str] = None
    remote_only: bool = False
    access_needs: Optional[str] = None
    language: Optional[str] = "en"
    preferred_contact: Optional[str] = "email"
    ok_to_contact_for: List[str] = ["volunteer_asks", "program_updates"]
    notes: Optional[str] = None


@app.post("/entry/web/signup")
def web_signup(s: WebSignup):
    if not (s.email or s.phone):
        raise HTTPException(400, "Give an email or a phone number so we can reply.")
    fields = s.model_dump(exclude={"first_name", "last_name", "email", "phone"})
    ev = Inbound(channel="web", kind="signup", fields=fields,
                 sender=Sender(first_name=s.first_name, last_name=s.last_name, email=s.email, phone=s.phone))
    with db.conn() as c:
        r = handle(c, ev)
        ref = c.execute("SELECT person_ref FROM people WHERE id=%s", (r.get("person_id"),)).fetchone() if r.get("person_id") else None
    if r.get("handled_as") == "signup_recorded" and ref:
        r["welcome"] = auto_welcome(ref["person_ref"])
    return r


@app.post("/entry/sms/twilio")
def twilio_sms(From: str = Form(...), Body: str = Form(""), MessageSid: str = Form("")):
    """Accepts Twilio's inbound webhook format. Replies with empty TwiML: no text is
    sent from here. Replies are drafted, approved by a person, then sent."""
    ev = Inbound(channel="sms", sender=Sender(phone=From), body=Body, fields={"message_sid": MessageSid})
    with db.conn() as c:
        handle(c, ev)
    return Response('<?xml version="1.0" encoding="UTF-8"?><Response></Response>', media_type="application/xml")


class GiftNotice(BaseModel):
    text: str


@app.post("/entry/gift-notice")
def gift_notice(g: GiftNotice):
    with db.conn() as c:
        return handle(c, Inbound(channel="gift_notice", kind="gift", body=g.text))


# ---- Read side -----------------------------------------------------------

@app.get("/v1/people/{ref}")
def person(ref: str):
    with db.conn() as c:
        p = c.execute("SELECT * FROM people WHERE person_ref=%s", (ref,)).fetchone()
        if not p:
            raise HTTPException(404, "No such person")
        pid = p["id"]
        return {
            "person": p,
            "contacts": c.execute("SELECT kind, value_raw FROM contact_points WHERE person_id=%s", (pid,)).fetchall(),
            "consents": c.execute("SELECT purpose, status, until, source FROM consents WHERE person_id=%s", (pid,)).fetchall(),
            "signups": c.execute("SELECT * FROM signups WHERE person_id=%s ORDER BY id", (pid,)).fetchall(),
            "messages": c.execute("SELECT * FROM messages WHERE person_id=%s ORDER BY id", (pid,)).fetchall(),
            "events": c.execute("SELECT id, channel, kind, handled_as, body, received_at FROM inbound_events WHERE person_id=%s ORDER BY id", (pid,)).fetchall(),
        }


@app.get("/v1/review-queue")
def review_queue(status: str = "open"):
    with db.conn() as c:
        return c.execute("""SELECT q.*, p.person_ref FROM review_queue q LEFT JOIN people p ON p.id=q.person_id
                            WHERE q.status=%s ORDER BY (q.priority='urgent') DESC,
                            array_position(ARRAY['crisis','no_reply_yet','duplicate','access_needs','needs_person','route_to_cro'], q.kind), q.id""", (status,)).fetchall()


class Resolve(BaseModel):
    resolved_by: str


@app.post("/v1/review-queue/{qid}/resolve")
def resolve(qid: int, r: Resolve):
    with db.conn() as c:
        row = c.execute("UPDATE review_queue SET status='resolved', resolved_by=%s WHERE id=%s RETURNING *",
                        (r.resolved_by, qid)).fetchone()
        if not row:
            raise HTTPException(404, "No such item")
        db.audit(c, r.resolved_by, "resolved", queue_id=qid)
        return row


@app.get("/v1/gifts")
def gifts():
    with db.conn() as c:
        rows = c.execute("SELECT * FROM gifts ORDER BY id").fetchall()
        total = c.execute("SELECT COALESCE(sum(amount),0) AS t FROM gifts WHERE status='approved'").fetchone()["t"]
        return {"gifts": rows, "approved_total": str(total)}


# ---- Matching, drafts and the director's digest --------------------------

import json as _json
import os as _os
import re as _re
import urllib.error
import urllib.request

MOCK = _os.environ.get("MOCK_API", "http://127.0.0.1:8787")
OPT_OUT_LINE = "Reply STOP to stop these messages, or tell us which ones you'd like to keep."


def mock(method, path, body=None):
    req = urllib.request.Request(MOCK + path, method=method,
                                 data=_json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, _json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, _json.loads(e.read() or b"{}")
    except urllib.error.URLError:
        raise HTTPException(503, "Mock API isn't running. Start: python mock-api/server.py")


def latest_signup(c, pid):
    return c.execute("SELECT * FROM signups WHERE person_id=%s ORDER BY id DESC LIMIT 1", (pid,)).fetchone()


def person_or_404(c, ref):
    p = c.execute("SELECT * FROM people WHERE person_ref=%s", (ref,)).fetchone()
    if not p:
        raise HTTPException(404, "No such person")
    return p


@app.get("/v1/people/{ref}/matches")
def matches(ref: str):
    with db.conn() as c:
        p = person_or_404(c, ref)
        s = latest_signup(c, p["id"]) or {}
    _, opps = mock("GET", "/org/opportunities?status=open")
    words = set(_re.findall(r"[a-z]+", ((s.get("skills") or "") + " " + (s.get("interests") or "")).lower()))
    stems = {w[:5] for w in words if len(w) > 3}
    mins = s.get("minutes_per_week")
    need_remote = bool(s.get("remote_only")) or bool(s.get("access_needs"))
    with db.conn() as c:
        done = {r["opp_id"] for r in c.execute("SELECT opp_id FROM completions c JOIN people p ON p.id=c.person_id WHERE p.person_ref=%s", (ref,)).fetchall()}
        offered = {(r["note"] or "").split(":")[0] for r in c.execute(
            "SELECT note FROM messages m JOIN people p ON p.id=m.person_id WHERE p.person_ref=%s AND m.status IN ('draft','recorded')", (ref,)).fetchall()}
    out = []
    for o in opps:
        if o.get("status") != "open" or o["opp_id"] in done:
            continue
        reasons, score = [], 0
        hit = [k for k in o["skills"].split(";") if k[:5] in stems]
        if hit:
            score += 3 * len(hit)
            reasons.append("uses your " + " and ".join(hit) + " skills")
        if mins:
            if o["minutes_needed"] <= mins:
                score += 2
                reasons.append(f"takes about {o['minutes_needed']} minutes, inside your {mins} a week")
            else:
                score -= 3
                reasons.append(f"but needs {o['minutes_needed']} minutes, more than your {mins} a week")
        if need_remote and not o["remote_ok"]:
            continue
        if o["remote_ok"]:
            score += 1
            reasons.append("you can do it from home")
        out.append({**o, "score": score, "reason": ", ".join(reasons) or "an open task"})
    out.sort(key=lambda x: -x["score"])
    fits = [m for m in out if not mins or m["minutes_needed"] <= mins]
    note = None if fits else f"No open task fits {mins} minutes a week yet. Offer a smaller piece, or check back when new openings post."
    return {"person": ref, "note": note, "minutes_per_week": mins, "remote_only": need_remote, "matches": out[:3]}


class Offer(BaseModel):
    opp_id: str


@app.post("/v1/people/{ref}/offer")
def offer(ref: str, o: Offer):
    m = next((x for x in matches(ref)["matches"] if x["opp_id"] == o.opp_id), None)
    if not m:
        raise HTTPException(404, "That opening isn't a current match")
    with db.conn() as c:
        p = person_or_404(c, ref)
        cons = c.execute("SELECT status FROM consents WHERE person_id=%s AND purpose='volunteer_asks'", (p["id"],)).fetchone()
        if not cons or cons["status"] != "opted_in":
            raise HTTPException(409, f"{p['first_name']} hasn't agreed to volunteer asks ({cons['status'] if cons else 'no consent'}). No draft made.")
        sms = p["preferred_contact"] == "text"
        to = c.execute("SELECT value_raw FROM contact_points WHERE person_id=%s AND kind=%s",
                       (p["id"], "phone" if sms else "email")).fetchone() or \
            c.execute("SELECT value_raw FROM contact_points WHERE person_id=%s", (p["id"],)).fetchone()
        body = (f"Hi {p['first_name']}, thank you for offering to help QWELL. {m['voice_cue']} "
                f"We picked it because it {m['reason']}. Reply yes and it's yours, or tell us what would suit you better.\n\n"
                f"From the QWELL Community Foundation team. {OPT_OUT_LINE}")
        mid = c.execute("""INSERT INTO messages (person_id, channel, purpose, to_addr, subject, body, note)
                           VALUES (%s,%s,'volunteer_asks',%s,%s,%s,%s) RETURNING id""",
                        (p["id"], "sms" if sms else "email", to["value_raw"],
                         None if sms else f"A first task for you: {m['title']}", body,
                         f"{m['opp_id']}: {m['reason']}")).fetchone()["id"]
        db.audit(c, "agent", "draft_offer", message_id=mid, opp=m["opp_id"])
        return {"message_id": mid, "body": body}


@app.get("/v1/messages")
def messages(status: str = "draft"):
    with db.conn() as c:
        return c.execute("""SELECT m.*, p.person_ref, p.first_name FROM messages m JOIN people p ON p.id=m.person_id
                            WHERE m.status=%s ORDER BY m.id DESC""", (status,)).fetchall()


class Approve(BaseModel):
    approved_by: str
    body: Optional[str] = None


@app.post("/v1/messages/{mid}/approve")
def approve_message(mid: int, a: Approve):
    with db.conn() as c:
        m = c.execute("SELECT * FROM messages WHERE id=%s", (mid,)).fetchone()
        if not m or m["status"] != "draft":
            raise HTTPException(409, "Only drafts can be approved")
        body = a.body or m["body"]
        cons = c.execute("SELECT status FROM consents WHERE person_id=%s AND purpose=%s", (m["person_id"], m["purpose"])).fetchone()
        if m["purpose"] != "direct_reply" and (not cons or cons["status"] != "opted_in"):
            c.execute("UPDATE messages SET status='suppressed', approved_by=%s, note=%s WHERE id=%s",
                      (a.approved_by, f"Our consent record says {cons['status'] if cons else 'none'} for {m['purpose']}", mid))
            return {"status": "suppressed", "reason": f"{m['purpose']} is {cons['status'] if cons else 'not agreed'}"}
        payload = {"to": m["to_addr"], "channel": m["channel"], "purpose": m["purpose"], "body": body}
        if m["channel"] == "email":
            payload["subject"] = m["subject"] or "A note from QWELL"
        if m["purpose"] == "direct_reply":
            payload["related_id"] = f"EV-{m['in_reply_to'] or m['id']}"
        code, r = mock("POST", "/outbox", payload)
        status = "recorded" if code < 300 else "suppressed"
        c.execute("UPDATE messages SET status=%s, approved_by=%s, body=%s, outbox_id=%s, note=COALESCE(note,'')||%s WHERE id=%s",
                  (status, a.approved_by, body, (r.get("item") or r).get("id") if isinstance(r, dict) else None,
                   "" if code < 300 else f" | outbox refused: {r.get('error') or r}", mid))
        db.audit(c, a.approved_by, "message_" + status, message_id=mid)
        return {"status": status, "outbox": r}


@app.post("/v1/messages/{mid}/reject")
def reject_message(mid: int, a: Approve):
    with db.conn() as c:
        c.execute("UPDATE messages SET status='rejected', approved_by=%s WHERE id=%s AND status='draft'", (a.approved_by, mid))
    return {"ok": True}


@app.get("/v1/digest")
def digest():
    _, act = mock("GET", "/org/activation")
    with db.conn() as c:
        q = c.execute("SELECT kind, priority, count(*) n FROM review_queue WHERE status='open' GROUP BY 1,2").fetchall()
        drafts = c.execute("SELECT count(*) n FROM messages WHERE status='draft'").fetchone()["n"]
        sent = c.execute("SELECT count(*) n FROM messages WHERE status='recorded'").fetchone()["n"]
        supp = c.execute("SELECT count(*) n FROM messages WHERE status='suppressed'").fetchone()["n"]
        unanswered = c.execute("""SELECT count(*) n FROM signups s WHERE NOT EXISTS
                                  (SELECT 1 FROM messages m WHERE m.person_id=s.person_id AND m.status='recorded')""").fetchone()["n"]
        gifts_t = c.execute("SELECT COALESCE(sum(amount),0) t, count(*) n FROM gifts WHERE status='approved'").fetchone()
        speed = c.execute("""SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM m.created_at - s.created_at)) AS med,
                                    count(*) AS n
                             FROM signups s JOIN LATERAL (SELECT created_at FROM messages WHERE person_id=s.person_id
                               AND note LIKE 'OPP-%%' ORDER BY id LIMIT 1) m ON true""").fetchone()
    urgent = sum(r["n"] for r in q if r["priority"] == "urgent")
    return {
        "as_of": act.get("as_of"), "pipeline": act.get("counts"), "rule": act.get("rule"),
        "urgent": urgent, "needs_person": {r["kind"]: r["n"] for r in q},
        "drafts_waiting": drafts, "messages_recorded": sent, "messages_suppressed": supp,
        "signups_without_reply": unanswered,
        "gifts_approved": {"count": gifts_t["n"], "total": str(gifts_t["t"])},
        "measures": {
            "median_seconds_signup_to_welcome": round(speed["med"], 1) if speed["med"] is not None else None,
            "welcomes_measured": speed["n"],
            "baseline_days_to_first_task": 11,
            "leadership_minutes_per_10_signups_est": 10,
            "baseline_leadership_minutes_per_10_signups_est": 150,
        },
    }



def auto_welcome(ref):
    """Runs on every signup, on or off shift: a personal welcome with the best-fitting
    first task, drafted for a person to approve. Never sent automatically."""
    try:
        m = matches(ref)
    except HTTPException as e:
        return {"drafted": False, "reason": e.detail}
    fit = [x for x in m["matches"] if not m["minutes_per_week"] or x["minutes_needed"] <= m["minutes_per_week"]]
    if not fit:
        return {"drafted": False, "reason": m.get("note") or "No open task fits yet; queued for the ops lead."}
    try:
        r = offer(ref, Offer(opp_id=fit[0]["opp_id"]))
    except HTTPException as e:
        return {"drafted": False, "reason": e.detail}
    return {"drafted": True, "message_id": r["message_id"], "task": fit[0]["title"], "why": fit[0]["reason"]}


class Complete(BaseModel):
    opp_id: str
    recorded_by: str


@app.post("/v1/people/{ref}/complete")
def complete(ref: str, body: Complete):
    """A finished task: record it, thank them for exactly that, and offer a next step
    that fits their time now. That's the reason to come back."""
    _, opps = mock("GET", "/org/opportunities")
    o = next((x for x in opps if x["opp_id"] == body.opp_id), {"title": body.opp_id})
    with db.conn() as c:
        p = person_or_404(c, ref)
        c.execute("INSERT INTO completions (person_id, opp_id, title, recorded_by) VALUES (%s,%s,%s,%s)",
                  (p["id"], body.opp_id, o["title"], body.recorded_by))
        c.execute("UPDATE signups SET status='active' WHERE id=(SELECT max(id) FROM signups WHERE person_id=%s)", (p["id"],))
        db.audit(c, body.recorded_by, "task_completed", person=ref, opp=body.opp_id)
    nxt = matches(ref)
    mins = nxt["minutes_per_week"]
    fit = [x for x in nxt["matches"] if not mins or x["minutes_needed"] <= mins]
    if fit:
        step = (f"If you'd like another, here's one that fits your {mins} minutes a week: {fit[0]['title'].lower()} "
                f"({fit[0]['minutes_needed']} minutes). Just reply yes." if mins else
                f"If you'd like another, here's one: {fit[0]['title'].lower()}. Just reply yes.")
        note = f"{fit[0]['opp_id']}: next step after {body.opp_id}"
    else:
        step = (f"We know your time is tight right now ({mins} minutes a week), so no pressure. "
                f"We'll save a small task for you and check in next month." if mins else
                "We'll be in touch when the next task comes up.")
        note = f"thanks for {body.opp_id}; no fitting next task yet"
    with db.conn() as c:
        p = person_or_404(c, ref)
        cons = c.execute("SELECT status FROM consents WHERE person_id=%s AND purpose='volunteer_asks'", (p["id"],)).fetchone()
        if not cons or cons["status"] != "opted_in":
            return {"recorded": True, "drafted": False, "reason": "volunteer asks not agreed; no follow-up drafted"}
        to = c.execute("SELECT value_raw FROM contact_points WHERE person_id=%s ORDER BY (kind='email') DESC", (p["id"],)).fetchone()
        text = (f"Hi {p['first_name']}, thank you for doing \"{o['title']}\". It's done, and it helped. {step}\n\n"
                f"From the QWELL Community Foundation team. {OPT_OUT_LINE}")
        mid = c.execute("""INSERT INTO messages (person_id, channel, purpose, to_addr, subject, body, note)
                           VALUES (%s,'email','volunteer_asks',%s,%s,%s,%s) RETURNING id""",
                        (p["id"], to["value_raw"], f"Thank you, {p['first_name']}", text, note)).fetchone()["id"]
    return {"recorded": True, "drafted": True, "message_id": mid, "body": text}


@app.get("/v1/people/{ref}/open-tasks")
def open_tasks(ref: str):
    """Tasks offered and approved but not yet marked done."""
    with db.conn() as c:
        rows = c.execute("""SELECT m.note FROM messages m JOIN people p ON p.id=m.person_id
                            WHERE p.person_ref=%s AND m.status='recorded' AND m.note LIKE 'OPP-%%'""", (ref,)).fetchall()
        done = {r["opp_id"] for r in c.execute("SELECT opp_id FROM completions c JOIN people p ON p.id=c.person_id WHERE p.person_ref=%s", (ref,)).fetchall()}
    ids = []
    for r in rows:
        i = r["note"].split(":")[0]
        if i not in done and i not in ids:
            ids.append(i)
    return ids



@app.get("/v1/sms-thread")
def sms_thread(phone: str):
    """Replies a person approved for this phone, for the demo phone screen."""
    from pipeline import norm_phone
    n = norm_phone(phone)
    with db.conn() as c:
        rows = c.execute("""SELECT id, body, approved_by, outbox_id, status FROM messages
                            WHERE channel='sms' AND status='recorded' ORDER BY id""").fetchall()
        return [r for r in rows if norm_phone(c.execute("SELECT to_addr FROM messages WHERE id=%s", (r["id"],)).fetchone()["to_addr"]) == n]


# ---- Automation: run the whole signup backlog through the pipeline -------

import csv as _csv

SIGNUPS_CSV = Path(__file__).parent.parent / "data" / "org-ops" / "volunteer-journey" / "signups.csv"
SPANISH = _re.compile(r"\b(hablo|puedo|los|las|sábados|español|ayudar|gracias|quiero|tengo)\b", _re.I)
ACCESS = _re.compile(r"\b(wheelchair|step[- ]free|accessible|mobility|ramp|elevator)\b", _re.I)
REMOTE = _re.compile(r"\b(only (?:do |help )?(?:small )?(?:things )?(?:online|remote\w*)|remote(?:ly)? only|travel most weeks)\b", _re.I)


@app.post("/v1/automation/run-signups")
def run_signups():
    """Process every website signup: de-duplicate, sort, flag, honor pauses, and draft a
    personal welcome with a first task for each one that never got a reply."""
    from pipeline import Inbound as _In, Sender as _S, handle as _handle, set_consent, queue
    rows = list(_csv.DictReader(open(SIGNUPS_CSV)))
    stats = {"processed": 0, "merged_duplicates": 0, "welcomes_drafted": 0, "no_fit_queued": 0,
             "paused_or_withdrawn": 0, "stalled_flagged": 0, "flags": {}}
    to_welcome = []
    with db.conn() as c:
        for r in rows:
            text = " ".join([r["skills_free_text"], r["availability_free_text"], r["interests_free_text"], r["notes"]])
            fields = {
                "how_to_help": r["how_to_help"], "skills": r["skills_free_text"],
                "availability": r["availability_free_text"], "interests": r["interests_free_text"],
                "notes": r["notes"], "zip": r["zip"], "preferred_contact": r["preferred_contact"],
                "ok_to_contact_for": r["ok_to_contact_for"],
                "language": "es" if SPANISH.search(text) else "en",
                "access_needs": (ACCESS.search(text) and r["availability_free_text"]) or None,
                "remote_only": bool(REMOTE.search(text)),
            }
            ev = _In(channel="web", kind="signup", person_ref=None, fields=fields,
                     sender=_S(first_name=r["first_name"], last_name=r["last_name"], email=r["email"] or None, phone=r["phone"] or None))
            res = _handle(c, ev)
            pid = res["person_id"]
            c.execute("UPDATE people SET person_ref=%s WHERE id=%s AND person_ref LIKE 'P-%%'", (r["signup_id"], pid))
            stats["processed"] += 1
            stats["merged_duplicates"] += 1 if res.get("merged_with_existing") else 0
            if r["status"] in ("paused", "withdrawn"):
                set_consent(c, pid, "volunteer_asks", "paused" if r["status"] == "paused" else "opted_out",
                            f"signup status {r['status']}: {r['notes'][:80]}")
                stats["paused_or_withdrawn"] += 1
                continue
            if r["status"] == "new" and not r["first_reply_on"]:
                stats["stalled_flagged"] += 1
                queue(c, "no_reply_yet", f"{r['signup_id']} signed up {r['submitted_at'][:10]} and never heard back. Welcome drafted below.", pid)
                if not res.get("merged_with_existing"):
                    to_welcome.append(pid)
        c.execute("UPDATE people SET person_ref='SU-ALEX' WHERE id=(SELECT person_id FROM contact_points WHERE value_norm='alex.reyes@example.net')")
        for k in c.execute("SELECT kind, count(*) n FROM review_queue WHERE status='open' GROUP BY kind").fetchall():
            stats["flags"][k["kind"]] = k["n"]
        refs = [x["person_ref"] for x in c.execute("SELECT person_ref FROM people WHERE id = ANY(%s)", (to_welcome,)).fetchall()]
    for ref in refs:
        w = auto_welcome(ref)
        if w.get("drafted"):
            stats["welcomes_drafted"] += 1
        else:
            stats["no_fit_queued"] += 1
    return stats


# ---- Volunteer dashboard ("My Porchlight") and demo data -----------------
# Demo only: looks a volunteer up by email with no login. In production this sits
# behind a magic-link sign-in so people only ever see their own record.

def _me(c, email):
    from pipeline import norm_email
    r = c.execute("SELECT person_id FROM contact_points WHERE value_norm=%s", (norm_email(email),)).fetchone()
    if not r:
        raise HTTPException(404, "We couldn't find a signup with that email. Try the Front door first.")
    return c.execute("SELECT * FROM people WHERE id=%s", (r["person_id"],)).fetchone()


@app.get("/v1/me")
def me(email: str):
    with db.conn() as c:
        p = _me(c, email)
        s = latest_signup(c, p["id"]) or {}
        return {
            "first_name": p["first_name"], "pronouns": p["pronouns"], "person_ref": p["person_ref"],
            "minutes_per_week": s.get("minutes_per_week"), "skills": s.get("skills"), "status": s.get("status"),
            "consents": c.execute("SELECT purpose, status FROM consents WHERE person_id=%s ORDER BY purpose", (p["id"],)).fetchall(),
            # Only messages a person approved. Drafts are never shown to the volunteer.
            "messages": c.execute("""SELECT subject, body, created_at FROM messages WHERE person_id=%s AND status='recorded'
                                     ORDER BY id DESC""", (p["id"],)).fetchall(),
            "completed": c.execute("SELECT title, completed_at FROM completions WHERE person_id=%s ORDER BY id DESC", (p["id"],)).fetchall(),
            "waiting_on_us": c.execute("SELECT count(*) n FROM messages WHERE person_id=%s AND status='draft'", (p["id"],)).fetchone()["n"],
        }


class MyPrefs(BaseModel):
    email: str
    consents: dict = {}
    minutes_per_week: Optional[int] = None


@app.post("/v1/me")
def update_me(b: MyPrefs):
    from pipeline import set_consent, PURPOSES
    with db.conn() as c:
        p = _me(c, b.email)
        for purpose, status in b.consents.items():
            if purpose in PURPOSES and status in ("opted_in", "paused", "opted_out"):
                set_consent(c, p["id"], purpose, status, "volunteer dashboard")
        if b.minutes_per_week:
            c.execute("UPDATE signups SET minutes_per_week=%s WHERE id=(SELECT max(id) FROM signups WHERE person_id=%s)",
                      (b.minutes_per_week, p["id"]))
        db.audit(c, f"volunteer {p['person_ref']}", "self_update", consents=b.consents, minutes=b.minutes_per_week)
    return me(b.email)


FIRST = ["Jordan", "Sam", "Riley", "Avery", "Quinn", "Rowan", "Sky", "Emerson", "Jules", "Marisol", "Dev", "Kai", "Noor", "Theo", "Lupe", "Ash"]
LAST = ["Nguyen", "Garcia", "Patel", "Brooks", "Kim", "Torres", "Okafor", "Silva", "Reed", "Morales", "Chen", "Bell"]
SKILLS = ["Editing and proofreading", "Graphic design", "Spreadsheets and data entry", "Event setup and greeting people",
          "Photography", "Translation, Spanish and English", "Social media", "Phone calls and outreach"]
TIMES = ["About 15 minutes a week", "About 30 minutes a week", "About 45 minutes a week", "About 60 minutes a week"]


@app.post("/v1/demo/fake-signups")
def fake_signups(n: int = 10):
    """Fictional people arriving on the Front door, for demos. example.org addresses only."""
    import random
    out = []
    for _ in range(max(1, min(n, 25))):
        f, l = random.choice(FIRST), random.choice(LAST)
        tag = random.randint(100, 999)
        body = WebSignup(first_name=f, last_name=l, email=f"{f.lower()}.{l.lower()}{tag}@example.org",
                         skills=random.choice(SKILLS), availability=random.choice(TIMES),
                         remote_only=random.random() < 0.3, how_to_help=["Volunteer"],
                         ok_to_contact_for=["volunteer_asks", "program_updates"] + (["event_invites"] if random.random() < .5 else []))
        r = web_signup(body)
        out.append({"name": f"{f} {l}", "email": body.email, "skills": body.skills, "time": body.availability,
                    "welcome": (r.get("welcome") or {}).get("task")})
    return {"created": len(out), "people": out}
