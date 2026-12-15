# Submission: Porchlight, by QWELL

*We leave the light on for everyone who offers to help.*

## 1. Team and track

- Team name: HackathonQwellTeam
- Team members: CarrKaden
- Track: Modern Organization Operations
- How far we got: the minimum demo (gift log) works end to end. From the full brief, we built the central intake API on Postgres: web, SMS (Twilio-format) and gift-notice entry points, person de-duplication, consent per purpose, a crisis screen and a review queue. Also built: first-task matching with a stated reason, re-matching when Alex's time drops, per-purpose pause from a text in Alex's own words, approved drafts recorded in the mock outbox (suppressed when consent is missing), and Clayton's digest with counts from GET /org/activation.
- The QWELL user named in the brief: the General Operations Lead, with the Executive Director reading the review queue.

**Summary.** **Porchlight** is an always-on welcome desk for volunteer-run organizations, built first for QWELL. The goal is to unblock QWELL's volunteer pipeline: every person who offers to help gets a personal welcome, a first task that fits and a reason to come back, even when the operations lead is off shift. On every signup the agent drafts a welcome with a matched first task and the reason it fits. When a task is done, it drafts a thank-you and a next step sized to the person's current time. A person approves every message. QWELL Ops gives the operations lead one place where every offer to help and every gift notice lands, whatever channel it came through. A pasted gift notice becomes a checked, approved finance record with a thank-you draft, and a repeat of the same notice is caught before it can double-count. Website signups and texts flow through one pipeline. That pipeline spots the same person twice, records what they agreed to be contacted about, honors STOP, and puts anything that needs a person (a possible crisis, a duplicate, access needs, a business owner who belongs with the CRO) in one review queue, urgent items first.

## 2. The demo judges see by 8:00

- Starting point: a clean start (`POST /api/reset` on the gift log, a fresh `qwell_ops` database). Pack data: the minimum-demo notice and Alex's profile (`data/story/`).
- Steps in the demo (UI at http://127.0.0.1:8900, four tabs: Volunteer signup, Text QWELL, Gift notice, Ops dashboard):
  1. **Gift log** (http://127.0.0.1:8800): paste "Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017." The page fills in date, donor, amount, purpose and reference, each highlighted in the source beside it.
  2. Enter the approver's name and approve. A thank-you draft in QWELL's voice keeps the stated purpose. Download the CSV.
  3. Paste the same notice again. It's flagged ("Same gift reference DEMO-017 as G-0001") and can't be approved. The export still totals $250, with one thank-you.
  4. **Central API** (http://127.0.0.1:8900/docs): Alex signs up on the web form (editing, about 40 minutes a week). A second signup with different capital letters in the email merges into the same person and is flagged. Alex's availability is now recorded as 15 minutes a week.
  5. A text arrives through the Twilio webhook. It's queued for a reply, and no text is sent.
  6. A text with crisis language goes to the top of the review queue as urgent, with the crisis resources, and gets no automated reply.
  7. A text saying STOP opts that person out of every purpose.
  8. Ops dashboard → People → **Match a task** for Alex: "Proofread the December newsletter" because it "uses your editing skills, takes about 30 minutes, inside your 40 a week, you can do it from home". Draft the offer, edit it, approve: it's recorded in the mock outbox (`recorded_not_sent`).
  9. Text QWELL → "Alex: less time + pause fundraising". Alex's time drops 40 → 15 minutes a week, fundraising appeals are paused, and program updates stay on. Match again: the 30-minute tasks are now marked "more than your 15 a week", with a note to offer a smaller piece.
  10. **Automation:** Ops dashboard → **Run automation**. All 70 website signups go through the pipeline in under a second. The 14 who never heard back are flagged and 12 get a personal welcome with a fitting first task (drafted for approval). SU-0009/SU-0038 are merged as one person; SU-0023 (paused) and the 2 withdrawn get no asks; SU-0031's step-free access need, SU-0044's business (to the CRO) and SU-0047's Spanish are sorted to a person.
  11. Clayton's digest at the top of the Ops dashboard: pipeline counts from `GET /org/activation`, messages recorded and suppressed, drafts waiting, what needs a person, and the next action.
- Planted cases handled: SU-0009/SU-0038 duplicate person, SU-0023 pause, SU-0031 access needs, SU-0044 business owner to the CRO, SU-0047 Spanish, the 14 signups that never got a reply, Alex's drop to 15 minutes and fundraising pause; the duplicate gift notice; the same person signing up twice with differently capitalized emails (the `SU-0009`/`SU-0038` pattern); a crisis message; an opt-out; access needs and business owners routed to a person.
- Scorer output: Track 1 has no scorer.
- What is simulated: all sending (the Twilio adapter returns empty TwiML; nothing is delivered), and all data is fictional.

## 3. How another volunteer runs it

- What they need: macOS or Linux, Python 3.9+, Postgres 16. No accounts and no API key.
- Setup from a fresh clone:
  ```bash
  # Gift log (standard library only)
  python3 app/server.py                       # http://127.0.0.1:8800

  # Central API
  brew install postgresql@16 && brew services start postgresql@16
  createdb qwell_ops
  python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
  DATABASE_URL=postgresql:///qwell_ops .venv/bin/uvicorn main:app --app-dir api --port 8900
  ```
- Where settings live: `DATABASE_URL` and `QWELL_APP_PORT` come from the environment. The thank-you template is `thank_you()` in `app/gifts.py`. The crisis phrases are `CRISIS_PATTERNS` in `api/pipeline.py`. Widen the crisis list freely; never narrow it without review.
- How long setup takes: about 10 minutes.
- Test cases: the steps in section 2. A passing run shows the export at $250 with one thank-you, the duplicate flagged, and an urgent crisis item at the top of the review queue.
- **How to pause it:** stop the two processes (Ctrl-C). Nothing sends on its own, so pausing loses nothing. Records stay in Postgres and `app/state/gifts.json`, and restarting picks up where it left off without sending anything twice.

## 4. What it costs after the free credits

- Example monthly volume: 40 signups, 60 gifts, 200 texts.
- Models used: none. Parsing, de-duplication and routing are local, deterministic code.
- Tokens per run: 0.
- AI cost per month: $0.
- Hosting and software per month: $0 on a volunteer's laptop or a free-tier Postgres. Twilio, once turned on, costs per message (an estimate to confirm against Twilio's current price list).
- Volunteer minutes per month: about 2 minutes per gift to check and approve, and about 5 minutes a day on the review queue (planning estimates).
- What still works with a $0 AI budget: everything.

## 5. Decisions that stay with a person

- A possible crisis / any team member, right away / the message is at the top of the queue, marked urgent, with the crisis resources. No automated reply.
- Approving a gift record / a finance volunteer / fields pulled from the source with highlights, missing fields flagged, duplicates blocked.
- Sending any thank-you or reply / the Executive Director or ops lead / an editable draft in QWELL's voice with an opt-out line.
- Whether a flagged duplicate is really a separate gift / a finance volunteer / the matching record and the reason; the reason they give is kept in the log.
- Merging two signups into one person / the ops lead / a duplicate item in the queue.
- Partner leads from business owners / the CRO / a `route_to_cro` item.
- Access needs and replies in another language / the ops lead / a queue item with the stated need.
- Everything else on the hand-off list in `GUARDRAILS.md` (large gifts, press, data questions, complaints, scams) / the Executive Director / a `needs_person` queue item.

## 6. Owner and backup

- Proposed owner: the General Operations Lead.
- Backup: the Executive Director.
- January contact: GitHub `CarrKaden`.
- Weekly upkeep: clear the review queue, export the gift CSV for finance, and back up the database (`pg_dump qwell_ops > backup.sql`).

## 7. Portable export

- Format: CSV for gifts; Postgres tables for everything else.
- Contents: each gift's date, donor, amount, frequency, purpose, reference, approver, approval time, source text and thank-you draft.
- How to produce it: the "Download CSV" button, or `GET /api/export.csv`. For the database: `pg_dump qwell_ops`, or `\copy people TO 'people.csv' CSV HEADER` per table.
- Loading elsewhere: the CSV opens in any spreadsheet or imports into a CRM.
- Lives only in a third-party service: nothing.

## 8. The January measure

- Measure: hours from signup to the first reply, and the share of signups with a first task within seven days.
- How it's collected: `inbound_events.received_at` and the first approved reply in `messages` are recorded automatically.
- Baseline: 14 signups with no reply; a median of 11 days to a first task (pack data). The 25 minutes per signup is QWELL's unverified planning estimate.
- Success after four weeks: every signup gets a reply within 48 hours, and none sits unanswered.

## 9. Data and privacy

- Pack data used: `data/story/` (Alex) and the minimum-demo notice. The mock API runs alongside for the clock and the outbox.
- Sent to Claude: nothing. All processing is local.
- Contact preferences: consent is stored per purpose (fundraising appeals, program updates, volunteer asks, event invites). STOP opts the person out of all of them, and pausing one purpose leaves the others alone.
- Research data: none is collected or stored. Survey answers never enter this database.
- Answer keys: none were read or used.
- Before real data: review the crisis phrase list with QWELL, put the API behind authentication, check Twilio's webhook signatures, and agree how long records are kept.

## 10. Repo

- Repo URL: https://github.com/CarrKaden/HackathonQwellTeam
- MIT License in the repo's root: yes
- Commit or tag to judge: the latest on `main`
