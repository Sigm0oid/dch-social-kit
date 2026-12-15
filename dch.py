#!/usr/bin/env python3
"""dch.py - Dublin City Handball social media post generator.

Zero dependencies (Python 3.8+). PNG export needs Google Chrome / Chromium.

    python dch.py render posts/match-men.json                 # default style
    python dch.py render posts/*.json --style spray --png     # one style, PNGs
    python dch.py render posts/result-women.json --style all  # every style
    python dch.py quick match-men --opponent Kelvinside --date "SAT 21.02" \
        --time 10:00 --venue Glasgow --photo photos/sample-player.jpg --png
    python dch.py new hiring            # print a JSON skeleton to fill in
    python dch.py gallery               # every example x every style -> out/gallery.html
    python dch.py styles                # list styles
    python dch.py types                 # list post types + fields

Python API:

    from dch import render
    render({"type": "result-men", "opponent": "DIHC", "score": "27-35"}, style="torn", png=True)
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "kit"
OUT = ROOT / "out"
DEFAULT_STYLE = "torn"
CLUB = {
    "name": "DUBLIN CITY HANDBALL",
    "short": "DCH",
    "handle": "@dublincityhandball",
    "logo": "assets/logo.png",
}
SIZES = {"feed": (1080, 1350), "square": (1080, 1080), "story": (1080, 1920)}

# ---------------------------------------------------------------- post types
# Each type: fields (name -> help) and a builder that returns the inner HTML.
# All builders only use these semantic classes, styles do the rest:
#   .kicker .tag .title .sub .text .score .vs .meta .meta > span .cta

TYPES: dict[str, dict] = {}


def post_type(name, **fields):
    def deco(fn):
        TYPES[name] = {"fields": fields, "build": fn}
        return fn
    return deco


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def lines(items) -> str:
    """Accept list or newline-separated string."""
    if not items:
        return ""
    if isinstance(items, str):
        items = items.split("\n")
    items = [x for x in items if x and str(x).strip()]
    return "".join(f"<span>{e(x)}</span>" for x in items)


def _match(p, gender):
    comp = " · ".join(x for x in [p.get("competition"), p.get("stage")] if x)
    return f"""
<div class="kicker">{e(p.get('kicker') or comp or 'MATCHDAY')}</div>
<div class="tag">{e(p.get('tag') or gender)}</div>
<h1 class="title">{e(p.get('home') or CLUB['short'])}<br><span class="vs">{e(p.get('vs') or 'VS')}</span> {e(p.get('opponent','?'))}</h1>
<div class="meta">{lines([p.get('date'), p.get('time'), p.get('venue')])}</div>
{f'<div class="text">{e(p["note"])}</div>' if p.get('note') else ''}
"""


def _result(p, gender):
    score = str(p.get("score", "0-0")).replace("-", "–").replace(" ", "")
    outcome = p.get("outcome") or ""
    return f"""
<div class="kicker">{e(p.get('kicker') or 'FULL TIME')}</div>
<div class="tag">{e(p.get('tag') or gender)}</div>
<div class="score">{e(score)}</div>
<h1 class="title sm">{e(p.get('home') or CLUB['short'])} <span class="vs">{e(p.get('vs') or 'VS')}</span> {e(p.get('opponent','?'))}</h1>
<div class="meta">{lines([outcome, p.get('competition'), p.get('date'), p.get('venue')])}</div>
{f'<div class="text">{e(p["note"])}</div>' if p.get('note') else ''}
"""


MATCH_FIELDS = dict(opponent="Opponent name", competition="e.g. CELTIC CUP", stage="e.g. SEMI FINAL",
                    date="e.g. SAT 21.02", time="e.g. 10:00", venue="e.g. GLASGOW", note="optional line")
RESULT_FIELDS = dict(opponent="Opponent name", score="e.g. 27-35 (DCH first)", outcome="WIN / LOSS / DRAW (optional)",
                     competition="optional", date="optional", venue="optional", note="optional line")


@post_type("match-men", **MATCH_FIELDS)
def _(p): return _match(p, "MEN")


@post_type("match-women", **MATCH_FIELDS)
def _(p): return _match(p, "WOMEN")


@post_type("result-men", **RESULT_FIELDS)
def _(p): return _result(p, "MEN")


@post_type("result-women", **RESULT_FIELDS)
def _(p): return _result(p, "WOMEN")


@post_type("announcement", title="Big headline (use \\n for line breaks)", body="1-2 short sentences",
           date="optional", time="optional", place="optional", cta="optional call to action")
def _(p):
    return f"""
<div class="kicker">{e(p.get('kicker') or 'ANNOUNCEMENT')}</div>
<h1 class="title">{e(p.get('title','TITLE')).replace(chr(10),'<br>')}</h1>
{f'<div class="text">{e(p["body"])}</div>' if p.get('body') else ''}
<div class="meta">{lines([p.get('date'), p.get('time'), p.get('place')])}</div>
{f'<div class="cta">{e(p["cta"])}</div>' if p.get('cta') else ''}
"""


@post_type("hiring", role="e.g. PLAYERS / COACH / GOALKEEPER", team="e.g. MEN'S TEAM / WOMEN'S TEAM",
           body="what you're looking for", requirements="list or newline-separated", contact="DM / email", cta="optional")
def _(p):
    return f"""
<div class="kicker">{e(p.get('kicker') or "WE'RE RECRUITING")}</div>
<div class="tag">{e(p.get('team','TEAM'))}</div>
<h1 class="title">{e(p.get('role','PLAYERS')).replace(chr(10),'<br>')}<br><span class="vs">WANTED</span></h1>
{f'<div class="text">{e(p["body"])}</div>' if p.get('body') else ''}
<div class="meta">{lines(p.get('requirements'))}</div>
<div class="cta">{e(p.get('cta') or p.get('contact') or 'DM US')}</div>
"""


@post_type("post", title="headline", body="free text", meta="list or newline-separated small lines", cta="optional")
def _(p):
    return f"""
{f'<div class="kicker">{e(p["kicker"])}</div>' if p.get('kicker') else ''}
{f'<div class="tag">{e(p["tag"])}</div>' if p.get('tag') else ''}
<h1 class="title">{e(p.get('title','')).replace(chr(10),'<br>')}</h1>
{f'<div class="text">{e(p["body"])}</div>' if p.get('body') else ''}
<div class="meta">{lines(p.get('meta'))}</div>
{f'<div class="cta">{e(p["cta"])}</div>' if p.get('cta') else ''}
"""


COMMON_FIELDS = dict(type="one of: " + ", ".join(TYPES), style="see `dch.py styles` (default torn)",
                     photo="path to a photo (relative to repo root) or empty",
                     focus="photo focal point: center | top | bottom | '60% 20%'",
                     size="feed (1080x1350) | square | story", kicker="overrides the small top label",
                     tag="overrides the MEN/WOMEN tag", name="output file name (optional)")

# ---------------------------------------------------------------- styles


def styles() -> list[str]:
    return sorted(p.stem for p in (KIT / "styles").glob("*.css"))


def style_meta(style: str) -> str:
    """First CSS comment line = description."""
    txt = (KIT / "styles" / f"{style}.css").read_text()
    if txt.startswith("/*"):
        return txt[2:txt.index("*/")].strip().splitlines()[0]
    return ""

# ---------------------------------------------------------------- rendering


def build_html(p: dict, style: str, inline_assets=False) -> str:
    t = p.get("type", "post")
    if t not in TYPES:
        sys.exit(f"unknown type '{t}'. Types: {', '.join(TYPES)}")
    if style not in styles():
        sys.exit(f"unknown style '{style}'. Styles: {', '.join(styles())}")
    size = p.get("size", "feed")
    w, h = SIZES.get(size, SIZES["feed"])
    photo = p.get("photo") or ""
    focus = {"center": "50% 50%", "top": "50% 15%", "bottom": "50% 85%"}.get(p.get("focus", "center"), p.get("focus", "50% 50%"))
    css = (KIT / "base.css").read_text() + "\n" + (KIT / "styles" / f"{style}.css").read_text()

    def asset(path: str) -> str:
        """Absolute file URL so HTML works from anywhere; inline as data URI for portable HTML."""
        ap = (ROOT / path).resolve()
        if inline_assets and ap.exists():
            import base64, mimetypes
            mt = mimetypes.guess_type(str(ap))[0] or "application/octet-stream"
            return f"data:{mt};base64," + base64.b64encode(ap.read_bytes()).decode()
        return ap.as_uri()

    css = css.replace("url(assets/", f"url({(ROOT / 'assets').as_uri()}/")
    classes = f"post type-{t} size-{size} {'has-photo' if photo else 'no-photo'} gender-{(p.get('tag') or '').lower() or ('women' if 'women' in t else 'men')}"
    photo_html = f'<div class="photo"><img src="{asset(photo)}" alt=""></div>' if photo else ""
    inner = TYPES[t]["build"](p)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(t)} · {e(style)}</title>
<style>{css}</style></head>
<body style="margin:0;background:#111"><div class="{classes}" style="--w:{w}px;--h:{h}px;--focus:{focus}">
  {photo_html}
  <div class="fx fx1"></div><div class="fx fx2"></div><div class="fx fx3"></div>
  <header class="top"><span class="club">{e(CLUB['name'])}</span><img class="logo" src="{asset(CLUB['logo'])}" alt=""></header>
  <main class="body">{inner}</main>
  <footer class="bottom"><span>{e(CLUB['handle'])}</span><span class="stamp">{e(p.get('stamp') or CLUB['short'])}</span></footer>
</div></body></html>"""


def find_chrome() -> str | None:
    cands = [os.environ.get("CHROME"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    for c in cands:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    return None


def to_png(html_path: Path, png_path: Path, size: tuple[int, int]) -> bool:
    chrome = find_chrome()
    if not chrome:
        print("  ! Chrome not found; set CHROME=/path/to/chrome for PNG export", file=sys.stderr)
        return False
    w, h = size
    cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
           f"--window-size={w},{h}", "--force-device-scale-factor=1", "--virtual-time-budget=4000",
           f"--screenshot={png_path}", html_path.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return png_path.exists() and r.returncode == 0


def render(post: dict | str, style: str | None = None, png=False, out: Path = OUT, name: str | None = None) -> list[Path]:
    """Render one post. `post` is a dict or a path to a JSON file. style='all' renders every style."""
    if isinstance(post, (str, Path)):
        p = json.loads(Path(post).read_text())
        name = name or p.get("name") or Path(post).stem
    else:
        p = dict(post)
        name = name or p.get("name") or p.get("type", "post")
    out.mkdir(parents=True, exist_ok=True)
    chosen = styles() if (style or p.get("style")) == "all" else [style or p.get("style") or DEFAULT_STYLE]
    written = []
    for s in chosen:
        html_path = out / f"{name}--{s}.html"
        html_path.write_text(build_html(p, s))
        written.append(html_path)
        if png:
            png_path = html_path.with_suffix(".png")
            ok = to_png(html_path, png_path, SIZES.get(p.get("size", "feed"), SIZES["feed"]))
            print(f"  {'✓' if ok else '✗'} {png_path.relative_to(ROOT) if ok else png_path.name}")
        else:
            print(f"  ✓ {html_path.relative_to(ROOT)}")
    return written


def gallery(png=False):
    posts = sorted(glob.glob(str(ROOT / "posts" / "*.json")))
    cells = []
    for s in styles():
        for pf in posts:
            paths = render(pf, s, png=png)
            rel = paths[0].relative_to(OUT)
            cells.append((s, Path(pf).stem, rel))
    rows = "".join(
        f'<figure><iframe src="{rel}" loading="lazy"></iframe><figcaption>{s} · {n}</figcaption></figure>' for s, n, rel in cells)
    (OUT / "gallery.html").write_text(f"""<!DOCTYPE html><meta charset="utf-8"><title>DCH gallery</title>
<style>body{{background:#0b0e17;color:#ddd;font:14px system-ui;margin:0;padding:20px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:18px}}
figure{{margin:0}} iframe{{width:270px;height:337px;border:0;zoom:.25;width:1080px;height:1350px;transform-origin:0 0;transform:scale(.25);display:block;pointer-events:none}}
figure{{width:270px;height:337px;overflow:hidden;position:relative}} figcaption{{position:absolute;bottom:0;left:0;right:0;background:rgba(0,0,0,.6);padding:4px 6px;font-size:12px}}
h2{{margin:30px 0 10px;font-weight:600}}</style>
<h1>DCH social kit · gallery</h1><p>{len(styles())} styles × {len(posts)} example posts. Filter by style: {' · '.join(f'<a href="#{s}" style="color:#f5d400">{s}</a>' for s in styles())}</p>
""" + "".join(f'<h2 id="{s}">{s} — {e(style_meta(s))}</h2><div class="grid">' + "".join(
        f'<figure><iframe src="{rel}" loading="lazy"></iframe><figcaption>{n}</figcaption></figure>' for ss, n, rel in cells if ss == s) + "</div>"
        for s in styles()))
    print(f"→ open {OUT / 'gallery.html'}")

# ---------------------------------------------------------------- CLI


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="render JSON post files")
    r.add_argument("files", nargs="+")
    r.add_argument("--style", "-s", help="style name or 'all'")
    r.add_argument("--png", action="store_true", help="also export PNG (needs Chrome)")

    q = sub.add_parser("quick", help="render a post straight from flags, no JSON file")
    q.add_argument("type", choices=list(TYPES))
    q.add_argument("--style", "-s")
    q.add_argument("--png", action="store_true")
    q.add_argument("--name")
    q.epilog = "any other --field value pair becomes a post field, e.g. --opponent Kelvinside --time 10:00"

    n = sub.add_parser("new", help="print a JSON skeleton for a post type")
    n.add_argument("type", choices=list(TYPES))

    g = sub.add_parser("gallery", help="render every example post in every style")
    g.add_argument("--png", action="store_true")

    sub.add_parser("styles", help="list styles")
    sub.add_parser("types", help="list post types and their fields")

    a, rest = ap.parse_known_args(argv)
    if rest and a.cmd != "quick":
        ap.error(f"unrecognized arguments: {' '.join(rest)}")

    if a.cmd == "styles":
        for s in styles():
            print(f"{s:10s} {style_meta(s)}")
    elif a.cmd == "types":
        print("common fields:")
        for k, v in COMMON_FIELDS.items():
            print(f"  {k:14s} {v}")
        for t, d in TYPES.items():
            print(f"\n{t}:")
            for k, v in d["fields"].items():
                print(f"  {k:14s} {v}")
    elif a.cmd == "new":
        skel = {"type": a.type, "style": DEFAULT_STYLE, "photo": "photos/your-photo.jpg", "focus": "center", "size": "feed"}
        skel.update({k: "" for k in TYPES[a.type]["fields"]})
        print(json.dumps(skel, indent=2))
    elif a.cmd == "render":
        files = [f for pat in a.files for f in (glob.glob(pat) or [pat])]
        for f in files:
            print(f"{f}:")
            render(f, a.style, png=a.png)
    elif a.cmd == "quick":
        p = {"type": a.type}
        i = 0
        while i < len(rest):
            k = rest[i].lstrip("-").replace("-", "_")
            if i + 1 < len(rest) and not rest[i + 1].startswith("--"):
                p[k] = rest[i + 1]; i += 2
            else:
                p[k] = True; i += 1
        render(p, a.style, png=a.png, name=a.name)
    elif a.cmd == "gallery":
        gallery(png=a.png)


if __name__ == "__main__":
    main()
