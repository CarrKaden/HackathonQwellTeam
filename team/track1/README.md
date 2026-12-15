# Track 1: Modern Organization Operations

Fictional demonstration data. Nothing is sent. A person approves every message.

One command builds everything, from the repo root (Python 3.9+ and Node 18+ for the optional test; nothing to install):

```
python tools/check_data.py            # exit code 0 means the data is intact
python team/track1/build_all.py       # starts the mock API, builds all pages, stops the API
```

Then open `team/track1/index.html`. It has four tabs:

1. **Gift notices** (`gift-notice/`): paste a notice, approve the row, export a CSV with a thank-you draft. A repeat is flagged and not added twice. `node team/track1/gift-notice/test.mjs` runs its tests.
2. **Alex's weeks** (`alex-flow/`): offer, availability drop, follow-up, thanks and the preference check, through the mock API.
3. **Pipeline board** (`kanban/`): Clayton's digest, one column per onboarding step, with `pipeline.csv` as the export.
4. **January measures** (`measures/`): the measures from `baseline.json`.

See `SUBMISSION.md` in the repo root for cost, pause steps, owners and the January measure.
