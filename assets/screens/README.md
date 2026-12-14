# GREATER screens

Screens from GREATER's current design, for reference while you build. They aren't final, and the business names in them are placeholders.

- `onboarding-1-welcome.png`: the first screen.
- `places-1-location.png`: asking for location ("Your location is never saved").
- `places-2-list.png`: the places list with search and categories.
- `places-3-place-detail.png`: a place, its reward and its VouchCard.
- `places-4-vouchcard-detail.png`: one VouchCard section in detail, with the monthly trend.
- `vouch-1-impact.png`: the first step of vouching for a place.
- `vouch-5-recorded.png`: after a vouch (+350 points).
- `quest-1-identity.png`: the first step of the optional profile quest.
- `redeem-1-reward-detail.png`: a reward.
- `redeem-2-confirm.png`: confirming a redemption.
- `redeem-3-code.png`: the reward code the member shows at the counter, with a 15-minute timer.

How these map to the data: a place is a row in `data/shared/places.json`, its VouchCard is `data/impact/place_vouch_stats.json`, a reward is `data/shared/rewards.json`, and a code is what `POST /redemptions` returns from the mock API.
