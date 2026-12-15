"""QWELL Ops app: the gift log (minimum demo).

Run:  python app/server.py        then open http://127.0.0.1:8800
Standard library only. State lives in app/state/gifts.json (git-ignored).
"""
import csv
import io
import json
import os
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gifts as G  # noqa: E402

HERE = Path(__file__).resolve().parent
STATE = HERE / "state" / "gifts.json"
STATIC = HERE / "static"
PORT = int(os.environ.get("QWELL_APP_PORT", "8800"))
LOCK = threading.Lock()
EDITABLE = ("date", "donor", "amount", "purpose", "reference", "frequency")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"next": 1, "gifts": [], "log": []}


def save(db):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(db, indent=2))


def log(db, action, gift_id, detail=""):
    db["log"].append({"at": now(), "action": action, "gift": gift_id, "detail": detail})


def get(db, gid):
    return next((g for g in db["gifts"] if g["id"] == gid), None)


def summary(db):
    approved = [g for g in db["gifts"] if g["status"] == "approved"]
    return {
        "export_count": len(approved),
        "export_total": f"{sum(float(g['fields']['amount'] or 0) for g in approved):.2f}",
        "thank_yous": sum(1 for g in approved if g.get("thank_you")),
        "needs_review": sum(1 for g in db["gifts"] if g["status"] in ("pending", "duplicate")),
    }


def export_csv(db):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["gift_id", "date", "donor", "amount_usd", "frequency", "purpose", "reference",
                "approved_by", "approved_at", "source_text", "thank_you_draft"])
    for g in db["gifts"]:
        if g["status"] != "approved":
            continue
        f = g["fields"]
        w.writerow([g["id"], f["date"], f["donor"], f["amount"], f["frequency"], f["purpose"],
                    f["reference"], g["approved_by"], g["approved_at"], g["source"], g["thank_you"]])
    return buf.getvalue()


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json", extra=None):
        data = body if isinstance(body, bytes) else (
            body.encode() if isinstance(body, str) else json.dumps(body, indent=2).encode())
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/logo":
            return self._send(200, (HERE.parent / "brand" / "qwell-logo.png").read_bytes(), "image/png")
        if path == "/api/gifts":
            with LOCK:
                db = load()
                return self._send(200, {"gifts": db["gifts"], "summary": summary(db), "log": db["log"][-20:]})
        if path == "/api/export.csv":
            with LOCK:
                db = load()
                s = summary(db)
                return self._send(200, export_csv(db), "text/csv; charset=utf-8", {
                    "Content-Disposition": 'attachment; filename="qwell-gift-log.csv"',
                    "X-Export-Total": s["export_total"], "X-Export-Count": str(s["export_count"])})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        body = self._json()
        with LOCK:
            db = load()
            if parts == ["api", "parse"]:
                text = (body.get("text") or "").strip()
                if not text:
                    return self._send(400, {"error": "Paste a gift notice first."})
                p = G.parse_notice(text)
                gid = f"G-{db['next']:04d}"
                db["next"] += 1
                dup, reason = G.find_duplicate(p["fields"], db["gifts"])
                g = {"id": gid, "source": text, "fields": p["fields"], "spans": p["spans"],
                     "missing": p["missing"], "created_at": now(),
                     "status": "duplicate" if dup else "pending",
                     "duplicate_of": dup["id"] if dup else None, "duplicate_reason": reason,
                     "thank_you": "" if dup else G.thank_you(p["fields"]),
                     "thank_you_edited": False, "approved_by": "", "approved_at": ""}
                db["gifts"].append(g)
                log(db, "flagged_duplicate" if dup else "extracted", gid, reason)
                save(db)
                return self._send(201, {"gift": g, "summary": summary(db)})

            if parts == ["api", "reset"]:
                db = {"next": 1, "gifts": [], "log": []}
                save(db)
                return self._send(200, {"ok": True})

            if len(parts) == 4 and parts[:2] == ["api", "gifts"]:
                g = get(db, parts[2])
                if not g:
                    return self._send(404, {"error": "No such gift"})
                action = parts[3]
                if action == "edit":
                    if g["status"] == "approved":
                        return self._send(409, {"error": "Approved rows are locked. Reopen it first."})
                    for k in EDITABLE:
                        if k in body:
                            g["fields"][k] = str(body[k]).strip()
                    if "thank_you" in body and body["thank_you"] != g["thank_you"]:
                        g["thank_you"], g["thank_you_edited"] = body["thank_you"], True
                    elif not g["thank_you_edited"] and g["status"] != "duplicate":
                        g["thank_you"] = G.thank_you(g["fields"])
                    g["missing"] = [k for k in ("date", "donor", "amount", "reference") if not g["fields"][k]]
                    log(db, "edited", g["id"])
                elif action == "approve":
                    who = (body.get("approved_by") or "").strip()
                    if not who:
                        return self._send(400, {"error": "Add the name of the volunteer approving this."})
                    if g["status"] == "duplicate":
                        return self._send(409, {"error": f"Flagged as a duplicate of {g['duplicate_of']}. Discard it, or mark it as a separate gift first."})
                    if g["missing"]:
                        return self._send(409, {"error": "Fill in: " + ", ".join(g["missing"])})
                    dup, reason = G.find_duplicate(g["fields"], db["gifts"], exclude_id=g["id"])
                    if dup and not g.get("confirmed_separate"):
                        g.update(status="duplicate", duplicate_of=dup["id"], duplicate_reason=reason, thank_you="")
                        log(db, "flagged_duplicate", g["id"], reason)
                        save(db)
                        return self._send(409, {"error": reason + ". Flagged for review.", "gift": g})
                    g.update(status="approved", approved_by=who, approved_at=now())
                    log(db, "approved", g["id"], who)
                elif action == "reopen":
                    g.update(status="pending", approved_by="", approved_at="")
                    log(db, "reopened", g["id"])
                elif action == "discard":
                    g.update(status="discarded", thank_you="")
                    log(db, "discarded", g["id"], g.get("duplicate_reason", ""))
                elif action == "separate":
                    if g["status"] != "duplicate":
                        return self._send(409, {"error": "Only a flagged duplicate can be marked separate."})
                    g.update(status="pending", confirmed_separate=True, thank_you=G.thank_you(g["fields"]))
                    log(db, "marked_separate", g["id"], body.get("note", ""))
                else:
                    return self._send(404, {"error": "Unknown action"})
                save(db)
                return self._send(200, {"gift": g, "summary": summary(db)})
        self._send(404, {"error": "not found"})


if __name__ == "__main__":
    print(f"QWELL Ops app on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
