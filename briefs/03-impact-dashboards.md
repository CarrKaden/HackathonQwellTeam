# Track 3: Impact Dashboards

**How can a nonprofit show a sponsor the impact of their money in real numbers, without exposing a single member?**

## The user

The marketing director at Blanco Credit Union (sponsor `S004`, City tier). Their sponsorship renews on January 8, and before they take it to their boss they've emailed QWELL: "can you send me something that shows what our sponsorship did this year?" (The email is in the track 1 inbox too, as `MSG013`.)

## The problem today

Today a renewal recap is a hand-written email with a few numbers in it. QWELL can't hand sponsors anything about individual members, and doesn't want to. What it can share is totals: members, vouches, rewards redeemed, events, newsletter reach. Small numbers are withheld so nobody can be singled out. The sponsor needs something they can forward that makes the case honestly.

## What "done" looks like by 8:15

A **sponsor impact page** (a web page or a one-page PDF) for `S004`. Build it so it works for any sponsor in [`data/shared/sponsors.csv`](../data/shared/sponsors.csv). It:

1. Pulls its numbers from the mock API: `/impact/sponsors/{sponsor_id}/monthly`, `/impact/org/daily`, and `/places/{id}/stats` for any partner places you feature.
2. Shows the sponsor's year: what their perks reached, the events where they had a table, the rewards they paid for, and what the whole community did alongside them.
3. Handles withheld values gracefully. A blank cell becomes something like "fewer than 5, hidden to protect members", and never a zero or an error.
4. Opens with a short plain-language summary written by Claude from the numbers. Every number in that summary is checked against the data before it's shown.
5. Says "as of" the snapshot date. In this event, real time means the latest daily snapshot.

## What QWELL needs from this track

Several sponsors renew between January and March, and these conversations fund the program. QWELL needs a page it can generate for any sponsor in minutes, that a non-technical sponsor understands at a glance, and that keeps every promise the app makes to members.

## What's available

- The mock API ([`mock-api/README.md`](../mock-api/README.md)). Start it with `python mock-api/server.py`.
- `data/impact/sponsor_monthly.csv`, `sponsor_funded_rewards.csv`, `events.csv`, `org_metrics_daily.csv`, `partner_monthly.csv` and `place_vouch_stats.json`.
- `data/shared/sponsors.csv` (tier, perks, renewal date) and `places.json`.
- Brand colors, type and accessibility notes in [`brand/BRAND.md`](../brand/BRAND.md), and app screens in [`assets/screens/`](../assets/screens/).

## Rules for this track

- Aggregates only. Don't try to recover a withheld number from other numbers, and check that your page doesn't let a reader do it (for example, a yearly total shown next to monthly numbers with one month withheld).
- The mock API leaves sponsors' contact details out of the impact endpoints. Keep it that way on your page.
- No member-level data, and no tracking scripts on the page you build.
- Claude's summary may not introduce a number that isn't in the data.
- Text must be readable: dark text on light backgrounds, and no meaning carried by color alone.

## If you finish early

- **Partner version.** The same idea for a partner business: redemptions at their place and their VouchCard, with the privacy floor applied.
- **Board version.** A one-page view of the whole year for QWELL's board, from `org_metrics_daily.csv`.
- **Donor version.** A short year-end note for a donor from `data/fundraising/donors.csv`, showing what the community did this year. Their own gifts come from `gifts.csv`, and everything else is community totals.
- **Ask the numbers.** A box where a sponsor types a question and Claude answers using only the aggregate endpoints, and says so when the answer is withheld.

## Beyond QWELL

Any nonprofit that reports to funders while protecting the people it serves can use this. Keep the privacy rules (the floor of 5, the daily snapshot) in one place so other organizations can set their own.
