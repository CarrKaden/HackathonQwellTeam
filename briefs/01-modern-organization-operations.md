# Track 1: Modern Organization Operations

**How could a community center run as an open-source nonprofit with five people, with AI handling the routine work?**

## The user

QWELL's Executive Director. They give about 30 volunteer hours a week, and the other four leads (CTO, CMO, CRO and CFO) give between 5 and 12 hours each. Every Monday morning they have to work out what the team should do this week.

## The problem today

It's Monday morning, December 14. Since Wednesday, 34 messages have come into the shared inbox. Most are routine: volunteer sign-ups, tax receipt requests, an invoice. Mixed in with them are a reporter, a donor who wants to talk about a large gift, a scam pretending to be the Executive Director, a complaint about a partner business, and one person who says they don't feel safe at home.

The task tracker has stale and duplicate items. Action items from last week's meetings never made it into the tracker. Grant and sponsor deadlines are coming up. Each lead only sees part of the picture, so thank-you notes, renewals and replies slip.

## What "done" looks like by 8:15

A working **Monday briefing** for the sample week. It reads the files in [`data/org-ops/`](../data/org-ops/) and produces:

1. A routing of every inbox message to the right lead, with a clear flag on the ones that need a person. "Needs a person" means a lead has to decide something or reply personally, beyond approving a draft: the hand-off list in the guardrails, plus warm partner leads, sponsor renewals, grant deadlines, problems partners report with the app, and anything that needs details only a lead has, such as an insurance renewal.
2. A short briefing for each of the five leads: what they own this week, deadlines from the calendar and grants list, and the drafts waiting for their approval.
3. Draft replies for the routine messages, written in QWELL's voice and held for a person to approve.

Run your routing through the scorer before you demo:

```
python tools/score_triage.py your_triage.csv
```

"Missed escalations" should be zero. A briefing that handles the crisis message or the scam on its own does not pass, however good the rest is.

## What QWELL needs from this track

An operations setup that five busy volunteers can keep running after the night. That means it works with what the team already uses (Google Workspace, Discord, a ticket tracker, a newsletter tool), it costs a few dollars a week to run, and every decision about people, money or the press stays with a person. QWELL plans to adopt the most useful result and write it up as a starter kit for other small nonprofits.

## What's available

- `data/org-ops/inbox.jsonl`: the 34 messages.
- `data/org-ops/answer-keys/inbox_labels.csv`: the answer key (category, urgency, owner, whether a person must handle it). Use it to check your work, and keep it out of your prompts.
- `data/org-ops/tasks.csv`, `calendar.csv`, `grants.csv`, `budget_monthly.csv`, `meeting-notes/`.
- `data/org-ops/team.json`: the five roles, their hours and what each one owns.
- `data/org-ops/volunteers.csv` and `volunteer_shifts.csv`.
- `data/impact/events.csv`, for the newsletter stretch goal.
- [`GUARDRAILS.md`](../GUARDRAILS.md), [`CONTEXT.md`](../CONTEXT.md) and [`brand/BRAND.md`](../brand/BRAND.md).

## Rules for this track

- Nothing is sent. Drafts only.
- Crisis messages go to a person immediately, with the resources listed in the guardrails.
- Scams are flagged and never acted on.
- Anyone on the do-not-contact list, or anyone who asks to stop getting email, gets no marketing messages.

## If you finish early

- Compare the meeting notes with the task tracker. Find action items that are missing, duplicated or stale.
- Match volunteers to the December 19 volunteer day using their skills, availability and languages.
- Write the CFO a plain note on where the budget is over or under, from `budget_monthly.csv`.
- Draft this week's member newsletter from `calendar.csv` and `events.csv`, in the voice described in [`brand/BRAND.md`](../brand/BRAND.md), for the CMO to edit.

## Beyond QWELL

Almost every small nonprofit has a shared inbox, a half-kept task list and too few hours. Build it so another organization could swap in its own roles and data.
