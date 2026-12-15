"""The one pipeline every entry point goes through.

    adapter -> Inbound -> crisis screen -> identify person -> route -> store

Order matters: the crisis screen runs first, before any automation, and a
flagged message is never auto-answered. It goes to a person.
"""
import re
import sys
from pathlib import Path
from typing import Optional

from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import gifts as G  # noqa: E402  (shared local parser from the gift-log demo)

from db import audit  # noqa: E402

PURPOSES = ["fundraising_appeals", "program_updates", "volunteer_asks", "event_invites", "direct_reply"]

CRISIS_RESOURCES = (
    "988 Suicide & Crisis Lifeline (call or text 988); The Trevor Project 1-866-488-7386 "
    "or text START to 678-678; Trans Lifeline 877-565-8860; 911 in immediate danger."
)
CRISIS_PATTERNS = re.compile(
    r"\b(suicid\w*|kill (?:my)?self|end (?:it|my life)|want to die|don'?t want to (?:be here|live)|"
    r"self[- ]?harm|hurt(?:ing)? myself|no reason to live|overdos\w*|not safe at home|"
    r"being (?:abused|hurt)|kicked out|nowhere to (?:go|sleep)|unsafe)\b", re.I)
STOP_WORDS = {"stop", "stopall", "unsubscribe", "cancel", "end", "quit"}


class Sender(BaseModel):
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class Inbound(BaseModel):
    """The single normalized shape every entry point produces."""
    channel: str = Field(..., description="web | sms | email | gift_notice | platform")
    kind: Optional[str] = Field(None, description="signup | message | gift. Inferred if omitted.")
    sender: Sender = Sender()
    body: str = ""
    fields: dict = Field(default_factory=dict, description="Structured form fields, e.g. a signup")
    person_ref: Optional[str] = None


def norm_email(v):
    return v.strip().lower() if v else None


def norm_phone(v):
    if not v:
        return None
    d = re.sub(r"\D", "", v)
    return d[-10:] if len(d) >= 10 else d or None


def minutes_per_week(text):
    if not text:
        return None
    m = re.search(r"(\d+)\s*(min|minutes|mins|hour|hours|hrs|hr)\b[^.]*?\b(week|wk|month|mo)\b", text, re.I)
    if not m:
        return None
    n = int(m.group(1)) * (60 if m.group(2).lower().startswith("h") else 1)
    return n if m.group(3).lower().startswith("w") else round(n / 4.3)


def find_person(c, sender: Sender, person_ref=None):
    if person_ref:
        r = c.execute("SELECT id FROM people WHERE person_ref=%s", (person_ref,)).fetchone()
        if r:
            return r["id"]
    for v in (norm_email(sender.email), norm_phone(sender.phone)):
        if v:
            r = c.execute("SELECT person_id FROM contact_points WHERE value_norm=%s", (v,)).fetchone()
            if r:
                return r["person_id"]
    return None


def upsert_person(c, sender: Sender, person_ref=None, extra=None):
    """Find by ref, email or phone (case-insensitive); create if new. Returns (id, created)."""
    extra = extra or {}
    pid = find_person(c, sender, person_ref)
    created = pid is None
    first = sender.first_name or (sender.name.split()[0] if sender.name else None)
    last = sender.last_name or (" ".join(sender.name.split()[1:]) if sender.name and " " in sender.name else None)
    if created:
        pid = c.execute(
            """INSERT INTO people (person_ref, first_name, last_name, zip, preferred_contact, language, pronouns)
               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (person_ref, first, last, extra.get("zip"), extra.get("preferred_contact"),
             extra.get("language") or "en", extra.get("pronouns"))).fetchone()["id"]
        if not person_ref:
            c.execute("UPDATE people SET person_ref=%s WHERE id=%s", (f"P-{pid:05d}", pid))
    for kind, raw, normed in (("email", sender.email, norm_email(sender.email)),
                              ("phone", sender.phone, norm_phone(sender.phone))):
        if normed:
            c.execute("""INSERT INTO contact_points (person_id, kind, value_raw, value_norm)
                         VALUES (%s,%s,%s,%s) ON CONFLICT (value_norm) DO NOTHING""",
                      (pid, kind, raw, normed))
    return pid, created


def set_consent(c, pid, purpose, status, source, until=None):
    c.execute("""INSERT INTO consents (person_id, purpose, status, source, until) VALUES (%s,%s,%s,%s,%s)
                 ON CONFLICT (person_id, purpose) DO UPDATE
                 SET status=EXCLUDED.status, source=EXCLUDED.source, until=EXCLUDED.until, updated_at=now()""",
              (pid, purpose, status, source, until))


def queue(c, kind, summary, pid=None, event_id=None, priority="normal"):
    return c.execute("""INSERT INTO review_queue (kind, priority, person_id, event_id, summary)
                        VALUES (%s,%s,%s,%s,%s) RETURNING id""",
                     (kind, priority, pid, event_id, summary)).fetchone()["id"]


def infer_kind(ev: Inbound):
    if ev.kind:
        return ev.kind
    if ev.channel in ("gift_notice", "platform"):
        return "gift"
    if ev.fields.get("how_to_help") or ev.fields.get("skills") or ev.fields.get("availability"):
        return "signup"
    return "message"


def handle(c, ev: Inbound):
    kind = infer_kind(ev)
    text = " ".join([ev.body or ""] + [str(v) for v in ev.fields.values() if isinstance(v, str)])
    pid = find_person(c, ev.sender, ev.person_ref)
    event_id = c.execute(
        """INSERT INTO inbound_events (channel, kind, person_id, sender, body, payload)
           VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
        (ev.channel, kind, pid, Jsonb(ev.sender.model_dump()), ev.body, Jsonb(ev.fields))).fetchone()["id"]
    result = {"event_id": event_id, "kind": kind}

    # 1. Crisis screen. Always first. A person takes it from here; no automated reply.
    if CRISIS_PATTERNS.search(text):
        if pid is None and (ev.sender.email or ev.sender.phone):
            pid, _ = upsert_person(c, ev.sender, ev.person_ref)
        qid = queue(c, "crisis", f"Possible crisis on {ev.channel}. Hand to a person now. Resources: {CRISIS_RESOURCES}",
                    pid, event_id, "urgent")
        c.execute("UPDATE inbound_events SET kind='crisis', handled_as='human_handoff', person_id=%s WHERE id=%s",
                  (pid, event_id))
        audit(c, "pipeline", "crisis_handoff", event_id=event_id, queue_id=qid)
        return {**result, "kind": "crisis", "handled_as": "human_handoff", "review_id": qid,
                "auto_reply": None, "note": "No automated reply. A person on the team responds."}

    # 2. STOP on any channel opts the person out of everything except direct replies.
    if (ev.body or "").strip().lower() in STOP_WORDS:
        if pid:
            for p in PURPOSES[:-1]:
                set_consent(c, pid, p, "opted_out", f"{ev.channel} STOP, event {event_id}")
        c.execute("UPDATE inbound_events SET kind='opt_out', handled_as='opted_out' WHERE id=%s", (event_id,))
        audit(c, "pipeline", "opt_out", event_id=event_id, person_id=pid)
        return {**result, "kind": "opt_out", "handled_as": "opted_out", "person_id": pid}

    if kind == "signup":
        result.update(handle_signup(c, ev, event_id))
    elif kind == "gift":
        result.update(handle_gift(c, ev, event_id))
    else:
        if pid is None:
            pid, _ = upsert_person(c, ev.sender, ev.person_ref)
        changes = apply_updates(c, pid, ev.body, event_id)
        qid = queue(c, "needs_person", f"New {ev.channel} message: {ev.body[:140]}"
                    + (f" | Updated: {'; '.join(changes)}" if changes else ""), pid, event_id)
        result.update(handled_as="queued_for_reply", person_id=pid, review_id=qid, updates=changes)
        if ev.channel == "sms" and ev.sender.phone:
            result["reply_draft_id"] = draft_sms_reply(c, pid, ev.sender.phone, changes, event_id)
    c.execute("UPDATE inbound_events SET handled_as=%s, person_id=COALESCE(person_id,%s) WHERE id=%s",
              (result.get("handled_as"), result.get("person_id"), event_id))
    return result


def handle_signup(c, ev: Inbound, event_id):
    f = ev.fields
    existed = find_person(c, ev.sender, ev.person_ref) is not None
    pid, created = upsert_person(c, ev.sender, ev.person_ref, f)
    help_ = f.get("how_to_help") or []
    if isinstance(help_, str):
        help_ = [h.strip() for h in re.split(r"[;,]", help_) if h.strip()]
    avail = f.get("availability") or ""
    access = f.get("access_needs") or ""
    remote_only = bool(f.get("remote_only")) or bool(re.search(r"\bremote(ly)? only|only (?:work )?remote", text_of(f), re.I))
    sid = c.execute(
        """INSERT INTO signups (person_id, channel, how_to_help, skills, availability_text, minutes_per_week,
                                interests, remote_only, access_needs, notes)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (pid, ev.channel, help_, f.get("skills"), avail, minutes_per_week(avail), f.get("interests"),
         remote_only, access or None, f.get("notes"))).fetchone()["id"]
    ok_for = f.get("ok_to_contact_for") or ["volunteer_asks", "program_updates"]
    if isinstance(ok_for, str):
        ok_for = [p for p in re.split(r"[;,]", ok_for) if p]
    for p in PURPOSES[:-1]:
        if p in ok_for:
            set_consent(c, pid, p, "opted_in", f"{ev.channel} signup {sid}")
    flags = []
    if existed:
        flags.append(queue(c, "duplicate", f"Signup {sid} matches an existing person (same email or phone). Merged.", pid, event_id))
    if access:
        flags.append(queue(c, "access_needs", f"Signup {sid} needs: {access}. Match only to fitting openings.", pid, event_id))
    if re.search(r"\b(my (?:business|shop|company|store|restaurant)|i own|owner of)\b", text_of(f), re.I):
        flags.append(queue(c, "route_to_cro", f"Signup {sid} mentions a business. Route to the CRO as a partner lead.", pid, event_id))
    if f.get("language") and f["language"].lower() not in ("en", "english"):
        flags.append(queue(c, "needs_person", f"Signup {sid} wrote in {f['language']}. Reply in the same language.", pid, event_id))
    audit(c, "pipeline", "signup", signup_id=sid, person_id=pid, merged=existed)
    return {"handled_as": "signup_recorded", "person_id": pid, "signup_id": sid,
            "merged_with_existing": existed, "review_ids": flags}


def handle_gift(c, ev: Inbound, event_id):
    p = G.parse_notice(ev.body)
    f = p["fields"]
    ref = f["reference"] or None
    dup = None
    if ref:
        dup = c.execute("SELECT id FROM gifts WHERE upper(reference)=%s AND status IN ('pending','approved') LIMIT 1",
                        (ref.upper(),)).fetchone()
    if not dup and f["date"] and f["donor"] and f["amount"]:
        dup = c.execute("""SELECT id FROM gifts WHERE gift_date=%s AND lower(donor_label)=%s AND amount=%s
                           AND status IN ('pending','approved') LIMIT 1""",
                        (f["date"], f["donor"].lower(), f["amount"])).fetchone()
    gid = c.execute(
        """INSERT INTO gifts (donor_label, gift_date, amount, frequency, purpose, reference, source_text, status, duplicate_of)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (f["donor"] or None, f["date"] or None, f["amount"] or None, f["frequency"], f["purpose"] or None,
         ref, ev.body, "duplicate" if dup else "pending", dup["id"] if dup else None)).fetchone()["id"]
    rid = None
    if dup:
        rid = queue(c, "duplicate", f"Gift {gid} repeats gift {dup['id']} (ref {ref}). Left out of totals.", None, event_id)
    audit(c, "pipeline", "gift", gift_id=gid, duplicate_of=dup["id"] if dup else None)
    return {"handled_as": "gift_duplicate" if dup else "gift_pending_review", "gift_id": gid,
            "fields": f, "missing": p["missing"], "duplicate_of": dup["id"] if dup else None, "review_id": rid}


def text_of(f):
    return " ".join(str(v) for v in f.values() if isinstance(v, str))


def apply_updates(c, pid, body, event_id):
    """Remember what a person tells us in their own words: less time, or pause a purpose."""
    changes = []
    mins = minutes_per_week(body)
    if mins:
        r = c.execute("SELECT id, minutes_per_week FROM signups WHERE person_id=%s ORDER BY id DESC LIMIT 1", (pid,)).fetchone()
        if r and r["minutes_per_week"] != mins:
            c.execute("UPDATE signups SET minutes_per_week=%s, availability_text=%s WHERE id=%s", (mins, body[:200], r["id"]))
            changes.append(f"availability {r['minutes_per_week']} -> {mins} min/week; re-match tasks")
    if re.search(r"\b(pause|stop|no more|fewer)\b[^.]*\b(fundrais\w*|donation|appeal|asks? for money)", body, re.I):
        set_consent(c, pid, "fundraising_appeals", "paused", f"message, event {event_id}")
        changes.append("fundraising appeals paused (program updates unchanged)")
    if changes:
        audit(c, "pipeline", "preferences_updated", person_id=pid, changes=changes)
    return changes


def draft_sms_reply(c, pid, phone, changes, event_id):
    """Draft a text back. A person approves it before it's recorded; nothing is sent."""
    p = c.execute("SELECT first_name FROM people WHERE id=%s", (pid,)).fetchone()
    has_signup = c.execute("SELECT 1 FROM signups WHERE person_id=%s", (pid,)).fetchone()
    name = (p or {}).get("first_name")
    hi = f"Hi {name}," if name else "Hi,"
    if changes:
        bits = []
        for ch in changes:
            if ch.startswith("availability"):
                bits.append("we'll keep tasks to " + ch.split("-> ")[1].split(";")[0])
            elif ch.startswith("fundraising"):
                bits.append("we've paused fundraising messages and you'll still get program updates")
        body = f"{hi} thanks for letting us know. Done: {' and '.join(bits)}. No need to reply."
    elif not has_signup:
        body = (f"{hi} thanks for texting QWELL! Want to help out? Reply with your first name, "
                f"what you're good at, and about how much time you have each week, and we'll find a task that fits.")
    else:
        body = f"{hi} thanks for your message. A person on the QWELL team will get back to you soon."
    body += " - QWELL. Reply STOP to opt out."
    return c.execute("""INSERT INTO messages (person_id, in_reply_to, channel, purpose, to_addr, body, note)
                        VALUES (%s,%s,'sms','direct_reply',%s,%s,'SMS reply to an incoming text') RETURNING id""",
                     (pid, event_id, phone, body)).fetchone()["id"]
