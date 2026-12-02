import os, json, math, urllib.request, datetime

USER = "kalabasaa"
TOKEN = os.environ["GH_TOKEN"]

QUERY = """
query($login:String!){
  user(login:$login){
    repositories(ownerAffiliations:OWNER,isFork:false,first:100){
      totalCount
      nodes{
        stargazerCount
        languages(first:10,orderBy:{field:SIZE,direction:DESC}){
          edges{size node{name}}
        }
      }
    }
    pullRequests{totalCount}
    contributionsCollection{totalCommitContributions}
  }
}
"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}"},
)
u = json.load(urllib.request.urlopen(req))["data"]["user"]

repos = u["repositories"]["nodes"]
stars = sum(r["stargazerCount"] for r in repos)
sizes = {}
for r in repos:
    for e in r["languages"]["edges"]:
        sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]

total = sum(sizes.values()) or 1
langs = sorted(sizes.items(), key=lambda x: -x[1])[:4]
pcts = [(n, s / total * 100) for n, s in langs]

stats = [
    ("repositories", u["repositories"]["totalCount"]),
    ("commits last year", u["contributionsCollection"]["totalCommitContributions"]),
    ("pull requests", u["pullRequests"]["totalCount"]),
    ("stars received", stars),
]

BG, PANEL, LINE = "#171717", "#1f1f1e", "#E8E8E3"
FG, MUTED = "#F7F7F5", "#6B6B66"
TONES = ["#F7F7F5", "#C9C9C2", "#9A9A93", "#6B6B66"]


def fmt(p):
    return f"{p:.1f}%" if p < 10 else f"{p:.0f}%"


# radar
cx, cy, R = 150, 160, 58
n = len(pcts)
top = max(p for _, p in pcts)
angles = [-math.pi / 2 + i * 2 * math.pi / n for i in range(n)]


def pt(a, r):
    return cx + r * math.cos(a), cy + r * math.sin(a)


rings = ""
for k in (0.33, 0.66, 1):
    ring = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(a, R * k) for a in angles))
    rings += f'<polygon points="{ring}" fill="none" stroke="{MUTED}" stroke-opacity=".35"/>'
axes = "".join(
    f'<line x1="{cx}" y1="{cy}" x2="{pt(a, R)[0]:.1f}" y2="{pt(a, R)[1]:.1f}" stroke="{MUTED}" stroke-opacity=".35"/>'
    for a in angles
)
shape = " ".join(
    f"{x:.1f},{y:.1f}"
    for x, y in (pt(a, R * math.sqrt(p / top)) for a, (_, p) in zip(angles, pcts))
)
dots = "".join(
    f'<circle cx="{pt(a, R * math.sqrt(p / top))[0]:.1f}" cy="{pt(a, R * math.sqrt(p / top))[1]:.1f}" r="3" fill="{FG}"/>'
    for a, (_, p) in zip(angles, pcts)
)
labels = ""
for a, (name, _) in zip(angles, pcts):
    x, y = pt(a, R + 16)
    anchor = "middle" if abs(math.cos(a)) < 0.3 else ("start" if math.cos(a) > 0 else "end")
    labels += f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="{anchor}" fill="{FG}" font-size="10">{name}</text>'

# bars
bx, bw = 335, 220
stack, off = "", 0
for (name, p), c in zip(pcts, TONES):
    w = bw * p / sum(x for _, x in pcts)
    stack += f'<rect x="{bx + off:.1f}" y="46" width="{w:.1f}" height="4" fill="{c}"/>'
    off += w
rows = ""
for i, ((name, p), c) in enumerate(zip(pcts, TONES)):
    y = 82 + i * 36
    rows += f"""
    <circle cx="{bx + 4}" cy="{y}" r="4" fill="{c}"/>
    <text x="{bx + 16}" y="{y + 4}" fill="{FG}" font-size="11">{name}</text>
    <text x="{bx + bw}" y="{y + 4}" text-anchor="end" fill="{c}" font-size="11">{fmt(p)}</text>
    <rect x="{bx}" y="{y + 11}" width="{bw}" height="2" fill="{MUTED}" fill-opacity=".35"/>
    <rect x="{bx}" y="{y + 11}" width="{bw * p / top:.1f}" height="2" fill="{c}"/>"""

# stat row
cells = ""
for i, (label, val) in enumerate(stats):
    x = 38 + i * 138
    cells += f"""
    <text x="{x}" y="298" fill="{MUTED}" font-size="9">{label}</text>
    <text x="{x}" y="322" fill="{FG}" font-size="20">{val}</text>"""
    if i:
        cells += f'<line x1="{x - 14}" y1="288" x2="{x - 14}" y2="326" stroke="{MUTED}" stroke-opacity=".4"/>'

today = datetime.date.today().isoformat()

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 350" width="600" height="350" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">
  <rect width="600" height="350" rx="12" fill="{BG}"/>
  <rect x="18" y="18" width="270" height="236" rx="8" fill="{PANEL}" stroke="{LINE}" stroke-opacity=".7"/>
  <rect x="312" y="18" width="270" height="236" rx="8" fill="{PANEL}" stroke="{LINE}" stroke-opacity=".7"/>
  <rect x="18" y="268" width="564" height="64" rx="8" fill="{PANEL}" stroke="{LINE}" stroke-opacity=".7"/>

  <text x="34" y="42" fill="{FG}" font-size="11">Language radar</text>
  {rings}{axes}
  <polygon points="{shape}" fill="{FG}" fill-opacity=".15" stroke="{FG}" stroke-width="1.5"/>
  {dots}{labels}
  <text x="34" y="244" fill="{MUTED}" font-size="8">Share of code per language, square root scale</text>

  <text x="{bx}" y="38" fill="{FG}" font-size="11">Top languages</text>
  {stack}{rows}
  <text x="{bx}" y="244" fill="{MUTED}" font-size="8">updated {today}</text>

  {cells}
</svg>"""

os.makedirs("images", exist_ok=True)
open("images/stats.svg", "w", encoding="utf-8").write(svg)