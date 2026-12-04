"""Generate self-hosted GitHub stats SVG cards (no third-party service)."""
import json, os, sys, urllib.request
from collections import Counter

USER = os.environ.get("GH_USER", "Erprabhat8423")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"
os.makedirs(OUT, exist_ok=True)


def api(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/vnd.github+json", "User-Agent": "stats-card"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


user = api(f"https://api.github.com/users/{USER}")
repos = [r for r in api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
stars = sum(r["stargazers_count"] for r in repos)
forks = sum(r["forks_count"] for r in repos)

langs = Counter()
for r in repos:
    try:
        for k, v in api(r["languages_url"]).items():
            langs[k] += v
    except Exception:
        pass

contrib = None
if TOKEN:
    try:
        q = json.dumps({"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}", "variables": {"u": USER}}).encode()
        contrib = api("https://api.github.com/graphql", q)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    except Exception:
        contrib = None

BG, PANEL, TEXT, MUTE, ACC = "#0b1016", "#111923", "#e6edf3", "#8b9bb0", "#36bcf7"
FONT = "font-family='Segoe UI,Ubuntu,Helvetica,Arial,sans-serif'"
COLORS = {"Python": "#3572A5", "HTML": "#e34c26", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "CSS": "#563d7c",
          "Jupyter Notebook": "#DA5B0B", "Shell": "#89e051", "Dockerfile": "#384d54"}

# --- stats card ---
rows = [("Public repos", len(repos)), ("Total stars", stars), ("Forks", forks), ("Followers", user.get("followers", 0))]
if contrib is not None:
    rows.insert(0, ("Contributions (last year)", contrib))
h = 70 + len(rows) * 30
items = "".join(
    f"<g transform='translate(25,{68 + i * 30})' opacity='0'><animate attributeName='opacity' from='0' to='1' begin='{0.15 * i:.2f}s' dur='0.5s' fill='freeze'/>"
    f"<circle cx='5' cy='-5' r='4' fill='{ACC}'/><text x='18' y='0' fill='{MUTE}' font-size='14' {FONT}>{k}</text>"
    f"<text x='395' y='0' fill='{TEXT}' font-size='15' font-weight='700' text-anchor='end' {FONT}>{v:,}</text></g>"
    for i, (k, v) in enumerate(rows))
stats = (f"<svg xmlns='http://www.w3.org/2000/svg' width='445' height='{h}' viewBox='0 0 445 {h}'>"
         f"<rect width='445' height='{h}' rx='12' fill='{BG}' stroke='#223142'/>"
         f"<text x='25' y='36' fill='{ACC}' font-size='17' font-weight='700' {FONT}>{user.get('name') or USER}'s GitHub stats</text>{items}</svg>")
open(os.path.join(OUT, "stats.svg"), "w").write(stats)

# --- languages card ---
top = langs.most_common(6)
total = sum(v for _, v in top) or 1
bar, x = "", 25
for name, v in top:
    w = 395 * v / total
    bar += f"<rect x='{x:.1f}' y='52' width='{max(w, 2):.1f}' height='10' fill='{COLORS.get(name, '#6e7f94')}'/>"
    x += w
leg = "".join(
    f"<g transform='translate({25 + (i % 2) * 200},{90 + (i // 2) * 26})'><circle cx='5' cy='-4' r='5' fill='{COLORS.get(n, '#6e7f94')}'/>"
    f"<text x='16' y='0' fill='{TEXT}' font-size='13' {FONT}>{n}</text><text x='180' y='0' fill='{MUTE}' font-size='12' text-anchor='end' {FONT}>{100 * v / total:.1f}%</text></g>"
    for i, (n, v) in enumerate(top))
lh = 90 + ((len(top) + 1) // 2) * 26
lang_svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='445' height='{lh}' viewBox='0 0 445 {lh}'>"
            f"<rect width='445' height='{lh}' rx='12' fill='{BG}' stroke='#223142'/>"
            f"<text x='25' y='36' fill='{ACC}' font-size='17' font-weight='700' {FONT}>Most used languages</text>"
            f"<clipPath id='c'><rect x='25' y='52' width='395' height='10' rx='5'/></clipPath><g clip-path='url(#c)'>{bar}</g>{leg}</svg>")
open(os.path.join(OUT, "langs.svg"), "w").write(lang_svg)
print("ok", rows, top)
