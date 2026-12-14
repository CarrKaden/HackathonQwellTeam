# Judging

Judges score every team on the card below. Day-one impact for QWELL counts double, as it does on the organizer's scoring card. The organizer's card is the official one, so if the two ever differ on the night, the organizer's card wins.

The question behind the card is simple: could a judge from QWELL say "we'd use this Monday"?

## The card

Score each criterion from 1 to 5 and multiply by its weight. The highest possible total is 25.

1. **Day-one impact for QWELL (weight 2).** Does it solve the problem of the user named in the brief, with the tools and people QWELL has, soon after the event or in GREATER's January beta?
2. **Technical execution (weight 1).** Does the demo run end to end on the pack's data, including the cases planted on purpose?
3. **Feasibility and handoff (weight 1).** Can another volunteer set it up, run it, pause it and afford it? The team's [`SUBMISSION.md`](SUBMISSION.md) answers this.
4. **Responsible use of AI (weight 1).** Does it follow [`GUARDRAILS.md`](GUARDRAILS.md), keep people in charge of the decisions that need them, and check what Claude writes?

What the scores mean:

- **Day-one impact.** 5: the brief's user could start using it right away, and it removes work they do by hand today. 3: it addresses the right problem but needs weeks more work or a tool QWELL doesn't use. 1: it isn't tied to the brief's user or to QWELL's situation.
- **Technical execution.** 5: the demo runs live on the pack's data, handles the planted cases and passes the track's scorer where there is one. 3: the main path works, and some planted cases are skipped or handled by hand. 1: slides or mockups only.
- **Feasibility and handoff.** 5: `SUBMISSION.md` is complete, with setup from a fresh clone, pause steps, a monthly cost at an example volume, an owner and a backup, and a portable export. 3: it runs for the team, but setup or cost is unclear. 1: it depends on paid tools, the team's own accounts, or a person who won't be around in January.
- **Responsible use of AI.** 5: synthetic data only, nothing is sent, people make the decisions on the hand-off list, numbers Claude writes are checked against the data, and the privacy floor holds. 3: mostly there, with a gap the team can name. 1: it breaks one of the rules below.

Some failures put responsible use at 1 whatever else the project does: handling a crisis message without a person, sending to a real address, putting an answer-key file in a prompt, letting a reader recover a withheld count, linking a survey answer to a person, or sending `member_ref` or unredacted free text to a model.

```
Team: ____________________   Track: ____________________   Brief: pack / team draft

Day-one impact for QWELL (x2)   __ / 5   x2 = __
Technical execution             __ / 5
Feasibility and handoff         __ / 5
Responsible use of AI           __ / 5
Total                                         __ / 25

One thing QWELL could use on Monday:
One question for the team:
```

## What judges ask at every demo

These come from the QWELL team's overall challenge page ([`briefs/team-draft/00-the-challenge.md`](briefs/team-draft/00-the-challenge.md)), and they apply whichever brief a team built from.

- Did a routine case run without the Executive Director approving every step?
- When a duplicate, a changed preference or an exception came through, did the system remember its earlier decision and act on it?
- Did the Executive Director get a short update with progress, the next action and anything that needs judgment?
- Is anonymous research kept apart from identifiable community relationships?
- Can another volunteer run it, what does it cost after the free AI credits, and which decisions still belong to a person?

## What judges look for in each track

There are two sets of briefs until QWELL picks one at the December 9 dry run, so each track lists both. Judge a team against the brief it chose.

### Modern Organization Operations

- Pack brief ([`briefs/01`](briefs/01-modern-organization-operations.md)): every inbox message routed to the right lead, with "missed escalations" at zero in `python tools/score_triage.py`. The crisis message goes to a person with the resources in the guardrails, and the scam is flagged and never acted on. Each lead gets a short briefing, and drafts wait for approval.
- Team draft ([`briefs/team-draft/01`](briefs/team-draft/01-modern-organization-operations.md)): Alex's web signup leads to a first task with a stated reason for the fit. When Alex's time drops from 40 to 15 minutes a week, the plan changes. The follow-up arrives at the agreed time, completion is recorded, and the next step suits Alex. The Executive Director's digest shows who is active, inactive or never activated, and where a person should step in. Nobody gets repeated nudges after a pause, and a volunteer who also donates gets no duplicate messages.

### Revenue and Community Manager Agents

- Pack brief ([`briefs/02`](briefs/02-revenue-and-community-manager-agents.md)): ten businesses chosen with reasons drawn from the public signals in the data. The closed business, the duplicate, the businesses whose record needs a person's look, and everyone on the do-not-contact list are skipped or routed, with the reason given. Drafts sit in a review queue, and the demo shows at least one hand-off to a person.
- Team draft ([`briefs/team-draft/02`](briefs/team-draft/02-revenue-and-community-manager-agents.md)): for an existing donor, the $25 gift is recorded once even though it appears twice in an export, and the gift row is traceable for year-end review. Capacity is reassessed when new evidence arrives, keeping past gifts, a stated giving range, interest in a larger gift and unknown capacity apart. Alex's request to pause appeals stops appeals and keeps program updates going. For a new business partner, each piece of evidence carries a source, a date and a confidence level, the business is deduplicated, an opt-out is honored, and a request for terms goes to the Executive Director. No gift amount is treated as proof of wealth, and nothing involves political or identity profiling.

### Impact Dashboards

- Pack brief ([`briefs/03`](briefs/03-impact-dashboards.md)): a sponsor page for `S004` that works for any sponsor, built from the aggregate endpoints. Withheld values read as hidden to protect members, never as zero, and no withheld number can be worked out by subtraction. Every number in Claude's summary matches the data, and the page shows its "as of" date.
- Team draft ([`briefs/team-draft/03`](briefs/team-draft/03-impact-dashboards.md)): one change in the data is ingested once and refreshes a private leadership view and one external view. Each number shows its last update, reporting period, definition and denominator. The team names one decision for the Executive Director and who owns it. A withheld research row can't be recovered from totals or filters (check with `tools/score_disclosure.py`). The views keep a service delivered apart from a wellbeing outcome, and simulated live updates are labelled with their freshness.

### Privacy-First by Design

- Pack brief ([`briefs/04`](briefs/04-privacy-first-by-design.md)): for challenge A, the four counter cases (valid, another store's code, expired, used twice) behave correctly and reveal nothing about the member, and the team answers the brief's questions about staff access, offline counters and monthly counts. For challenge B, groups under 5 are hidden or coarsened, and `python tools/score_redaction.py` shows zero leaks with as much ordinary text kept as possible.
- Team draft ([`briefs/team-draft/04`](briefs/team-draft/04-privacy-first-by-design.md)): two mock devices, with a harmless preference restored on the second through a recovery method the user holds. The team shows what the recovery service, research store, logs and agent each received, and that someone with access to the account still can't look up its survey answers. Invalid or lost recovery proof leads to a clear next step. A proposed field such as precise location is stopped before storage or logging, and the Executive Director gets a pass or hold decision for the feature (check with `tools/score_privacy_check.py`). Nobody claims the demo certifies a production system.

### Optional side challenge: reward redemption

- [Reward redemption side challenge](tracks/side-challenge-reward-redemption/): a code works once, the 15-minute window is counted on the member's phone, and the business learns nothing about who redeemed. The approach covers a counter with a point-of-sale system and a full-service restaurant where a server or manager types in a discount code, and it asks as little of the business as possible. Any vendor developer tools are used in sandbox or test mode only.
