"""Gift notice parsing, duplicate detection and thank-you drafts.

Everything here runs locally with the Python standard library: no model call,
no API key, $0 per gift. Each extracted field keeps the exact span of source
text it came from, so a volunteer can check it against the notice.
"""
import re
from datetime import datetime

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}
MONTH_RE = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"

DATE_PATTERNS = [
    re.compile(rf"\b(?P<mon>{MONTH_RE})\s+(?P<day>\d{{1,2}}),?\s+(?P<year>\d{{4}})", re.I),
    re.compile(r"\b(?P<year>\d{4})-(?P<mon>\d{2})-(?P<day>\d{2})\b"),
    re.compile(r"\b(?P<mon>\d{1,2})/(?P<day>\d{1,2})/(?P<year>\d{4})\b"),
]
AMOUNT_RE = re.compile(r"\$\s?(?P<num>\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+(?:\.\d{2})?)")
REF_RE = re.compile(
    r"\b(?:gift\s+)?(?:reference|ref\.?|reference\s+(?:no\.?|number|#)|confirmation|receipt)\s*[:#]?\s*(?P<ref>[A-Z0-9][A-Z0-9-]{2,})",
    re.I)
DONOR_LABEL_RE = re.compile(r"^\s*(?:donor|from|name)\s*:\s*(?P<v>.+?)\s*$", re.I | re.M)
DONOR_SENTENCE_RE = re.compile(
    r"(?:^|[.\n]\s*)(?P<v>[A-Z][\w&'’.\- ]{1,80}?)\s+(?:gave|donated|contributed|sent|gifted)\b")
PURPOSE_LABEL_RE = re.compile(r"^\s*(?:purpose|designation|fund|note)\s*:\s*(?P<v>.+?)\s*$", re.I | re.M)
PURPOSE_SENTENCE_RE = re.compile(r"\$[\d,.]+(?:\s*\([^)]*\))?\s+(?:to|for|toward|towards)\s+(?P<v>[^.\n]+)", re.I)
FREQ_RE = re.compile(r"\((?P<v>monthly|weekly|annual|yearly|quarterly)\)|\b(?P<w>monthly|recurring)\b", re.I)


def _span(m, group):
    return [m.start(group), m.end(group)]


def _parse_date(text):
    for pat in DATE_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        mon = m.group("mon")
        if mon.isdigit():
            month = int(mon)
        else:
            key = mon.lower().rstrip(".")
            month = next((v for k, v in MONTHS.items() if k.startswith(key[:3])), None)
        try:
            d = datetime(int(m.group("year")), month, int(m.group("day")))
        except (TypeError, ValueError):
            continue
        return d.strftime("%Y-%m-%d"), [m.start(), m.end()]
    return "", None


def parse_notice(text):
    """Return {'fields': {...}, 'spans': {...}, 'missing': [...]} for one notice."""
    fields, spans = {}, {}

    fields["date"], spans["date"] = _parse_date(text)

    m = AMOUNT_RE.search(text)
    fields["amount"] = f"{float(m.group('num').replace(',', '')):.2f}" if m else ""
    spans["amount"] = [m.start(), m.end()] if m else None

    m = DONOR_LABEL_RE.search(text) or DONOR_SENTENCE_RE.search(text)
    fields["donor"] = m.group("v").strip() if m else ""
    spans["donor"] = _span(m, "v") if m else None
    # A sentence like "Dec 10, 2026. Juniper Circle gave" must not keep the date.
    if fields["donor"] and spans["date"] and spans["donor"][0] < spans["date"][1] <= spans["donor"][1]:
        fields["donor"] = ""
        spans["donor"] = None

    m = PURPOSE_LABEL_RE.search(text) or PURPOSE_SENTENCE_RE.search(text)
    if m:
        purpose = m.group("v").strip().rstrip(".")
        fields["purpose"], spans["purpose"] = purpose, _span(m, "v")
    else:
        fields["purpose"], spans["purpose"] = "", None

    m = REF_RE.search(text)
    fields["reference"] = m.group("ref").upper() if m else ""
    spans["reference"] = _span(m, "ref") if m else None

    m = FREQ_RE.search(text)
    fields["frequency"] = (m.group("v") or m.group("w")).lower() if m else "one-time"
    if fields["frequency"] == "recurring":
        fields["frequency"] = "monthly"

    missing = [k for k in ("date", "donor", "amount", "reference") if not fields[k]]
    return {"fields": fields, "spans": spans, "missing": missing}


def fingerprint(fields):
    return "|".join([fields.get("date", ""), fields.get("donor", "").strip().lower(),
                     fields.get("amount", "")])


def find_duplicate(fields, gifts, exclude_id=None):
    """Return (gift, reason) for the first live gift this one repeats, or (None, '')."""
    ref = fields.get("reference", "").strip().upper()
    fp = fingerprint(fields)
    for g in gifts:
        if g["id"] == exclude_id or g["status"] in ("duplicate", "discarded"):
            continue
        if ref and g["fields"].get("reference", "").strip().upper() == ref:
            return g, f"Same gift reference {ref} as {g['id']}"
        if fields.get("date") and fields.get("donor") and fields.get("amount") and fingerprint(g["fields"]) == fp:
            return g, f"Same date, donor and amount as {g['id']}"
    return None, ""


def money(amount):
    try:
        v = float(amount)
    except (TypeError, ValueError):
        return "$?"
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def thank_you(fields):
    """A short, editable thank-you in QWELL's voice. Uses only what the notice says."""
    donor = fields.get("donor") or "friend"
    amount = money(fields.get("amount"))
    purpose = fields.get("purpose", "").strip()
    monthly = fields.get("frequency") == "monthly"
    gift = f"your {amount} monthly gift" if monthly else f"your gift of {amount}"
    if purpose:
        line2 = f"We've recorded it for {purpose}, just as you asked."
    else:
        line2 = "It goes where QWELL needs it most right now."
    return (
        f"Hi {donor},\n\n"
        f"Thank you for {gift}. {line2} "
        f"We'll write again to tell you what it made possible.\n\n"
        f"With thanks,\nThe QWELL Community Foundation team\n\n"
        f"You're getting this because you gave to QWELL. "
        f"Reply STOP and we won't send you thank-you notes again."
    )
