*Optional side challenge. It sits alongside the four tracks. Take it on if your team finishes early, or if your [Privacy-First by Design](../4-privacy-first/) work on counter codes leads here.*

# Side challenge: reward redemption at partner businesses

**How can a GREATER member redeem a reward at any partner business, whatever register or card terminal it uses, without the business learning who they are?**

**User:** The person at a partner business who honors the reward. That might be a cashier at a counter, or a server or manager at a card terminal in a sit-down restaurant. Behind them is QWELL's CTO, who has to decide which POS integration to build first.

## The problem today

The Executive Director called reward redemption "one of the big scary hurdles this month", and the January beta of reward flows depends on it. Today a member gets a `QW-` code with a 15-minute timer, and staff tap "Mark redeemed" on the member's phone. Partners use Square, Toast, Clover and other systems, and a few have only a cash register. At a full-service chain the guest never sees the POS: the server takes the card to a terminal, so a server or manager has to type a discount code, and that POS accepts only codes it already knows. Some counters have no internet, and staff change often. Any friction for the business is a problem, and every POS integration costs development time, so QWELL has to choose the order.

## One workflow to demo by 8:15

A member taps "I'm redeeming it now", confirms they're at the store, and the timer starts on the phone. Pick two places with different setups, such as a partner from `place_methods.csv` and a restaurant from `restaurant_cases.csv`. Staff redeem the reward by typing a pool code at a card terminal or by scanning a QR. Then try the same code again and show it's refused, and show a code used after its window being refused. Show the fallback at a counter with no internet. All the way through, show what staff see and that it reveals nothing about the member. The rules agreed on the team's December 7 call are in `redemption_rules.md`; if your design changes one, say which and why.

**Available:**

- [`data/redemption/`](../../data/redemption/README.md): the agreed rules and open questions (`redemption_rules.md`), what each POS is assumed to support (`pos_capabilities.csv`, unverified: check it against each vendor's developer documentation), six fictional sit-down restaurants (`restaurant_cases.csv`), a suggested method for each of the 40 partners (`place_methods.csv`) and 22 pools of pre-made single-use codes (`code_pools.csv`), with one voided code and one that was issued and never used.
- Core files: [`data/privacy/pos_profiles.csv`](../../data/privacy/pos_profiles.csv) (what each partner has at the counter), [`data/privacy/redemptions.csv`](../../data/privacy/redemptions.csv) (a year of `QW-` codes, for rush-hour load; keep `member_ref` on your machine), [`data/shared/places.json`](../../data/shared/places.json), [`data/shared/rewards.json`](../../data/shared/rewards.json) and the redeem screens in [`assets/screens/`](../../assets/screens/).
- Mock API: `GET /redemption/pos-capabilities`, `GET /redemption/places/{place_id}/method`, `GET /redemption/restaurant-cases`, `GET /redemption/pools/{pool_id}` (counts only), `POST /redemption/pools/{pool_id}/issue` and `POST /redemption/pools/{pool_id}/use`. The core in-app code routes are `POST /redemptions` and `GET /staff/places/{place_id}/codes/{code}` with `POST .../redeem`. Track 4's [Challenge A](../../briefs/04-privacy-first-by-design.md) covers anonymous counter codes, if you want to build on it.

**Out of scope:** Connecting to a live POS or a real merchant account (if you try a vendor's developer tools, use the sandbox or test mode only), real payments, storing anything that ties a member to a code, checking a member's location to confirm they're at the store, or redesigning the app beyond the redeem screens.

**January measure:** In the beta, the share of redemptions that go through on the first try, seconds per redemption at the counter, how often a code is refused for the right reason compared with by mistake, and how many partners can redeem with no new hardware.
