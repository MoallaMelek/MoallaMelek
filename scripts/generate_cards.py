"""Generate the SVG cards used by the profile README.

Replaces the public github-readme-stats / activity-graph Vercel instances,
which are paused. Runs in GitHub Actions (see .github/workflows/cards.yml)
using only the standard library.
"""

import datetime as dt
import hashlib
import json
import os
import re
import textwrap
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "MoallaMelek")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
OUT = Path(__file__).resolve().parent.parent / "assets"
PINNED = [
    "GestBot",
    "agent-crash-lab",
    "Reward-Goblin",
    "Hydra-Agent-Orchestrator",
    "Reinforcement-Learning-Memory-Dungeon",
    "Vector-CS",
    "Deep-Learning-Plant-DNA-Optimization",
    "AI-Driven-Therapeutic-Protein-Plant-Synthesis",
    "Real-Time-Payment-Observability-Dashboard",
    "Telekinesis-CV",
    "Festy-Event",
    "LogiXpress-WebSite",
]
# Linguist misclassifications / tooling noise that shouldn't count as "languages I use".
IGNORED_LANGS = {"Hack", "Batchfile", "Objective-C"}

BG, BORDER = "#0D1117", "#30363D"
TITLE, TEXT, MUTED, ACCENT, ICON = "#58A6FF", "#C9D1D9", "#8B949E", "#2563EB", "#7EE787"
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Sans-Serif"

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        name description stargazerCount forkCount
        primaryLanguage { name color }
        languages(first: 20) { edges { size node { name color } } }
      }
    }

  }
}
"""


def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "User-Agent": USER,
                 "Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if not isinstance(payload, dict):
        raise RuntimeError("GitHub GraphQL returned an invalid response object")
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    if not isinstance(payload.get("data"), dict):
        raise RuntimeError("GitHub GraphQL returned no data object")
    return payload["data"]


def all_time_activity(created_at, now=None):
    """contributionsCollection spans at most one year, so sum per calendar year."""
    q = """query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) { contributionsCollection(from: $from, to: $to) {
        totalCommitContributions
        contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } } }"""
    now = now or dt.datetime.now(dt.timezone.utc)
    total = 0
    days = []
    for year in range(created_at.year, now.year + 1):
        start = max(created_at, dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
        end = min(now, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        data = graphql(q, {"login": USER, "from": start.isoformat(), "to": end.isoformat()})
        collection = data["user"]["contributionsCollection"]
        total += collection["totalCommitContributions"]
        days.extend(d for week in collection["contributionCalendar"]["weeks"] for d in week["contributionDays"]
                    if start.date().isoformat() <= d["date"] <= end.date().isoformat())
    return total, calendar_days(days, now.date())


def frame(width, height, body, title=None):
    head = ""
    if title:
        head = f'<text x="25" y="35" class="title">{escape(title)}</text>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" role="img">
<style>
  text {{ {FONT}; }}
  .title {{ font-size: 18px; font-weight: 600; fill: {TITLE}; }}
  .label {{ font-size: 14px; fill: {TEXT}; }}
  .value {{ font-size: 14px; font-weight: 700; fill: {TEXT}; }}
  .muted {{ font-size: 12px; fill: {MUTED}; }}
  .fade {{ opacity: 1; animation: fade .5s ease-in-out backwards; }}
  @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  @media (prefers-reduced-motion: reduce) {{ .fade {{ animation: none; }} }}
</style>
<rect x="0.5" y="0.5" rx="10" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}"/>
{head}
{body}
</svg>
"""


# Octicon paths (MIT, github/primer)
ICONS = {
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
    "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "issue": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "fork": "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z",
    "flame": "M9.533.753V.752c.217 2.385 1.463 3.626 2.653 4.81C13.37 6.74 14.498 7.863 14.498 10c0 3.5-3 6-6.5 6S1.5 13.512 1.5 10c0-1.298.536-2.56 1.425-3.286.235-.192.567-.003.629.293.264 1.267 1.143 2.328 2.279 2.681.182.057.32-.13.303-.318-.221-2.345.221-4.692 1.584-6.573.618-.851 1.279-1.567 1.813-2.044Z",
}


def icon(name, x, y, color=ICON):
    return f'<svg x="{x}" y="{y}" width="16" height="16" viewBox="0 0 16 16"><path fill="{color}" d="{ICONS[name]}"/></svg>'


def stats_card(stats):
    rows = [
        ("star", "Total stars earned", stats["stars"]),
        ("commit", "Total commits", stats["commits"]),
        ("flame", f"Contributions ({stats['year']})", stats["year_contribs"]),
        ("pr", "Pull requests", stats["prs"]),
        ("issue", "Issues opened", stats["issues"]),
        ("repo", "Public repositories", stats["repos"]),
    ]
    body = []
    for i, (ic, label, value) in enumerate(rows):
        y = 60 + i * 25
        body.append(
            f'<g class="fade" style="animation-delay:{150 + i * 120}ms">'
            f'{icon(ic, 25, y)}<text x="50" y="{y + 12.5}" class="label">{label}:</text>'
            f'<text x="240" y="{y + 12.5}" class="value">{value:,}</text></g>'
        )
    return frame(420, 225, "\n".join(body), f"{USER}'s GitHub Stats")


def langs_card(langs):
    total = sum(v["size"] for v in langs) or 1
    langs = langs[:8]
    x, bar = 25, []
    bar.append('<clipPath id="bar"><rect x="25" y="55" width="330" height="8" rx="4"/></clipPath><g clip-path="url(#bar)">')
    for lang in langs:
        w = 330 * lang["size"] / total
        bar.append(f'<rect x="{x:.2f}" y="55" width="{w + 0.5:.2f}" height="8" fill="{lang["color"]}"/>')
        x += w
    bar.append("</g>")
    items = []
    for i, lang in enumerate(langs):
        col, row = i % 2, i // 2
        lx, ly = 25 + col * 170, 90 + row * 30
        pct = 100 * lang["size"] / total
        items.append(
            f'<g class="fade" style="animation-delay:{150 + i * 100}ms">'
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{lang["color"]}"/>'
            f'<text x="{lx + 16}" y="{ly}" class="label">{escape(lang["name"])} <tspan class="muted">{pct:.1f}%</tspan></text></g>'
        )
    return frame(380, 225, "\n".join(bar + items), "Most Used Languages")


def pin_card(repo):
    lang = repo["primaryLanguage"] or {"name": "Markdown", "color": MUTED}
    lines = textwrap.wrap(repo["description"] or "", 58)[:3]
    if len(textwrap.wrap(repo["description"] or "", 58)) > 3:
        lines[-1] = lines[-1].rstrip(".,; ") + "…"
    desc = "".join(
        f'<tspan x="25" dy="{0 if i == 0 else 18}">{escape(line)}</tspan>' for i, line in enumerate(lines)
    )
    name = repo["name"]
    name_size = min(16, 355 / (len(name) * 0.58))  # shrink long names to fit the card
    body = f"""
{icon("repo", 25, 21, MUTED)}
<text x="48" y="34" class="title" style="font-size:{name_size:.1f}px">{escape(name)}</text>
<text x="25" y="62" class="muted" style="font-size:13px;fill:{TEXT}">{desc}</text>
<circle cx="31" cy="126" r="6" fill="{lang['color'] or MUTED}"/>
<text x="43" y="130.5" class="muted">{escape(lang['name'])}</text>
{icon("star", 150, 118, MUTED)}<text x="171" y="130.5" class="muted">{repo['stargazerCount']}</text>
{icon("fork", 205, 118, MUTED)}<text x="226" y="130.5" class="muted">{repo['forkCount']}</text>
"""
    return frame(420, 150, body)


def calendar_days(days, today=None):
    """Sort and deduplicate dates, excluding future padding in GitHub calendars."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    by_date = {d["date"]: d for d in days if dt.date.fromisoformat(d["date"]) <= today}
    return [by_date[key] for key in sorted(by_date)]


def activity_card(days, today=None):
    days = [d for d in calendar_days(days, today) if d["date"] >= "2026-09-26"]
    w, h, left, right, top, bottom = 900, 280, 50, 25, 55, 45
    if not days:
        return frame(w, h, '<text x="25" y="75" class="muted">No contribution data available yet.</text>', "Contribution Activity")
    pw, ph = w - left - right, h - top - bottom
    peak = max(4, max(d["contributionCount"] for d in days))
    step = -(-peak // 4)  # ceil
    peak = step * 4
    pts = [
        (left + i * pw / max(1, len(days) - 1), top + ph - ph * d["contributionCount"] / peak)
        for i, d in enumerate(days)
    ]
    grid = []
    for k in range(5):
        y = top + ph - ph * k / 4
        grid.append(f'<line x1="{left}" x2="{w - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="{BORDER}" stroke-dasharray="3 4"/>')
        grid.append(f'<text x="{left - 10}" y="{y + 4:.1f}" class="muted" text-anchor="end">{step * k}</text>')
    label_step = max(5, -(-(len(days) - 1) // 6))
    for i, d in enumerate(days):
        if i == len(days) - 1 or (i % label_step == 0 and len(days) - 1 - i >= label_step / 2):
            date = dt.date.fromisoformat(d["date"])
            grid.append(
                f'<text x="{pts[i][0]:.1f}" y="{h - 20}" class="muted" text-anchor="middle">{date.strftime("%b %d")}</text>'
            )
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{left},{top + ph} {line} {w - right},{top + ph}"
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{ICON}"/>' for x, y in pts)
    total = sum(d["contributionCount"] for d in days)
    body = f"""
<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{TITLE}" stop-opacity=".35"/><stop offset="1" stop-color="{TITLE}" stop-opacity="0"/>
</linearGradient></defs>
<text x="{w - 25}" y="35" class="muted" text-anchor="end">{total} contributions since Sep 26, 2026</text>
{''.join(grid)}
<polygon points="{area}" fill="url(#area)"/>
<polyline points="{line}" stroke="{TITLE}" stroke-width="2.5" stroke-linejoin="round" fill="none"/>
{dots}
"""
    return frame(w, h, body, "Contribution Activity")


def heatmap_card(days, today=None):
    """Show a rolling year from the same GitHub calendar as the activity curve."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    first = today - dt.timedelta(days=364)
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    columns = (today - sunday).days // 7 + 1
    step = 825 / columns
    size = min(12, step - 2)
    counts = {d["date"]: d["contributionCount"] for d in calendar_days(days, today)}
    peak = max((counts.get((first + dt.timedelta(days=i)).isoformat(), 0) for i in range(365)), default=0)
    palette = ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"]
    body = []
    for offset in range(365):
        date = first + dt.timedelta(days=offset)
        column, row = divmod((date - sunday).days, 7)
        count = counts.get(date.isoformat(), 0)
        level = min(4, max(1, (count * 4 + max(1, peak) - 1) // max(1, peak))) if count else 0
        x, y = 50 + column * step, 60 + row * 15
        body.append(f'<rect data-date="{date}" x="{x:.1f}" y="{y}" width="{size:.1f}" height="12" rx="2" fill="{palette[level]}"><title>{date}: {count} contributions</title></rect>')
        if date.day <= 7 and row == 0:
            body.append(f'<text x="{x:.1f}" y="52" class="muted">{date.strftime("%b")}</text>')
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        body.append(f'<text x="10" y="{70 + row * 15}" class="muted">{label}</text>')
    return frame(900, 180, "\n".join(body), "Contribution Calendar · last 365 days")


def streak_metrics(days, today=None):
    """Count consecutive active UTC dates; allow today to remain unfinished."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    days = calendar_days(days, today)
    active = {dt.date.fromisoformat(d["date"]) for d in days if d["contributionCount"] > 0}
    longest = run = 0
    previous = None
    for date in sorted(active):
        run = run + 1 if previous == date - dt.timedelta(days=1) else 1
        longest = max(longest, run)
        previous = date
    cursor = today if today in active else today - dt.timedelta(days=1)
    current = 0
    while cursor in active:
        current += 1
        cursor -= dt.timedelta(days=1)
    return {"current": current, "longest": longest, "active_days": len(active)}


def consistency_span(days, today=None):
    """Current calendar span with at most one inactive day between active dates."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    active = {dt.date.fromisoformat(d["date"]) for d in calendar_days(days, today)
              if d["contributionCount"] > 0}
    day = dt.timedelta(days=1)
    cursor = today if today in active else today - day
    end = None
    missed = span = 0
    while missed <= 1:
        if cursor in active:
            end = end or cursor
            span = (end - cursor).days + 1
        else:
            missed += 1
        cursor -= day
    return span


def consistency_card(days, today):
    span = consistency_span(days, today)
    label = "day" if span == 1 else "days"
    body = f"""
<text x="450" y="38" text-anchor="middle" class="title">Consistency streak</text>
<text x="450" y="86" text-anchor="middle" class="value" style="font-size:36px;fill:{ICON}">{span:,} {label}</text>
<text x="450" y="119" text-anchor="middle" class="label">Custom metric · Allows one missed day across the entire streak</text>"""
    return frame(900, 145, body)


def streak_card(days, today=None):
    values = streak_metrics(days, today)
    body = []
    for x, key, label in [(150, "active_days", "Active days"), (450, "current", "Current streak"), (750, "longest", "Longest streak")]:
        body.append(f'<text x="{x}" y="90" text-anchor="middle" class="value" style="font-size:32px;fill:{ICON}">{values[key]:,}</text>')
        body.append(f'<text x="{x}" y="122" text-anchor="middle" class="label">{label}</text>')
    body.append('<text x="450" y="158" text-anchor="middle" class="muted">Consecutive contribution days · UTC · today can still be completed</text>')
    return frame(900, 180, "\n".join(body), "GitHub Streak")


def recent_activity_card(days, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    counts = {d["date"]: d["contributionCount"] for d in calendar_days(days, today)}
    def window(length):
        return sum(counts.get((today - dt.timedelta(days=i)).isoformat(), 0) for i in range(length))
    values = [(150, counts.get(today.isoformat(), 0), "Today · UTC"),
              (450, window(7), "Last 7 days"), (750, window(31), "Last 31 days")]
    body = []
    for x, count, label in values:
        body.append(f'<text x="{x}" y="84" text-anchor="middle" class="value" style="font-size:30px">{count:,}</text>')
        body.append(f'<text x="{x}" y="113" text-anchor="middle" class="label">{label}</text>')
    active = sum(counts.get((today - dt.timedelta(days=i)).isoformat(), 0) > 0 for i in range(31))
    body.append(f'<text x="450" y="145" text-anchor="middle" class="muted">{active} active days in the last 31 days · contributions, not only commits</text>')
    return frame(900, 170, "\n".join(body), "Recent Activity")


def refresh_card_links(today=None):
    """Change image URLs only when their generated contents change."""
    readme = OUT.parent / "README.md"
    content = readme.read_text(encoding="utf-8")
    def version(match):
        path = match.group(1)
        digest = hashlib.sha256((OUT.parent / path).read_bytes()).hexdigest()[:12]
        return f"{path}?v={digest}"
    content = re.sub(r"(assets/(?:stats|top-langs|activity|heatmap|streak|consistency|recent-activity|activity-updated|profile-views|pin-[A-Za-z0-9-]+)\.svg)(?:\?v=[A-Za-z0-9_-]+)?", version, content)
    # Keep the historical streak service fresh alongside the owned cards.
    streak_version = hashlib.sha256((OUT / "streak.svg").read_bytes() +
                                    (OUT / "stats.svg").read_bytes() +
                                    (today or dt.datetime.now(dt.timezone.utc).date()).isoformat().encode()).hexdigest()[:12]
    content = re.sub(r'(https://streak-stats\.demolab\.com[^"\s]*[&]v=)[A-Za-z0-9_-]+', lambda match: match.group(1) + streak_version, content)
    readme.write_text(content, encoding="utf-8")


def main():
    if not TOKEN:
        raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN")
    now = dt.datetime.now(dt.timezone.utc)
    data = graphql(
        QUERY,
        {"login": USER},
    )["user"]
    repos = [r for r in data["repositories"]["nodes"] if r["name"] != USER]
    created = dt.datetime.fromisoformat(data["createdAt"].replace("Z", "+00:00"))
    commits, lifetime_days = all_time_activity(created, now)
    # Derive annual contributions from the very same calendar snapshot used by
    # the streak, heatmap and activity cards, avoiding an inconsistent second query.
    year_data = sum(day["contributionCount"] for day in lifetime_days
                    if f"{now.year}-01-01" <= day["date"] <= now.date().isoformat())
    stats = {
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": commits,
        "year": now.year,
        "year_contribs": year_data,
        "prs": data["pullRequests"]["totalCount"],
        "issues": data["issues"]["totalCount"],
        "repos": len(repos),
    }

    sizes = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in IGNORED_LANGS:
                continue
            entry = sizes.setdefault(name, {"name": name, "color": edge["node"]["color"] or MUTED, "size": 0})
            entry["size"] += edge["size"]
    langs = sorted(sizes.values(), key=lambda l: l["size"], reverse=True)

    # GitHub may index new commits between GraphQL requests. Use one
    # calendar source for every card and the audit snapshot so overlapping
    # dates cannot disagree within the same published refresh.
    cutoff = (now - dt.timedelta(days=365)).date().isoformat()
    days = [d for d in calendar_days(lifetime_days, now.date()) if d["date"] >= cutoff]

    OUT.mkdir(exist_ok=True)
    (OUT / "stats.svg").write_text(stats_card(stats), encoding="utf-8")
    (OUT / "top-langs.svg").write_text(langs_card(langs), encoding="utf-8")
    (OUT / "activity.svg").write_text(activity_card(lifetime_days, now.date()), encoding="utf-8")
    (OUT / "heatmap.svg").write_text(heatmap_card(lifetime_days, now.date()), encoding="utf-8")
    (OUT / "consistency.svg").write_text(consistency_card(lifetime_days, now.date()), encoding="utf-8")
    (OUT / "streak.svg").write_text(streak_card(lifetime_days, now.date()), encoding="utf-8")
    (OUT / "recent-activity.svg").write_text(recent_activity_card(days, now.date()), encoding="utf-8")
    refreshed = now.strftime("%Y-%m-%d %H:%M UTC")
    (OUT / "activity-updated.svg").write_text(frame(900, 42,
        f'<text x="450" y="26" text-anchor="middle" class="muted">Updated {refreshed} · GitHub contribution calendar</text>'), encoding="utf-8")
    snapshot = {"updated_at": now.isoformat(), "user": USER, "stats": stats,
                "streak": streak_metrics(lifetime_days, now.date()), "days": calendar_days(days, now.date())}
    (OUT / "activity-data.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    by_name = {r["name"]: r for r in repos}
    for name in PINNED:
        if name in by_name:
            (OUT / f"pin-{name}.svg").write_text(pin_card(by_name[name]), encoding="utf-8")
    refresh_card_links(now.date())
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
