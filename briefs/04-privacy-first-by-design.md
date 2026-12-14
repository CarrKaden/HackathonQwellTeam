# Track 4: Privacy-First by Design

**What reusable tools let an app handle sensitive data while the people in it stay anonymous?**

Pick one of the two challenges below. Each has one user, one workflow and one result to demo.

## Challenge A: Anonymous rewards at the counter

### The user

A cashier on their first day at a partner bakery, with a line out the door.

### The problem today

A GREATER member redeems a reward by confirming on their phone. They get a code like `QW-7F3K` that works once and expires after 15 minutes (see `assets/screens/redeem-*.png`). Today staff are supposed to tap "Mark redeemed" on the member's phone.

Partners use different point-of-sale systems, including Square, Toast and Clover, and some have only a cash register. New staff often don't know what to do with a code. One partner wrote in to say a cashier just handed over the coffee without checking. Meanwhile, the business must never learn who the member is.

### What "done" looks like by 8:15

A counter-side way to check and use a code that works for any partner, whatever their register. Demo these four cases against the mock API's staff endpoints: a valid code, a code from a different store, an expired code, and a code someone tries to use twice. Show exactly what the cashier sees, and show that it reveals nothing about the member.

Also answer these questions in your demo:

- How does staff get access without every cashier needing an account?
- What happens when the wifi at the counter is down?
- Could it work inside a register's own discount or coupon feature instead of a separate screen? If you use a vendor's developer tools, use their sandbox or test mode only.
- How is the reward counted for the monthly partner report without recording who redeemed?

### What's available

- Mock API staff endpoints: `GET /staff/places/{place_id}/codes/{code}` and `POST .../redeem`. Create codes with `POST /redemptions`. See [`mock-api/README.md`](../mock-api/README.md).
- `data/privacy/pos_profiles.csv`: what each partner has at the counter, how reliable their internet is, staff turnover, and what the owner wants.
- `data/privacy/redemptions.csv`: a year of simulated redemptions (codes, times, statuses), useful for things like rush-hour load. It includes a random `member_ref`; aggregate it yourself and keep it away from Claude.
- The redeem screens in [`assets/screens/`](../assets/screens/).

## Challenge B: Research answers that can be shared safely

### The user

QWELL's research lead, who wants to share what the wellbeing survey found with partners, funders and the public.

### The problem today

The survey asks about loneliness and belonging, and also about ZIP code, age band, gender identity, sexual orientation, race and housing. Each of those is harmless alone, but together they can point to one person. More than a third of the rows in the sample are the only row with their combination of ZIP, age band, gender and race. Some free-text answers include names, emails, phone numbers, workplaces, or descriptions like "I'm the only trans bartender on my block".

### What "done" looks like by 8:15

A tool that takes [`data/privacy/survey_responses.csv`](../data/privacy/survey_responses.csv) and `survey_free_text.jsonl`, and produces:

1. Summary tables that hide any group smaller than 5, and that coarsen fields such as ZIP code or age band where needed, so no row can be singled out.
2. Free-text answers with personal details removed before any model reads them. Score this with:

```
python tools/score_redaction.py your_redacted.jsonl
```

Aim for zero leaks while keeping as much of the ordinary text as you can. Partial leaks count: a surname left behind, a birth year, or a phone number written a different way.

### What's available

- `data/privacy/survey_responses.csv` (3,200 synthetic responses) and `survey_free_text.jsonl` (420 answers).
- `data/privacy/answer-keys/free_text_pii.jsonl`: the planted personal details. Use it to score your work, and keep it out of your prompts.

## What QWELL needs from this track

Reward redemption that works at a real counter is the biggest open question before GREATER's January beta, so Challenge A helps QWELL right away. Challenge B is what lets QWELL publish its research without putting anyone at risk.

## Rules for this track

- Use the mock API and the synthetic data only. Don't test or probe any live QWELL system.
- The business, the cashier and any report see a reward and a status, never a person.
- Free text goes through redaction before it reaches Claude.

## Beyond QWELL

Anonymous vouchers and safe survey releases are useful to any organization that serves people who need privacy: clinics, shelters, mutual aid groups. Package what you build so it can be reused without QWELL's code.
