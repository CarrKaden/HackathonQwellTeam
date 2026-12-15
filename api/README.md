# QWELL Ops central API

One Postgres database, one central endpoint, many entry points.

```
 website form ─┐
 SMS (Twilio) ─┤                         ┌─ crisis screen (always first → person, no auto-reply)
 gift notice  ─┼─► POST /v1/inbound ──►  ├─ STOP → opt out every purpose
 email        ─┘   (one Inbound shape)   ├─ identify person (email/phone, case-insensitive)
                                         └─ route: signup | gift | message → Postgres + review queue
```

Adding an entry point means writing one small adapter that builds an `Inbound`
(`channel`, `sender`, `body`, `fields`) and calls the core. Nothing else changes.

## Run

```bash
brew install postgresql@16 && brew services start postgresql@16
createdb qwell_ops
python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
DATABASE_URL=postgresql:///qwell_ops .venv/bin/uvicorn main:app --app-dir api --port 8900
```

UI: http://127.0.0.1:8900 (signup form, simulated SMS phone, gift notice, ops dashboard).

Tables are created on start (`api/schema.sql`). Interactive docs: http://127.0.0.1:8900/docs

## What we collect from a volunteer

| Field | Why |
| --- | --- |
| first name (last name optional), pronouns (optional) | A personal welcome, without guessing |
| email and/or phone | How to reply; also how we spot the same person twice |
| preferred contact (email or text), language | Reply the way and in the language they used |
| how they want to help, skills, interests | Match a first task that fits |
| availability, in their words → minutes per week | Size the task; re-plan when it changes |
| remote only, access needs | Never offer a shift they can't reach |
| OK to contact for (per purpose) | Consent per purpose: volunteer asks, program updates, event invites, fundraising appeals |
| zip | Nearby in-person openings only |

We don't ask for anything else: no birthday, address, gender or orientation.

## Safety

- Crisis language goes to the review queue as `urgent` with the crisis resources, and gets no automated reply.
- The Twilio adapter returns empty TwiML. It never sends a text. Replies are drafts a person approves.
- `STOP` on any channel opts the person out of every purpose.
