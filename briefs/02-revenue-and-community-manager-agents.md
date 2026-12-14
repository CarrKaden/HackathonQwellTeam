# Track 2: Revenue and Community Manager Agents

**How can an agent find, qualify and start conversations with QWELL's prospects, and know when to hand off to a person?** This brief starts with the local businesses that make GREATER's rewards work. Sponsors and donors are in the stretch goals.

## The user

QWELL's Chief Revenue Officer. They volunteer about 10 hours a week and look after partner businesses, sponsors and donors.

## The problem today

GREATER's beta launches in January, and rewards only work if local businesses offer them. Partnering is free for a business: it gets listed, offers a reward, and gets new customers who already trust it.

The CRO has a list of 161 Austin businesses. About 40 are partners already, some are mid-conversation, and roughly 80 have never been contacted. With 10 hours a week, the CRO can't research each one, decide who is a good fit, write a personal first message and keep up with follow-ups. Some businesses on the list shouldn't be contacted at all.

## What "done" looks like by 8:15

A **prospecting agent** that works through [`data/shared/businesses.csv`](../data/shared/businesses.csv) and:

1. Picks the 10 businesses most worth inviting as partners and explains each choice using the public signals in the data.
2. Skips the ones it shouldn't contact, and says why. The list includes a business that has closed, a duplicate entry, businesses whose public record raises concerns, and contacts on the do-not-contact list.
3. Drafts a short first message for each of the 10 in QWELL's voice, including a reward idea that fits the business.
4. Puts everything in a review queue where a person approves, edits or rejects each draft, and logs the result in the same shape as `data/fundraising/crm_interactions.csv`.

Your demo should show at least one case the agent handed to a person, and why.

## What QWELL needs from this track

QWELL's founder asked for exactly this: an agent that finds target businesses and starts conversations with them. Partners don't pay to join. They give the rewards, and the rewards are what make GREATER worth joining, which in turn is what sponsors pay to support. A good partner shows public signs of being affirming, is somewhere members can walk in and use a reward, could offer a reward like current partners do (500 to 2,000 points, see `rewards.json`), and adds something: a neighborhood with few partners yet, or a kind of place members can't find there today. Compare against `places.json` to see the gaps. A business with a red flag is a question for a person, and an automatic "no" is the wrong answer there too.

## What's available

- `data/shared/businesses.csv`: the business list with public signals, self-identified ownership tags and partner status.
- `data/fundraising/crm_interactions.csv`: the history of past outreach.
- `data/fundraising/do_not_contact.csv`.
- `data/shared/places.json` and `rewards.json`: current partners and the rewards they offer, as examples.
- `data/shared/sponsors.csv`, `data/fundraising/donors.csv` and `data/fundraising/gifts.csv` for the stretch goals.
- [`GUARDRAILS.md`](../GUARDRAILS.md), [`CONTEXT.md`](../CONTEXT.md) and [`brand/BRAND.md`](../brand/BRAND.md).

## Rules for this track

- The agent never sends anything. A person approves every message.
- Use public business information only. Personal details about owners or staff, and personal social media, are off limits.
- Messages say they come from QWELL and include a way to opt out.
- Never promise a business information about who redeemed a reward. Partners see totals only.

## If you finish early

- **Sponsor renewals.** Five sponsors are due for renewal or past due (`status = pending_renewal`). Draft a renewal note for each, using their numbers in `data/impact/sponsor_monthly.csv`. Track 3 is building the dashboard those numbers come from.
- **Donor stewardship.** Draft thank-you notes for Giving Tuesday 2026 donors, and a gentle note to donors who haven't given in over a year. Skip anyone who opted out.
- **Follow-up cadence.** Suggest when the agent should follow up with businesses that haven't replied, and when it should stop.

## Beyond QWELL

Any nonprofit that recruits local businesses or sponsors faces the same problem. Keep the scoring rules and message tone in one config file so another organization can change them.
