# Submission: Track 1, Modern Organization Operations

Everything here uses the pack's fictional data. Nothing is ever sent. Lines marked **[TEAM TO FILL]** are things only the team knows.

## 1. Team and track

- Team name: **[TEAM TO FILL]**
- Team members (as you'd like to be credited): **[TEAM TO FILL]**
- Track: Modern Organization Operations
- How far you got: the minimum demo (gift notice to an approved record, a CSV and one thank-you, with a repeat blocked) and most of the full brief: Alex's first task and its fit, the availability drop, a follow-up, thanks and a next step, preferences per purpose, and Clayton's digest as a board. **Task completion is simulated**, because the mock API has no endpoint for it. The two January measures come from `baseline.json`, not from our own timing.
- The QWELL user named in the brief: the General Operations Lead, with the Executive Director (Clayton Gibson) reading the digest.

**Summary.** A small local tool for QWELL's General Operations Lead. A volunteer pastes a gift notice and approves an editable record, and gets a CSV and a short thank-you draft. For volunteer signups, it offers a first task that fits and says why, changes the plan when Alex's time drops from about 40 to about 15 minutes a week, drafts the follow-up and thank-you, and refuses to draft a message for a purpose the person paused. Clayton gets one board showing which onboarding step each of the 84 people is waiting on, and which ones need a person. Today the lead places each person by hand and 65 of 84 people have not contributed yet. Here the lead approves drafts and spends their time on the red cards.

## 2. The demo judges see by 8:00

- Starting point: scenario clock reset to 2026-11-02 (`POST /clock/reset`), the mock API on port 8787, and `python team/track1/build_all.py`, which starts and stops the API itself. Endpoints used: `/org/signups`, `/org/opportunities`, `/org/assignments`, `/org/activation`, `/org/onboarding/status`, `/clock`, `/clock/advance`, `/contact-preferences`, `/outbox`, `/test-inbox`.
- Steps in the demo:
  1. Open `team/track1/index.html`, tab 1. Click **Load example**, **Extract**, **Approve**. Paste the same notice again: it is flagged as a duplicate, the total stays $250 and there is still one thank-you draft. **Export CSV**.
  2. Tab 2 (Alex's weeks): the offer with a stated reason (OPP-101, a 30-minute proofread, for about 40 minutes a week). After the clock jumps to `availability_drop`, the plan changes to a 15-minute task (OPP-203) read from Alex's email AX-08. Then a follow-up, a thank-you and a next step (OPP-504).
  3. Tab 2 also shows the preference check after Alex's December 8 request: a fundraising-appeal draft is refused (409) and a program update is accepted.
  4. Tab 3 (pipeline board): Clayton's counts (14 active, 2 inactive, 65 never activated, 1 paused, 2 withdrawn) and each person under the step they are waiting on. Red cards need a person.
  5. Tab 4: the January measures.
- Planted cases handled: the same gift notice arriving twice; Alex's time drop found in an email; Alex's paused fundraising appeals with program updates still allowed; the six signups who never heard back; SU-0022 and SU-0043 with no follow-up; SU-0045 with no workspace invite; agreements unsigned for 12 days or more; SU-0009 and SU-0038 counted as one person; SU-0044, SU-0047, SU-0042 and SU-0031 flagged for a person. SU-0023 sits in the Paused lane.
- Planted cases **not** handled: Alex's December 1 gift (DEMO-AX-1201) appearing twice in the platform export (our duplicate check works on pasted notices, not on that file); SU-0024's no-extra-donation-emails request versus `donors.csv`; Alex repeating the time drop in January.
- Scorer output: this track has no scorer. The digest's counts are asserted equal to `/org/activation` for 2026-12-13 inside `run_demo.py` and `build_kanban.py`. `node team/track1/gift-notice/test.mjs` prints `ALL TESTS PASSED`.
- What is simulated: all sending (drafts go to `POST /outbox`, which delivers nothing), the passage of time (the scenario clock), the completion of Alex's task, and all data. The flags for seven named people (SU-0022, 31, 42, 43, 44, 45, 47) are hard-coded from the track README; the other flags are derived from the data. Thresholds such as 14 days with no reply are our choices.

## 3. How another volunteer runs it

- What they need: Python 3.9 or newer. Node 18 or newer only for the optional gift-notice test. No packages, accounts or API key.
- Setup from a fresh clone:
  ```
  git clone https://github.com/jupiter-alchemist/HackathonTeamQwell.git
  cd HackathonTeamQwell
  git checkout track-1-organization-operations
  python tools/check_data.py
  python team/track1/build_all.py
  ```
  Then open `team/track1/index.html` in a browser.
- Where settings live: the 14-day thresholds, the flag rules and the message wording are in `team/track1/alex-flow/run_demo.py` and `team/track1/kanban/build_kanban.py`. The gift thank-you template is in `team/track1/gift-notice/logic.js`. A volunteer may change wording and thresholds. They should not remove the opt-out line or the "from QWELL" line.
- How long setup takes: about 5 minutes, including the data check. The build itself takes about 4 seconds.
- How to run the fictional test cases, and what a passing run looks like: `python team/track1/build_all.py` ends with `Done.` and the digest counts match `/org/activation`. `node team/track1/gift-notice/test.mjs` ends with `ALL TESTS PASSED`.
- **How to pause it:** nothing runs on its own. The tools only act when someone runs them, there is no schedule and no background agent. The mock API only runs while `build_all.py` runs and stops when it finishes (closing the terminal stops it too), and drafts in the outbox and the gift page exist only in memory, so they are dropped on stop. To resume, run `build_all.py` again. Nothing was ever sent, so nothing can be sent twice. If a future version sends real messages, it must add its own pause switch first.

## 4. What it costs after the free credits

- Example monthly volume: 40 signups and 60 gifts.
- Model or models used, and why: **none.** The prototype makes no model calls. Gift fields are read with pattern matching and duplicates by a plain reference check, so results are the same every run. Claude Code was used to build it.
- Tokens per run, input and output, measured from your demo: **0 input, 0 output.**
- AI cost per month: **$0.**
- Hosting and software per month: **$0.** It runs on a volunteer's laptop with the Python standard library.
- Volunteer minutes per month to run and review it: about 140 minutes. This is a planning estimate, **not measured**: about 2 minutes to review each signup draft (40) and 1 minute to check each gift (60).
- What still works if the AI budget is zero: everything in the demo.
- If a later version adds Claude to read notices the patterns can't parse: an example of the arithmetic from the pack's list prices, at 60 notices a month with about 600 input and 150 output tokens each, is about $0.01 a month on Claude Haiku 5.5. That is an estimate. We did not measure it.

## 5. Decisions that stay with a person

- Approving every message before it goes anywhere / General Operations Lead / the draft, the reason it fits the person, and the preference check result.
- Approving each gift record and its thank-you / the volunteer on duty, with finance able to check the CSV / the extracted fields beside the source text, with anything missing marked for a person.
- Someone who may be in crisis / a person on the team right away / nothing from the agent except the resources in `GUARDRAILS.md`. The prototype does not counsel.
- A business owner in the volunteer queue (SU-0044) / CRO / the signup, flagged on the board.
- An accommodation request (SU-0031) or a language need (SU-0047) / the General Operations Lead / the person's own words and what they asked for.
- A donor who wants to discuss a large gift, a reporter, a question about someone's own data, a complaint about a partner, a scam-looking message, and anything the agent is unsure about / Executive Director or the owning lead / the message and its source.
- Whether to step in on a stalled person / Executive Director (Clayton) / the board, sorted by days waiting.

## 6. Owner and backup

- Proposed owner at QWELL: General Operations Lead.
- Backup: Executive Director. They read the same board.
- Who on your team can answer questions in January, and how QWELL reaches them: **[TEAM TO FILL: GitHub handle]**
- What the owner does each week: run the build, review the board and the drafts, approve or edit the drafts, step in on the red cards, and write down the minutes spent so the January measure gets a real baseline.

## 7. Portable export

- Format: CSV.
- What it contains: the gift CSV has each gift's date, donor label, amount, stated purpose, source reference, thank-you draft and status. `team/track1/kanban/pipeline.csv` has each person's signup id, first name, activation status, the step they are waiting on, days waiting, lead touches and whether a person should look, with the reason.
- The command or button that produces it: the **Export CSV** button on the gift page, and `python team/track1/build_all.py` for `pipeline.csv`.
- How to load it into another tool: open either file in a spreadsheet. Both are plain CSV with a header row.
- Anything that lives only inside a paid or third-party service: nothing.

## 8. The January measure

- Measure: the share of signups completing a first task within seven days. Also tracked: time to first useful action, repeat contributions, unassigned signups, how often the lead steps in, and leadership minutes per ten signups.
- How it's collected without extra volunteer work: from files the process already writes (signups, onboarding status with dates, the lead-touch count). The lead notes minutes only when they step in.
- Baseline (a planning estimate, labelled as one): in the pack's data, 5 of 77 (6.5%) finished a first task within 7 days, 48 of 70 signups had no first task offered, there were 135 lead touches for 82 people, and the median time to a first reply was 4 days. QWELL's 150 leadership minutes per ten signups is an unverified planning estimate.
- What would count as success after four weeks: a higher share finishing within 7 days than 6.5%, fewer unassigned signups than 48 of 70, and fewer lead touches per person than 1.65. These are targets to agree with QWELL, not results.

## 9. Data and privacy

- Pack files and mock API endpoints your prototype uses: `data/org-ops/volunteer-journey/` (signups, activation status, onboarding status, opportunities, baseline), `data/story/`, `data/shared/contact_preferences.csv`, and the endpoints listed in section 2.
- Exactly which fields are sent to Claude, and which stay on the machine: **nothing is sent to Claude at runtime.** All data stays on the machine. The board shows signup ids and first names only, no emails or phone numbers. (The Alex report page shows full fictional names for the leadership view.)
- How contact preferences and opt-outs are honored for each purpose: `run_demo.py` reads `GET /contact-preferences` before drafting. The outbox refuses a paused or opted-out purpose with a 409, and the demo shows the refusal for fundraising appeals while program updates still go through. Every draft says it is from QWELL and how to opt out.
- How research or survey data is kept apart from relationship records: the prototype does not read survey data at all, and nothing links Alex to a survey response.
- Confirm that no answer-key file went into a prompt, and that you used the scorer instead: confirmed for this track. No answer-key file was opened or put in a prompt. The `answer-keys/` folders in `data/` are the starter pack's own and are read only by its tools (`tools/check_data.py`). There is no scorer for this track.
- What would need review before this touched real data: the retention of drafts and the board, who may see the leadership view, the language and accommodation hand-offs, how consent is captured on the real signup form, and a security review before any real message is sent.

## 10. Repo

- Repo URL: https://github.com/jupiter-alchemist/HackathonTeamQwell (branch `track-1-organization-operations`)
- MIT License in the repo's root: yes (`LICENSE`). The starter pack's own MIT license is kept as `LICENSE-QWELL-starter-pack`.
- Commit or tag to judge: the latest commit on `track-1-organization-operations`.
- Screenshots or a short video (optional): none yet.
