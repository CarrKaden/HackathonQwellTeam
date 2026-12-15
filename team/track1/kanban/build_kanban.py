"""Clayton's digest as a kanban board: one column per onboarding step, one card per person.

Run from the repo root:  python team/track1/kanban/build_kanban.py
Reads the same CSVs the mock API serves (/org/activation, /org/onboarding/status),
as of 2026-12-13, and writes team/track1/kanban/kanban.html (standalone).

Fictional demonstration data. Nothing is sent. Only first names and signup ids are shown,
no emails or phone numbers.
"""
import csv
import html
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
J = ROOT / "data" / "org-ops" / "volunteer-journey"
OUT = Path(__file__).resolve().parent / "kanban.html"
AS_OF = "2026-12-13"


def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


activation = {r["person_ref"]: r for r in rd(J / "activation_status.csv")}
onboard = {r["person_ref"]: r for r in rd(J / "onboarding_status.csv")}
first = {r["signup_id"]: r["first_name"] for r in rd(J / "signups.csv")}

# stuck_at (the step a person is waiting on) -> column. Order is the onboarding order.
COLUMNS = [
    ("welcome_reply", "1. Waiting for a welcome reply", "Signed up, nobody has replied yet"),
    ("agreement_signed", "2. Agreement not signed", "Reply sent, volunteer agreement still open"),
    ("workspace_invite", "3. Workspace invite missing", "Agreement signed, no invite sent"),
    ("first_task_offered", "4. No first task offered", "Set up, but no task offered yet"),
    ("first_task_done", "5. Task offered, not done", "Offered a task, not finished yet"),
    ("checkin", "6. Needs a check-in", "Did a first task, no check-in yet"),
    ("", "7. All steps done", "Completed the onboarding steps"),
]

# People a person has to look at, from the track README's planted cases (hard-coded, labelled).
README_FLAGS = {
    "SU-0044": "Business owner: belongs with the CRO",
    "SU-0047": "Wrote in Spanish, got an English reply",
    "SU-0042": "Remote only, was offered in-person",
    "SU-0031": "Needs a step-free site or remote work",
    "SU-0022": "Placed, no follow-up",
    "SU-0043": "Placed, no follow-up",
    "SU-0045": "Signed, never got the workspace invite",
}

cards = {k: [] for k, _, _ in COLUMNS}
paused, withdrawn = [], []
for ref, a in activation.items():
    o = onboard.get(ref)
    card = {
        "ref": ref,
        "name": first.get(ref, "?"),
        "status": a["status"],
        "days": int(o["stuck_for_days"]) if o and o["stuck_for_days"] else None,
        "touches": int(o["lead_touches"]) if o and o["lead_touches"] else 0,
        "note": o["stuck_note"] if o else "",
        "flags": [],
    }
    if ref in README_FLAGS:
        card["flags"].append(README_FLAGS[ref])
    if a["status"] == "withdrawn":
        withdrawn.append(card)
    elif a["status"] == "paused" or (o and o["stuck_at"] == "paused"):
        paused.append(card)
    else:
        key = o["stuck_at"] if o else None
        if key not in cards:
            raise SystemExit(f"{ref}: unexpected stage {key!r}")
        if key == "agreement_signed" and card["days"] is not None and card["days"] >= 12:
            card["flags"].append(f"Agreement unsigned {card['days']} days")
        if key == "welcome_reply":
            card["flags"].append("Never heard back")
        cards[key].append(card)

for lst in cards.values():
    lst.sort(key=lambda c: (-(c["days"] or 0), c["ref"]))

# Checks: counts must match the activation file (which /org/activation serves for this date).
counts = Counter(a["status"] for a in activation.values())
placed = sum(len(v) for v in cards.values()) + len(paused) + len(withdrawn)
assert placed == len(activation) == 84, (placed, len(activation))
assert (counts["active"], counts["inactive"], counts["never_activated"], counts["paused"], counts["withdrawn"]) == (14, 2, 65, 1, 2), counts

# Funnel from the date fields (how many reached each step).
rows = list(onboard.values())
funnel = [
    ("Signed up", len(activation)),
    ("Welcome reply", sum(1 for r in rows if r["welcome_reply_on"])),
    ("Agreement signed", sum(1 for r in rows if r["agreement_signed_on"])),
    ("Workspace invite", sum(1 for r in rows if r["workspace_invite_on"])),
    ("First task offered", sum(1 for r in rows if r["first_task_offered_on"])),
    ("First task done", sum(1 for r in rows if r["first_task_done_on"])),
    ("Check-in", sum(1 for r in rows if r["checkin_on"])),
]
top = funnel[0][1]

e = html.escape
CHIP = {"never_activated": ("Never activated", "#b45309"), "active": ("Active", "#15803d"),
        "inactive": ("Inactive", "#6b7280"), "paused": ("Paused", "#7c3aed"), "withdrawn": ("Withdrawn", "#6b7280")}


def card_html(c):
    label, color = CHIP[c["status"]]
    days = f'<span class="d">{c["days"]}d</span>' if c["days"] is not None else ""
    flags = "".join(f'<div class="flag">{e(f)}</div>' for f in c["flags"])
    touch = f'<span class="t">{c["touches"]} lead touch{"es" if c["touches"] != 1 else ""}</span>' if c["touches"] else ""
    cls = "card need" if c["flags"] else "card"
    return (f'<div class="{cls}" title="{e(c["note"])}"><div class="top"><b>{e(c["ref"])}</b> {e(c["name"])}{days}</div>'
            f'<div class="meta"><span class="chip" style="background:{color}">{label}</span>{touch}</div>{flags}</div>')


def column(title, sub, lst, extra=""):
    need = sum(1 for c in lst if c["flags"])
    badge = f'<span class="need-n">{need} need a person</span>' if need else ""
    body = "".join(card_html(c) for c in lst) or '<div class="empty">Nobody here</div>'
    return (f'<section class="col {extra}"><header><h3>{e(title)} <span class="n">{len(lst)}</span></h3>'
            f'<div class="sub">{e(sub)}</div>{badge}</header><div class="cards">{body}</div></section>')


funnel_html = "".join(
    f'<div class="f"><div class="bar" style="width:{max(4, round(100 * n / top))}%"></div>'
    f'<span>{e(lbl)}</span><b>{n}</b></div>' for lbl, n in funnel)
cols = "".join(column(t, s, cards[k]) for k, t, s in COLUMNS)
side = column("Paused", "Asked for no asks until ready", paused, "side") + column("Withdrawn", "Left the program", withdrawn, "side")
total_need = sum(1 for lst in cards.values() for c in lst if c["flags"]) + sum(1 for c in paused + withdrawn if c["flags"])

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Volunteer pipeline, as of {AS_OF}</title>
<style>
:root{{--bg:var(--background,#fff);--fg:var(--foreground,#1a1a1a);--mut:var(--muted-foreground,#6b7280);--bd:var(--border,#e2e2e2);--pri:var(--primary,#2f6fed)}}
*{{box-sizing:border-box}} body{{margin:0;padding:16px;font:13px/1.4 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg)}}
h1{{font-size:16px;margin:0 0 2px}} .sub{{color:var(--mut);font-size:12px}}
.top-note{{margin:4px 0 12px;color:var(--mut);font-size:12px}}
.summary{{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 14px}}
.kpi{{border:1px solid var(--bd);border-radius:8px;padding:6px 12px}} .kpi b{{font-size:18px;display:block}}
.funnel{{margin:6px 0 16px;max-width:560px}} .f{{position:relative;height:24px;margin:3px 0;display:flex;align-items:center;justify-content:space-between;padding:0 8px;border-radius:5px;overflow:hidden}}
.f .bar{{position:absolute;left:0;top:0;bottom:0;background:color-mix(in srgb,var(--pri) 22%,transparent);z-index:0}} .f span,.f b{{position:relative;z-index:1}}
.board{{display:flex;gap:10px;overflow-x:auto;padding-bottom:10px;align-items:flex-start}}
.col{{flex:0 0 210px;border:1px solid var(--bd);border-radius:10px;background:color-mix(in srgb,var(--fg) 3%,transparent)}}
.col header{{padding:8px 10px;border-bottom:1px solid var(--bd)}} .col h3{{margin:0;font-size:12.5px;display:flex;justify-content:space-between;gap:6px}}
.n{{background:var(--fg);color:var(--bg);border-radius:99px;padding:0 7px;font-size:11px;height:18px;line-height:18px}}
.need-n{{display:inline-block;margin-top:4px;font-size:11px;color:#b91c1c;font-weight:600}}
.cards{{padding:8px;display:flex;flex-direction:column;gap:6px;max-height:520px;overflow-y:auto}}
.card{{background:var(--bg);border:1px solid var(--bd);border-radius:8px;padding:6px 8px}} .card.need{{border-left:3px solid #dc2626}}
.top{{display:flex;gap:6px;align-items:baseline}} .d{{margin-left:auto;color:var(--mut);font-size:11px}}
.meta{{display:flex;gap:6px;align-items:center;margin-top:3px;flex-wrap:wrap}} .t{{color:var(--mut);font-size:11px}}
.chip{{color:#fff;font-size:10.5px;padding:1px 7px;border-radius:99px}}
.flag{{margin-top:4px;font-size:11px;color:#b91c1c}} .empty{{color:var(--mut);font-size:12px;padding:6px}}
.lane{{margin-top:6px;display:flex;gap:10px;flex-wrap:wrap}} .col.side{{flex:0 0 210px}}
h2{{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:14px 0 6px}}
</style></head><body>
<h1>Volunteer pipeline, as of {AS_OF}</h1>
<div class="top-note">Fictional demonstration data. Nothing is sent. Each card is a person (signup id and first name), sorted by days waiting on that step. Red cards need a person to step in. Hover a card for the note.</div>
<div class="summary">
<div class="kpi"><b>{counts['active']}</b>Active</div><div class="kpi"><b>{counts['inactive']}</b>Inactive</div>
<div class="kpi"><b>{counts['never_activated']}</b>Never activated</div><div class="kpi"><b>{counts['paused']}</b>Paused</div>
<div class="kpi"><b>{counts['withdrawn']}</b>Withdrawn</div><div class="kpi"><b>{total_need}</b>Need a person</div></div>
<div class="sub">Counts match <code>GET /org/activation?as_of={AS_OF}</code> (84 people). Active means a contribution in the last 90 days; the definition is in the volunteer-journey README.</div>
<h2>How far people got</h2><div class="funnel">{funnel_html}</div>
<h2>Where each person is waiting</h2><div class="board">{cols}</div>
<h2>Set aside</h2><div class="lane">{side}</div>
<div class="sub" style="margin-top:12px">Flags: "Never heard back" and "Agreement unsigned 12+ days" come from the data. The seven named cases (SU-0022, 31, 42, 43, 44, 45, 47) are hard-coded from the track README.</div>
</body></html>"""

OUT.write_text(page, encoding="utf-8")
print("wrote", OUT)

# Portable export: one row per person with stage, status, days waiting and why a person should look.
STAGE_LABEL = {k: t for k, t, _ in COLUMNS}
with open(OUT.parent / "pipeline.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["person_ref", "first_name", "activation_status", "stage", "days_waiting", "lead_touches",
                "needs_a_person", "why"])
    for key, lst in cards.items():
        for c in lst:
            w.writerow([c["ref"], c["name"], c["status"], STAGE_LABEL[key], c["days"] if c["days"] is not None else "",
                        c["touches"], "yes" if c["flags"] else "no", "; ".join(c["flags"])])
    for stage, lst in (("Paused", paused), ("Withdrawn", withdrawn)):
        for c in lst:
            w.writerow([c["ref"], c["name"], c["status"], stage, c["days"] if c["days"] is not None else "",
                        c["touches"], "yes" if c["flags"] else "no", "; ".join(c["flags"])])
print("wrote", OUT.parent / "pipeline.csv")
print("funnel:", funnel)
print("columns:", {k or "done": len(v) for k, v in cards.items()}, "paused", len(paused), "withdrawn", len(withdrawn), "need a person", total_need)
