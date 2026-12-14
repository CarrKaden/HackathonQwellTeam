# Reward redemption rules

These are the rules the QWELL team agreed on its call of December 7, 2026, written out so a team can build against them. The second half lists the questions the call left open. A prototype can answer one of them, as long as it says which rule it changes.

## The rules

### 1. Tapping "I'm redeeming it now" uses the reward

Before the tap, the app asks the member to confirm that they're at the store and ready to order. Once they confirm, the points are spent and the reward counts as used, whether or not staff ever enter the code. The confirm prompt is the guard against an accidental tap, so it should say plainly that the reward will be used.

### 2. The 15-minute window is counted on the phone

The window starts at the tap and lasts 15 minutes. The phone counts it and shows a visible timer, so a member who leaves the screen can find the code again at the counter with the time left. The POS clock is never used, because it may be wrong. In the mock API the server keeps the same expiry time, so a code used after its window gets `410 expired`.

### 3. Single use

Every code works once. A second attempt is refused, and staff see when the code was used (mock API: `409 already_used`). A pool code is issued once and never reissued, even when the member doesn't come in, so an issued code that's never entered is simply spent. `code_pools.csv` has one of these on purpose.

### 4. What staff see

Staff see the code, the reward's title and description, its status, and either the time left or the time it was used. They never see anything about the member: no name, email, phone number, member ID, points balance or redemption history. Pool codes carry no member identity either, in the data or in the mock API. The business gets its numbers from the monthly partner report, where counts from 1 to 4 are withheld.

### 5. Offline counters and counters without wifi

The reward is used at the tap, which happens on the member's phone over its own data connection, and the timer runs on the phone. So a counter with no internet can still honor a code. Staff check the code and the running timer on the member's phone and write the code, and nothing else, on a tally sheet or in the POS's note field to enter later. A QR verify link needs a connection, so a place that scans QR codes falls back to reading the code. A pool code typed into a POS that is offline is only as single-use as the POS's own offline mode, so QWELL marks it used when the POS reconnects or when its export is read.

## The three ways a code reaches a business

- **In-app code shown at the counter.** The member shows the `QW-` code and its timer. Staff check it on QWELL's staff page (`GET /staff/places/{place_id}/codes/{code}`, then `POST .../redeem`) or, offline, by eye. It works everywhere, and it's the only method for a plain cash register.
- **Pre-made pool code typed by staff.** For a POS that can only accept discount codes it already knows, QWELL makes a pool of single-use codes ahead of time in the POS's format. When a member taps redeem, the app takes the next unused code from the pool and shows it with the timer, and staff type it into the POS's discount field. This is the method for full-service restaurants where a server or manager enters the discount at a card terminal.
- **QR scan.** The member's QR opens a verify link that checks the code and marks it used. The team has done this before: a unique QR code opens a link, which calls a server that verifies the code and updates both the business and the backend.

Codes follow the app's rules wherever they go: the alphabet `23456789ABCDEFGHJKLMNPQRSTUVWXYZ` (no 0, O, 1 or I), with the blocked-word list from `tools/generate_data.py` applied. A POS that takes numbers only gets codes made from the digits in that alphabet, 2 to 9.

## Open questions

- **A member who taps redeem and doesn't show up.** The rule says the reward is used at the tap. Should the points come back if the window passes and the code was never entered? A refund would need QWELL to know the code wasn't used, which a pool code typed into a POS only reveals when the POS's records are read. If points aren't refunded, should the app warn the member more strongly before the tap? Each no-show also uses up one of the business's limited stock.
- **A bug that fires a redemption early.** An accidental tap, a double tap or an app bug could start the window before the member is at the store. How does support restore points without a way to tell a bug from a no-show? Checking the member's location would settle it, but precise location is something the privacy rules forbid collecting.
- **POS integration order.** Each POS integration is a roadmap item that costs dev time, so the plan is to start with whichever POS has the most market share among the businesses QWELL is targeting. Among this pack's 40 fictional partners, Square has 13, Toast 10 and Clover 6 (see `pos_capabilities.csv`). The real order depends on which businesses count: partners already signed, or prospects too, and `businesses.csv` has no POS field for prospects. The team is checking a Toast developer account now.
- **The window at a sit-down restaurant.** The server may take the card away for several minutes, and a tab at a bar can stay open for hours. When should the member tap so the code is entered within 15 minutes?
- **Keeping pools stocked.** Who loads a pool into each POS, who tops it up, and what happens when a pool runs out during a rush? At a chain, head office may need days to load a new batch.
