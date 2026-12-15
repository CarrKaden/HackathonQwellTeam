"""One command that builds every Track 1 page and the hub that connects them.

Run from the repo root:  python team/track1/build_all.py
Needs Python 3.9+ and nothing else. It starts the mock API itself, replays Alex's weeks,
builds Clayton's board and the January measures, writes team/track1/index.html, and stops the server.
Nothing is sent anywhere. All data is fictional.
"""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "http://127.0.0.1:8787"


def up():
    try:
        urllib.request.urlopen(BASE + "/health", timeout=1).read()
        return True
    except Exception:
        return False


def run(args):
    print("->", " ".join(str(a) for a in args))
    r = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"step failed: {args}")


def main():
    if up():
        raise SystemExit("A mock API is already running on port 8787. Stop it first so Alex's run starts clean.")
    server = subprocess.Popen([sys.executable, str(ROOT / "mock-api" / "server.py")], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            if up():
                break
            time.sleep(0.2)
        else:
            raise SystemExit("mock API did not start")
        run([HERE / "alex-flow" / "run_demo.py"])
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
    run([HERE / "kanban" / "build_kanban.py"])
    run([HERE / "measures" / "build_measures.py"])
    write_hub()
    print("\nDone. Open", HERE / "index.html")


TABS = [
    ("gift", "1. Gift notices", "gift-notice/index.html", "Paste a notice, approve it, export a CSV. A repeat is blocked."),
    ("alex", "2. Alex's weeks", "alex-flow/report.html", "Offer, time drop, follow-up, thanks, preference check."),
    ("board", "3. Pipeline board", "kanban/kanban.html", "Clayton's digest: who is waiting on which step."),
    ("measures", "4. January measures", "measures/measures.html", "What QWELL measures to see if this helps."),
]


def write_hub():
    buttons = "".join(f'<button data-i="{i}" class="{"on" if i == 0 else ""}">{t}<small>{d}</small></button>'
                      for i, (_, t, _, d) in enumerate(TABS))
    frames = "".join(f'<iframe src="{u}" title="{t}" class="{"on" if i == 0 else ""}"></iframe>'
                     for i, (_, t, u, _) in enumerate(TABS))
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>QWELL volunteer operations, Track 1</title><style>
:root{{--bg:var(--background,#fff);--fg:var(--foreground,#1a1a1a);--mut:var(--muted-foreground,#6b7280);--bd:var(--border,#e2e2e2);--pri:var(--primary,#2f6fed)}}
*{{box-sizing:border-box}} body{{margin:0;font:14px/1.4 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg)}}
header{{padding:12px 16px 0}} h1{{font-size:16px;margin:0}} .n{{color:var(--mut);font-size:12px;margin:2px 0 10px}}
nav{{display:flex;gap:6px;padding:0 16px;flex-wrap:wrap}}
button{{flex:1 1 180px;text-align:left;border:1px solid var(--bd);background:var(--bg);color:var(--fg);border-radius:8px;padding:8px 10px;cursor:pointer;font:inherit;font-weight:600}}
button small{{display:block;font-weight:400;color:var(--mut);font-size:11.5px;margin-top:2px}} button.on{{border-color:var(--pri);box-shadow:inset 0 -3px 0 var(--pri)}}
iframe{{display:none;width:100%;height:1500px;border:0;margin-top:8px}} iframe.on{{display:block}}
</style></head><body>
<header><h1>QWELL volunteer operations: from signup to a reason to return</h1>
<div class="n">Fictional demonstration data. Nothing is sent. A person approves every message.</div></header>
<nav>{buttons}</nav>{frames}
<script>
var b=document.querySelectorAll('button'),f=document.querySelectorAll('iframe');
b.forEach(function(x){{x.addEventListener('click',function(){{var i=+x.dataset.i;
b.forEach(function(y,j){{y.classList.toggle('on',i===j);f[j].classList.toggle('on',i===j)}})}})}});
</script></body></html>"""
    (HERE / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
