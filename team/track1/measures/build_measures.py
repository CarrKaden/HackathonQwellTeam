"""January measures page for Track 1, read from data/org-ops/volunteer-journey/baseline.json.

Run from the repo root:  python team/track1/measures/build_measures.py
Writes team/track1/measures/measures.html.

Every figure comes from baseline.json (computed from the pack's files as of 2026-12-13) or from the
Alex demo run. Planning estimates are labelled as estimates. Nothing here is a QWELL result.
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
B = json.loads((ROOT / "data" / "org-ops" / "volunteer-journey" / "baseline.json").read_text(encoding="utf-8"))
OUT = Path(__file__).resolve().parent / "measures.html"
e = html.escape

m = {x["measure"]: x for x in B["january_measures"]}
first_task = m["Share completing a first task within seven days"]["value_in_this_data"]
repeat = m["Repeat contributions"]["value_in_this_data"]
unassigned = m["Unassigned signups"]["value_in_this_data"]
touches = m["How often the lead had to intervene"]["value_in_this_data"]
t_first = m["Time to first useful action"]["value_in_this_data"]
est = B["estimates_unverified"]["leadership_minutes_per_10_signups"]["value"]
per_signup = B["estimates_unverified"]["minutes_per_signup_by_hand"]["value"]
median_days_first_task = B["computed_from_data"]["median_days_to_first_task"]
as_of = B["as_of"]

assert first_task["numerator"] == 5 and first_task["denominator"] == 77
assert unassigned["count"] == 48 and touches["lead_touches"] == 135


def pct(x):
    return f"{round(100 * x, 1)}%"


rows = [
    ("Time to first useful action",
     f"{t_first['median_days']:g} days (median)",
     "Days from signup to the first reply, for website signups that got one (welcome_reply_on).",
     "Today in the data. In the Alex demo the first offer is drafted the same day as the signup, but a person still approves it, so it is a draft time, not a sent time."),
    ("Leadership minutes per 10 signups",
     f"{est} minutes (planning estimate)",
     "Minutes leads spend per 10 website signups.",
     "Unverified: QWELL hasn't timed this work. Measure it in the January pilot. The prototype's claim is that most of those minutes become approvals of drafts, and the lead's time goes to the exceptions on the board."),
    ("Share completing a first task within 7 days",
     f"{pct(first_task['share'])} ({first_task['numerator']} of {first_task['denominator']})",
     "People who signed up at least 7 days before the as-of date (withdrawn excluded) whose first contribution came within 7 days.",
     "Today in the data. This is the main January measure."),
    ("Repeat contributions",
     f"{pct(repeat['share'])} ({repeat['numerator']} of {repeat['denominator']})",
     "People with 2 or more contributions, out of people with at least 1.",
     "Today in the data."),
    ("Unassigned signups",
     f"{unassigned['count']} of {unassigned['of_signups']}",
     "Website signups with status new or contacted that haven't been offered a first task.",
     "Today in the data."),
    ("How often the lead had to step in",
     f"{touches['lead_touches']} touches across {touches['people']} people ({touches['per_person']} per person)",
     "Sum of lead_touches in onboarding_status.csv: replies, reminders, task offers and check-ins done by hand.",
     "Today in the data."),
]

body = "".join(
    f"<tr><td><b>{e(a)}</b></td><td class=v>{e(b)}</td><td>{e(c)}</td><td class=s>{e(d)}</td></tr>" for a, b, c, d in rows)

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>January measures</title><style>
:root{{--bg:var(--background,#fff);--fg:var(--foreground,#1a1a1a);--mut:var(--muted-foreground,#6b7280);--bd:var(--border,#e2e2e2)}}
body{{margin:0;padding:16px;font:13px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg)}}
h1{{font-size:16px;margin:0 0 4px}} .n{{color:var(--mut);font-size:12px;margin:0 0 12px}}
table{{border-collapse:collapse;width:100%}} th,td{{text-align:left;vertical-align:top;border-top:1px solid var(--bd);padding:8px 10px}}
th{{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--mut);border-top:0}} .v{{font-weight:600;white-space:nowrap}} .s{{color:var(--mut)}}
.box{{border:1px solid var(--bd);border-radius:8px;padding:10px 12px;margin-top:14px}}
</style></head><body>
<h1>January measures, as of {e(as_of)}</h1>
<p class="n">Fictional demonstration data, not QWELL's real figures. Values come from baseline.json, computed from the pack's files. Planning estimates are labelled and unverified.</p>
<table><tr><th>Measure</th><th>Value now</th><th>Definition</th><th>Note</th></tr>{body}</table>
<div class="box"><b>How to collect these in January without extra volunteer work.</b><br>
Every measure above comes from files the process already writes: signups, onboarding status with dates, and the lead-touch count.
For leadership minutes, the lead notes the minutes spent each time they step in. The board's "needs a person" count shows where.<br><br>
<b>What would count as success after four weeks.</b> A higher share finishing a first task within 7 days than the
{pct(first_task['share'])} above, fewer unassigned signups than {unassigned['count']} of {unassigned['of_signups']}, and
fewer lead touches per person than {touches['per_person']}. These are targets to set with QWELL, not results.</div>
<p class="n">Other numbers from the same file: {per_signup} minutes per signup by hand (estimate), and a median of {median_days_first_task:g} days from signup to a first task for the {B['computed_from_data']['people_with_a_first_task']} people who did one.</p>
</body></html>"""

OUT.write_text(page, encoding="utf-8")
print("wrote", OUT)
