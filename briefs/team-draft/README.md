# The QWELL team's draft briefs

These files are the "AI Revised Briefs" section of the QWELL team's Planning Doc, as it stood on December 8, 2026, copied into markdown. QWELL's partnerships lead wrote them by merging the Executive Director's draft briefs into one format. The wording is the team's own. Only the layout changed in the move to markdown.

The pack's original briefs, [`briefs/01`](../01-modern-organization-operations.md) to [`briefs/04`](../04-privacy-first-by-design.md), were written before these drafts existed. Both sets use the four Luma track names. QWELL chooses which briefs teams get at the dry run on December 9.

The data folders serve both sets. The files the original briefs use stay where [`data/README.md`](../../data/README.md) describes them. The drafts add `data/story/` (the fictional community member Alex), `data/shared/contact_preferences.csv`, `data/org-ops/volunteer-journey/`, `data/fundraising/track2/`, `data/impact/dashboard/` and `data/privacy/recovery/`. Some core files, such as `data/shared/businesses.csv` and `data/org-ops/grants.csv`, are used by both.

Each track file ends with two sections the pack added: "Data in this repo for this brief", which maps the brief's Available line to files, and "Mock API", which lists the endpoints that serve them.

## Files

- [`00-the-challenge.md`](00-the-challenge.md): the opening question, the track table, the Alex starter kit and the page "Who needs to hear from QWELL next?"
- [`01-modern-organization-operations.md`](01-modern-organization-operations.md)
- [`02-revenue-and-community-manager-agents.md`](02-revenue-and-community-manager-agents.md)
- [`03-impact-dashboards.md`](03-impact-dashboards.md)
- [`04-privacy-first-by-design.md`](04-privacy-first-by-design.md)

## Where the two versions differ

1. **Modern Organization Operations.** The draft follows a volunteer from a website signup to a first task and a reason to return, and gives the Executive Director a digest of active, inactive and never-activated people. Its user is the General Operations Lead. `briefs/01` is a Monday briefing agent that routes 34 inbox messages to five leads and drafts replies, scored with `tools/score_triage.py`. Its user is the Executive Director.
2. **Revenue and Community Manager Agents.** The draft offers two paths: nurture an existing $25 monthly donor beyond the automatic receipt, or find and qualify Austin-area businesses from public evidence of community support. Its user is the Executive Director. `briefs/02` is a prospecting agent that picks 10 businesses from `data/shared/businesses.csv` to invite as GREATER reward partners and drafts first messages, with donor stewardship and sponsor renewals as stretch goals. Its user is the Chief Revenue Officer.
3. **Impact Dashboards.** The draft asks for a private leadership view and one external view built from the same evidence, refreshed when new data arrives, with a withheld research row that external viewers can't recover. Its user is the App Partnerships Lead. `briefs/03` is a sponsor impact page for Blanco Credit Union (`S004`) built from the mock API's aggregate endpoints, with counts from 1 to 4 withheld. Its user is the sponsor's marketing director.
4. **Privacy-First by Design.** The draft is account recovery on a new device for an anonymous GREATER user, showing that the account can't be linked to survey answers, plus a check that stops a proposed field such as precise location. Its user is the CTO / Lead Designer. `briefs/04` offers two challenges: checking anonymous reward codes at a store counter, or releasing survey results safely, with free-text redaction scored by `tools/score_redaction.py`.

Two differences run across all four tracks:

- The drafts follow Alex through several simulated weeks, using a scenario clock that a demo moves forward. The original briefs work from fixed snapshots: the shared inbox on Monday, December 14, and a simulated app year that ends on November 30, 2026.
- The drafts describe a team of three to five volunteers and ask each team to choose the roles. The original briefs use five fixed leads (CEO, CTO, CMO, CRO and CFO) from `data/org-ops/team.json`.

Reward redemption at the counter, Challenge A in `briefs/04`, isn't in the drafts. The pack also offers it as an optional side challenge in [`tracks/side-challenge-reward-redemption/`](../../tracks/side-challenge-reward-redemption/).
