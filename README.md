<img src="brand/qwell-logo.png" alt="QWELL" height="56">

# Porchlight, by QWELL

### *We leave the light on for everyone who offers to help.*

Built for **QWELL Community Foundation**, an Austin LGBTQIA+ nonprofit: *LGBTQIA+ solutions at the scale of our problems.*

Track 1: Modern Organization Operations · HackathonTeamQwell

**Porchlight is an always-on welcome desk for volunteer-run organizations.** Small nonprofits lose generous people at the front door: someone offers to help, nobody's on shift, and the moment passes. Porchlight keeps the light on. Every offer gets a **welcome** by name, a first task that **fits**, and a reason to **return**. The agent drafts, and a person approves. QWELL is the first organization to use it; any food bank, mutual-aid group or community center with too few staff and too many willing people could be next.

| Promise | In the app |
| --- | --- |
| **Welcome** | *Front door* (web signup) and *Text us* (SMS): every offer lands in one place and gets a personal welcome drafted on the spot. |
| **Fit** | A first task matched to skills, minutes per week and access needs, with the reason it fits. |
| **Return** | When a task is done: a thank-you for exactly that task and a next step sized to the time they have now. |
| **Light the porch** | One click clears the whole signup backlog: duplicates merged, pauses honored, people who need a person sorted to the *Ops desk*. |
| **The porch report** | Clayton's digest: who's active, who's waiting, what's urgent, the next action. |
| **Gift log** | Gift notices become checked finance records with one thank-you; repeats never double-count. |


**Live demo (public, hosted via Cloudflare Tunnel, available while the presenter's laptop is on): https://adventures-craps-maker-atmosphere.trycloudflare.com**

On the event Wi-Fi: http://10.96.161.215:8900
Tabs: [Front door](https://adventures-craps-maker-atmosphere.trycloudflare.com/#signup) · [My Porchlight](https://adventures-craps-maker-atmosphere.trycloudflare.com/#me) · [Text us](https://adventures-craps-maker-atmosphere.trycloudflare.com/#sms) · [Ops desk](https://adventures-craps-maker-atmosphere.trycloudflare.com/#ops) · [Gift log](https://adventures-craps-maker-atmosphere.trycloudflare.com/#gift)

Discord: https://discord.gg/dDFWuqBM
> **How might we give everyone who offers to help a personal welcome, a first task that fits and a reason to come back, even when the operations lead is off shift?**

**The goal: unblock QWELL's volunteer pipeline.** Today 65 of 84 people who offered to help have never contributed, 14 website signups never got a reply, and a first task took a median of 11 days.

| The ask | What QWELL Ops does |
| --- | --- |
| A personal welcome | The moment someone signs up (web or text), the agent drafts a welcome by name, in QWELL's voice. |
| A first task that fits | It picks an open task from their skills, minutes per week and remote or access needs, and says why: "uses your editing skills, takes about 30 minutes, inside your 40 a week, you can do it from home". |
| A reason to come back | When a task is marked done, it drafts a thank-you for exactly that task and a next step sized to the time they have *now*. |
| Even when the ops lead is off shift | All of this is drafted automatically, around the clock. The lead comes back to drafts ready to approve, not a pile of unanswered signups. |

People still decide. Every message waits for a person's approval and is recorded in the mock outbox, never delivered. A possible crisis goes straight to a person, with no automated reply. Consent is tracked per purpose: Alex can pause fundraising appeals and keep getting program updates. Clayton gets one digest showing who's waiting and what needs him.

Built as one central API on Postgres (`POST /v1/inbound`) with web, SMS (Twilio-format, never sends) and gift-notice entry points. AI cost: $0; all matching and parsing runs locally. All data is fictional. See [`SUBMISSION.md`](SUBMISSION.md) and [`api/README.md`](api/README.md).

**Brand.** Porchlight uses QWELL's brand kit (`brand/BRAND.md`): the QWELL logo, Plus Jakarta Sans, ink `#24212B`, accent pink `#E44B7E`, quiet surface `#F5F1EC`, and the peach, butter and lilac glow from the GREATER app. Every message is written in QWELL's voice (warm, plain, direct, to one person), signed by the QWELL Community Foundation team, and carries an opt-out line.

Run it locally:

```bash
python3 mock-api/server.py                                  # mock API on :8787
brew services start postgresql@16 && createdb qwell_ops     # once
python3 -m venv .venv && .venv/bin/pip install -r api/requirements.txt
DATABASE_URL=postgresql:///qwell_ops .venv/bin/uvicorn main:app --app-dir api --host 0.0.0.0 --port 8900
```

Then open http://127.0.0.1:8900 on the same machine, or the machine's network IP on port 8900 from another device.

---

# QWELL × Claude Code Impact Lab, Austin

**Monday, December 14, 2026 · 5 to 9 pm · Station Austin · with QWELL Community Foundation**

One evening, four real problems from QWELL, an Austin nonprofit building tools for the LGBTQIA+ community. Its first app is **GREATER** ([greaterapp.org](https://greaterapp.org)), for finding and vouching for places where people are welcome. Small teams build a working prototype with Claude, and everything built tonight is open source and donated to QWELL. To be judged, a project must be released under the MIT License: copy this repo's [`LICENSE`](LICENSE) into your repo's root.

Hosted by Damon Bodine and Ian Kiku, presented by Claude Community Events.

**First hackathon?** You don't need a team, an idea or coding experience. Read [your first hackathon](docs/first-hackathon.md). Two minutes.

## Bring

- A fully charged laptop and its charger
- An account at [console.anthropic.com](https://console.anthropic.com) with an Organization set up. The event's API credits attach to the Organization, not a personal Claude account
- Python 3.9 or newer, for the pack's data tools and mock API. Use any language you like for your own build
- A GitHub account helps; one per team is enough

## The night

| Time | What |
|---|---|
| 5:00 pm | Check-in, food and drinks |
| 5:20 | Welcome and QWELL's challenge briefs |
| 5:40 | Teams form and kick off |
| 5:50 | Build, with mentors around the room |
| 6:00 | Second briefing, for anyone who arrived late |
| **8:00** | **Submissions due** |
| 8:20 | Team demos |
| 8:45 | Judging and awards |
| 9:00 | Close |

## The four tracks

Teams of up to 5. Each team picks one track.

| | Track | Who it helps |
|---|---|---|
| 1 | [**Modern Organization Operations**](tracks/1-organization-operations/) | QWELL's General Operations Lead, and the volunteers who sign up to help |
| 2 | [**Revenue and Community Manager Agents**](tracks/2-revenue-and-community/) | QWELL's Executive Director, keeping donors and business partners from going quiet |
| 3 | [**Impact Dashboards**](tracks/3-impact-dashboards/) | QWELL's App Partnerships Lead, showing sponsors and partners real numbers safely |
| 4 | [**Privacy-First by Design**](tracks/4-privacy-first/) | QWELL's CTO, and every GREATER member who answers a survey |

Each track folder has everything for that track:

- `README.md`: the problem, who it's for, **a minimum demo to get working first**, the data and endpoints, and what's out of scope.
- `BRIEF.md`: QWELL's full brief.
- `CLAUDE.md`: the same job written for your coding agent, with the files to use, the checks and the traps judges look for.

The brief is a direction, not a spec: build what your team thinks will help.

**Alex's weeks.** The tracks share one fictional community member, Alex Reyes (they/them). Alex signs up to help with editing on November 2, starts giving $25 a month, then has less free time, mentions giving more at year end, and asks QWELL to pause fundraising appeals while still sending program updates. [`data/story/`](data/story/) has the timeline, and the mock API's scenario clock lets you move through those weeks. Judges will look for a system that remembers what Alex said and changes its behavior.

New to QWELL? [`CONTEXT.md`](CONTEXT.md) covers QWELL, GREATER and the words you'll hear, in a page you can paste into Claude.

## Your first 15 minutes

1. **Get the files.** Clone this repo, use it as a template for your team, or download it as a ZIP from the green Code button.
2. **Check it runs.** From the repo's folder:
   ```
   python tools/check_data.py      # confirms the data is intact
   python mock-api/server.py       # GREATER mock API on http://127.0.0.1:8787
   ```
   `http://127.0.0.1:8787/` lists every endpoint. Messages you post to the mock's outbox stay in memory and are never sent.
3. **Open your track's page** and get its minimum demo working before anything else.
4. **Point your agent at your track.** Open the repo in Claude Code and say which track you're on, for example "We're on track 2. Read `tracks/2-revenue-and-community/CLAUDE.md` and plan the minimum demo." Any other coding agent can start from the same file. To call Claude from your own code, follow [`starter/README.md`](starter/README.md).

## The rules

1. **Synthetic data only.** Everything in `data/` is made up. Never connect to, scan or test a live QWELL system: the GREATER app, qwell.lgbt, greaterapp.org or QWELL's accounts. The mock API stands in for all of them.
2. **Never contact real people or businesses.** Draft messages and put them in the mock API's outbox, which never delivers anything.
3. **People decide.** A person approves every outgoing message and every decision about people, money, the press or research. Honor opt-outs.
4. **Keep GREATER's privacy model.** Survey answers are never linked to a person, small numbers are withheld, and nobody can recover a withheld number by combining totals.
5. **A message that suggests someone may be in crisis goes to a person right away.** The resources to share are in the guardrails.
6. **Open source, no secrets.** Your repo is public and donated to QWELL. Read API keys from environment variables.

The full version, with the reasons, is in [`GUARDRAILS.md`](GUARDRAILS.md). Judges treat them as part of the challenge.

## Submit by 8:00 pm

One per team: your repo link with [`SUBMISSION.md`](SUBMISSION.md) filled in at its root. It covers the demo, how another volunteer runs and pauses your prototype, what it costs after the free credits, which decisions stay with a person, and a measure for January. A short screen recording helps.

## Judging

Projects are judged on impact for QWELL and its community, technical execution, feasibility, and responsible use of AI. **Day-one impact for QWELL counts double.** The question behind the card: could someone from QWELL say "we'd use this Monday"? The card and what judges look for in each track are in [`JUDGING.md`](JUDGING.md). The panel includes the organizers and representatives from QWELL.

## Help

- **About QWELL and the problems:** ask the QWELL team in the room.
- **About the night, this repo or your setup:** find an organizer or a mentor.
- **Something looks like real personal information:** stop and tell an organizer right away.

## Photos and media

The event may be photographed and recorded. The organizer's notice says: "Anthropic might use the content in Anthropic’s marketing materials about the event and our Impact Lab program, including social, newsletters, PR and paid digital advertising, some of which may be directed to policy audiences." If you have questions about this, ask the organizers at check-in.

## After the event

Everything built at the Impact Lab is open source and donated to QWELL. The filled-in `SUBMISSION.md` in your repo is how QWELL picks your work up in January, so keep it current if you keep building.

## What's in this repo

```text
README.md              this page
CLAUDE.md              what Claude Code reads when you open this repo
CONTEXT.md             QWELL, GREATER and a glossary
GUARDRAILS.md          the rules in full
JUDGING.md             the scorecard
SUBMISSION.md          the template each team fills in
docs/
  first-hackathon.md   what to expect if this is your first one
  public-links.md      QWELL's public web pages, and what each one shows
  the-challenge.md     QWELL's overall challenge, across all four tracks
tracks/                one folder per track: README.md, BRIEF.md and CLAUDE.md
  1-organization-operations/   volunteer journey, Alex, the Monday digest
  2-revenue-and-community/     donors, business prospects, the outbox
  3-impact-dashboards/         weekly totals, goals, safe disclosure
  4-privacy-first/             two phones, account recovery, the research store
data/                  a synthetic year of GREATER and QWELL operations; data/README.md describes every file
mock-api/              a local server in the shape of GREATER's API
tools/                 the data generator, the checker and the scorers
starter/               calling Claude from code, with a small example
brand/                 colors, type, voice and logos
```

None of the data is real. The people, businesses, donors, survey answers and numbers were made up for this event, and the emails and phone numbers use reserved test ranges. `python tools/generate_data.py` rebuilds it exactly.
