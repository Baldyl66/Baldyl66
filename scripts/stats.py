"""Draw the neon GitHub stats and top languages cards.

Replaces the public github-readme-stats service, which is often rate limited.
Usage:
  GITHUB_TOKEN=... python scripts/stats.py      # real data (GitHub Actions)
  python scripts/stats.py --fake                 # sample data, for previews
"""
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

USER = "Baldyl66"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "neon")

INK, EDGE = "#0A0814", "#2A1F45"
PINK, CYAN, VIOLET, WHITE, MUTED, DIM = "#FF2E88", "#00E5FF", "#9B5CFF", "#F5F3FF", "#A9A3C7", "#6E6890"
LANG_COLORS = [PINK, CYAN, VIOLET, "#FFD166", "#3DFFB0", "#FF8A3D"]
MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
SANS = "'Segoe UI', Inter, -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"

# ------------------------------------------------------------------ data
QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions restrictedContributionsCount
    totalPullRequestContributions totalIssueContributions }
  pullRequests { totalCount }
  issues { totalCount }
  repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE], first: 1) { totalCount }
  repositories(ownerAffiliations: OWNER, isFork: false, first: 100) { nodes {
    stargazerCount
    languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } } } } }"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json",
        "User-Agent": "neon-stats"})
    u = json.load(urllib.request.urlopen(req, timeout=60))["data"]["user"]
    cc = u["contributionsCollection"]
    langs = {}
    stars = 0
    for repo in u["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    stats = {
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "stars": stars,
        "contributed": u["repositoriesContributedTo"]["totalCount"],
    }
    return stats, langs


def fake():
    return ({"commits": 211, "prs": 15, "issues": 0, "stars": 0, "contributed": 4},
            {"HTML": 4596, "Luau": 3146, "PHP": 889, "TypeScript": 670, "Kotlin": 480, "CSS": 219, "Python": 80})


# ------------------------------------------------------------------ display font -> paths
FONT = TTFont(os.path.join(ROOT, "scripts", "fonts", "Anton-Regular.ttf"))
GS, CMAP, UPM, HMTX = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm, FONT["hmtx"]


def text_path(txt, x, y, size, anchor="start", spacing=0.03):
    s = size / UPM
    names = [CMAP.get(ord(c)) for c in txt]
    width = sum(HMTX[n][0] for n in names if n) * s + spacing * size * (len(txt) - 1)
    x -= width / 2 if anchor == "middle" else width if anchor == "end" else 0
    pen, cx = SVGPathPen(GS), x
    for n in names:
        if n:
            GS[n].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            cx += HMTX[n][0] * s + spacing * size
    return pen.getCommands(), width


def fmt(n):
    return f"{n:,}".replace(",", " ")


# ------------------------------------------------------------------ shared frame
CSS = f"""
  .mono {{ font-family: {MONO}; }}
  .sans {{ font-family: {SANS}; }}
  .in {{ opacity: 0; animation: in .7s cubic-bezier(.2,.8,.2,1) forwards; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
  .gp {{ animation: gp 3.2s steps(1) infinite; }}
  .gc {{ animation: gc 3.2s steps(1) infinite; }}
  @keyframes gp {{ 0%,86%,100% {{ transform: translate(0,0); opacity: 0; }} 88% {{ transform: translate(-4px,1px); opacity: .9; }} 91% {{ transform: translate(3px,-1px); opacity: .9; }} 94% {{ transform: translate(-2px,0); opacity: .9; }} }}
  @keyframes gc {{ 0%,86%,100% {{ transform: translate(0,0); opacity: 0; }} 88% {{ transform: translate(4px,-1px); opacity: .9; }} 91% {{ transform: translate(-3px,1px); opacity: .9; }} 94% {{ transform: translate(2px,1px); opacity: .9; }} }}
  .grow {{ transform: scaleX(0); animation: grow 1.1s cubic-bezier(.2,.8,.2,1) forwards; }}
  @keyframes grow {{ to {{ transform: scaleX(1); }} }}
"""


def frame(w, h):
    return f"""
  <defs>
    <linearGradient id="bd" x1="0" y1="0" x2="{w}" y2="{h}" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{PINK}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
    <radialGradient id="gp" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="scale({w * .6} {h})">
      <stop offset="0" stop-color="{PINK}" stop-opacity=".2"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
    <radialGradient id="gcy" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({w} {h}) scale({w * .6} {h})">
      <stop offset="0" stop-color="{CYAN}" stop-opacity=".15"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
  </defs>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="18" fill="{INK}"/>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="18" fill="url(#gp)"/>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="18" fill="url(#gcy)"/>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="18" fill="none" stroke="url(#bd)" stroke-width="2" stroke-opacity=".6"/>
"""


def title(txt, x, y, color):
    d, w = text_path(txt, x, y, 24)
    return (f'<g class="in"><path d="{d}" fill="{PINK}" class="gp"/><path d="{d}" fill="{CYAN}" class="gc"/>'
            f'<path d="{d}" fill="{WHITE}"/></g>'
            f'<rect x="{x}" y="{y + 7}" width="{w:.0f}" height="3" fill="{color}" class="in" style="animation-delay:.15s"/>')


# ------------------------------------------------------------------ cards
ICONS = {  # Lucide (ISC)
    "commit": '<circle cx="12" cy="12" r="3"/><line x1="3" x2="9" y1="12" y2="12"/><line x1="15" x2="21" y1="12" y2="12"/>',
    "pr": '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><line x1="6" x2="6" y1="9" y2="21"/>',
    "issue": '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/>',
    "star": '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
    "repo": '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H19a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H6.5a1 1 0 0 1 0-5H20"/>',
}


def stats_card(s):
    w, h = 440, 220
    rows = [("commit", "Commits (last year)", s["commits"], PINK),
            ("pr", "Pull requests", s["prs"], CYAN),
            ("issue", "Issues", s["issues"], VIOLET),
            ("star", "Stars earned", s["stars"], "#FFD166"),
            ("repo", "Contributed to", s["contributed"], "#3DFFB0")]
    body = ""
    for i, (ic, label, val, col) in enumerate(rows):
        y = 82 + i * 27
        num, _ = text_path(fmt(val), w - 30, y + 5, 20, "end", .02)
        body += (f'<g class="in" style="animation-delay:{.25 + i * .1:.2f}s">'
                 f'<g transform="translate(28 {y - 9}) scale(.75)" fill="none" stroke="{col}" stroke-width="2.2" '
                 f'stroke-linecap="round" stroke-linejoin="round">{ICONS[ic]}</g>'
                 f'<text x="56" y="{y + 4}" class="sans" font-size="14" fill="#D9D4F2">{escape(label)}</text>'
                 f'<line x1="200" x2="{w - 80}" y1="{y}" y2="{y}" stroke="{EDGE}" stroke-dasharray="2 5"/>'
                 f'<path d="{num}" fill="{col}"/></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <style>{CSS}</style>
  {frame(w, h)}
  {title("GITHUB STATS", 28, 44, PINK)}
  {body}
</svg>
"""


def langs_card(langs, top=6):
    w, h = 440, 220
    total = sum(langs.values()) or 1
    items = sorted(langs.items(), key=lambda kv: -kv[1])[:top]
    shown = sum(v for _, v in items) or 1
    bx, by, bw, bh = 28, 70, w - 56, 12
    x = bx
    bar = f'<clipPath id="bc"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6"/></clipPath><g clip-path="url(#bc)">'
    legend = ""
    for i, (name, size) in enumerate(items):
        col = LANG_COLORS[i % len(LANG_COLORS)]
        seg = bw * size / shown
        bar += (f'<rect x="{x:.1f}" y="{by}" width="{seg:.1f}" height="{bh}" fill="{col}" class="grow" '
                f'style="transform-origin:{bx}px {by}px;animation-delay:{.3 + i * .08:.2f}s"/>')
        x += seg
        col_x = 28 + (i % 2) * 200
        row_y = 112 + (i // 2) * 30
        pct = 100 * size / total
        legend += (f'<g class="in" style="animation-delay:{.5 + i * .08:.2f}s">'
                   f'<circle cx="{col_x + 6}" cy="{row_y - 5}" r="5" fill="{col}"/>'
                   f'<text x="{col_x + 20}" y="{row_y}" class="sans" font-size="14" fill="#D9D4F2">{escape(name)}</text>'
                   f'<text x="{col_x + 180}" y="{row_y}" text-anchor="end" class="mono" font-size="12.5" fill="{col}">{pct:.1f}%</text></g>')
    bar += "</g>"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <style>{CSS}</style>
  {frame(w, h)}
  {title("TOP LANGUAGES", 28, 44, CYAN)}
  <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="{EDGE}"/>
  {bar}
  {legend}
</svg>
"""


if __name__ == "__main__":
    stats, langs = fake() if "--fake" in sys.argv else fetch()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(stats_card(stats))
    with open(os.path.join(OUT_DIR, "langs.svg"), "w", encoding="utf-8") as f:
        f.write(langs_card(langs))
    print("stats:", stats)
    print("langs:", sorted(langs.items(), key=lambda kv: -kv[1])[:6])
