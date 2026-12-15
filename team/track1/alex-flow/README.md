# Track 1 demo: Alex's journey and Clayton's digest

Fictional demonstration data. Nothing is sent: drafts only go to the mock API's POST /outbox.
1. From the repo root, start the mock API: `python mock-api/server.py` (http://127.0.0.1:8787).
2. In another terminal, from the repo root, run: `python team/track1/alex-flow/run_demo.py`
3. The script resets the clock, replays Alex's timeline, and prints key results (Python 3.9+, standard library only).
4. Open `team/track1/alex-flow/report.html` for the timeline, outbox drafts, preference check and digest.
5. Restart the server before each run so the in-memory assignments start empty.
