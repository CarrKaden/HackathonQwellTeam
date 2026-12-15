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

from fastapi import FastAPI, Form, HTTPException, Request, Response
from pydantic import BaseModel

import db
from pipeline import Inbound, Sender, handle


@asynccontextmanager
async def lifespan(app):
    db.migrate()
    yield


app = FastAPI(title="QWELL Ops central API", version="0.1", lifespan=lifespan)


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
        return handle(c, ev)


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
                            WHERE q.status=%s ORDER BY (q.priority='urgent') DESC, q.id""", (status,)).fetchall()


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
