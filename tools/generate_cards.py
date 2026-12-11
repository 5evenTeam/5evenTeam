#!/usr/bin/env python3
"""Generate the self-hosted terminal cards used by the 5evenTeam profile README.

Data is pulled from the GitHub GraphQL API. The output is four standalone SVGs:

    assets/stats.svg     profile counters
    assets/langs.svg     language breakdown by bytes
    assets/activity.svg  53-week contribution heatmap
    assets/repos.svg     public repositories as an `ls -lh` table

Run locally with an authenticated `gh`, or set GITHUB_TOKEN/GH_TOKEN. The
refresh-profile-cards workflow runs this on a schedule and commits the result.
"""

from __future__ import annotations

import calendar
import datetime as dt
import html
import json
import os
import subprocess
import urllib.request
from pathlib import Path

LOGIN = os.environ.get("PROFILE_LOGIN", "5evenTeam")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

FONT = "'JetBrains Mono','Fira Code','Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',monospace"

BG = "#0d1117"
BODY = "#010409"
CHROME = "#161b22"
BORDER = "#30363d"
FAINT = "#21262d"
MUTED = "#8b949e"
DIM = "#484f58"
TEXT = "#c9d1d9"
BRIGHT = "#e6edf3"
GREEN = "#3fb950"
GREEN_BRIGHT = "#39d353"
BLUE = "#79c0ff"
RED = "#ff7b72"
YELLOW = "#d29922"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    createdAt
    followers { totalCount }
    following { totalCount }
    repositories(privacy: PUBLIC, first: 100, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        isFork
        updatedAt
        primaryLanguage { name color }
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def cursor(fill: str = GREEN) -> str:
    return (
        f'<tspan fill="{fill}"><animate attributeName="opacity" '
        'values="1;0;1" keyTimes="0;0.5;1" dur="1.1s" '
        'repeatCount="indefinite"/>█</tspan>'
    )


def fmt_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{int(size)} B"


def truncate(value: str | None, limit: int) -> str:
    text = " ".join((value or "").split())
    if not text:
        return "—"
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def svg_doc(
    width: int,
    height: int,
    title: str,
    prompt: str,
    subtitle: str,
    body: str,
    footer_left: str,
    footer_right: str,
) -> str:
    footer_y = height - 34
    footer_text_y = height - 13
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{esc(title)}" font-family="{FONT}">
  <defs>
    <linearGradient id="hair" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{GREEN}" stop-opacity="0"/>
      <stop offset="0.5" stop-color="{GREEN}" stop-opacity="0.7"/>
      <stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.08" cy="0" r="0.85">
      <stop offset="0" stop-color="{GREEN}" stop-opacity="0.10"/>
      <stop offset="0.5" stop-color="{GREEN}" stop-opacity="0.02"/>
      <stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="frame">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/>
    </clipPath>
  </defs>

  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" fill="{BG}" stroke="{BORDER}"/>
  <g clip-path="url(#frame)">
    <rect x="1" y="44" width="{width - 2}" height="{height - 46}" fill="{BODY}"/>
    <rect x="1" y="44" width="{width - 2}" height="{height - 46}" fill="url(#glow)"/>

    <path d="M13 1H{width - 13}A12 12 0 0 1 {width - 1} 13V44H1V13A12 12 0 0 1 13 1Z" fill="{CHROME}"/>
    <line x1="1" y1="44" x2="{width - 1}" y2="44" stroke="{BORDER}"/>
    <circle cx="22" cy="22" r="5" fill="#ff5f56"/>
    <circle cx="40" cy="22" r="5" fill="#ffbd2e"/>
    <circle cx="58" cy="22" r="5" fill="#27c93f"/>
    <text x="{width / 2}" y="27" text-anchor="middle" font-size="11.5" fill="{MUTED}">{esc(title)}</text>
    <text x="{width - 22}" y="27" text-anchor="end" font-size="10" fill="{DIM}">zsh</text>

    <text x="28" y="76" font-size="13" fill="{TEXT}"><tspan fill="{GREEN}" font-weight="700">{esc(LOGIN)}</tspan><tspan fill="{MUTED}">@</tspan><tspan fill="{BLUE}">github</tspan><tspan fill="{MUTED}"> ~ </tspan><tspan fill="{RED}">%</tspan><tspan fill="{TEXT}"> {esc(prompt)} </tspan>{cursor()}</text>
    <text x="28" y="98" font-size="10.5" fill="{MUTED}">{esc(subtitle)}</text>
    <line x1="28" y1="110" x2="{width - 28}" y2="110" stroke="{FAINT}"/>

    {body}

    <line x1="28" y1="{footer_y}" x2="{width - 28}" y2="{footer_y}" stroke="{FAINT}" stroke-dasharray="3 6"/>
    <text x="28" y="{footer_text_y}" font-size="10" fill="{DIM}">{esc(footer_left)}</text>
    <text x="{width - 28}" y="{footer_text_y}" text-anchor="end" font-size="10" fill="{DIM}">{esc(footer_right)}</text>
  </g>

  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" fill="none" stroke="{BORDER}"/>
  <rect x="40" y="0.75" width="{width - 80}" height="1.5" fill="url(#hair)"/>
</svg>
"""


def graphql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        try:
            token = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            raise SystemExit("Set GITHUB_TOKEN/GH_TOKEN or run `gh auth login`.") from exc

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {token}",
            "User-Agent": "5evenTeam-profile-card-generator",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(json.dumps(payload["errors"], indent=2))
    return payload["data"]


def collect() -> dict:
    user = graphql(QUERY, {"login": LOGIN})["user"]
    # Keep the profile repo out of its own counters and language breakdown.
    repos = [
        repo
        for repo in user["repositories"]["nodes"]
        if not repo["isFork"] and repo["name"].lower() != LOGIN.lower()
    ]

    languages: dict[str, dict] = {}
    total_bytes = 0
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or GREEN
            size = int(edge["size"])
            total_bytes += size
            entry = languages.setdefault(name, {"name": name, "color": color, "size": 0})
            entry["size"] += size

    lang_rows = sorted(languages.values(), key=lambda item: item["size"], reverse=True)
    for row in lang_rows:
        row["pct"] = (row["size"] / total_bytes * 100.0) if total_bytes else 0.0

    days = [
        day
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for day in week["contributionDays"]
    ]
    today = dt.date.today()
    counts = {
        dt.date.fromisoformat(day["date"]): int(day["contributionCount"]) for day in days
    }

    current_streak = 0
    cursor_day = today
    if counts.get(cursor_day, 0) == 0:
        cursor_day -= dt.timedelta(days=1)
    while counts.get(cursor_day, 0) > 0:
        current_streak += 1
        cursor_day -= dt.timedelta(days=1)

    longest_streak = 0
    run = 0
    for day in sorted(counts):
        if day > today:
            continue
        if counts[day] > 0:
            run += 1
            longest_streak = max(longest_streak, run)
        else:
            run = 0

    return {
        "login": user["login"],
        "name": user["name"] or user["login"],
        "created": user["createdAt"][:10],
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "repos": repos,
        "repo_count": len(repos),
        "stars": sum(repo["stargazerCount"] for repo in repos),
        "languages": lang_rows,
        "total_bytes": total_bytes,
        "weeks": user["contributionsCollection"]["contributionCalendar"]["weeks"],
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "issues": user["contributionsCollection"]["totalIssueContributions"],
        "prs": user["contributionsCollection"]["totalPullRequestContributions"],
        "reviews": user["contributionsCollection"]["totalPullRequestReviewContributions"],
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "today": today,
    }


def stats_card(data: dict) -> str:
    rows = [
        ("repos", f"{data['repo_count']:,}", TEXT),
        ("stars", f"{data['stars']:,}", GREEN if data["stars"] else TEXT),
        ("followers", f"{data['followers']:,}", TEXT),
        ("following", f"{data['following']:,}", TEXT),
        ("commits · 1y", f"{data['commits']:,}", TEXT),
        ("pull requests", f"{data['prs']:,}", TEXT),
        ("contributions", f"{data['contributions']:,}", GREEN if data["contributions"] else TEXT),
        ("current streak", f"{data['current_streak']}d", GREEN if data["current_streak"] else MUTED),
        ("longest streak", f"{data['longest_streak']}d", TEXT),
        ("issues", f"{data['issues']:,}", TEXT),
        ("reviews", f"{data['reviews']:,}", TEXT),
        ("joined", data["created"], TEXT),
    ]

    body: list[str] = []
    for index, (label, value, color) in enumerate(rows[:6]):
        y = 144 + index * 32
        body.append(f'<text x="28" y="{y}" font-size="11.5" fill="{MUTED}">{esc(label)}</text>')
        body.append(f'<line x1="150" y1="{y - 4}" x2="246" y2="{y - 4}" stroke="{FAINT}" stroke-dasharray="2 4"/>')
        body.append(f'<text x="258" y="{y}" text-anchor="end" font-size="13.5" font-weight="700" fill="{color}">{esc(value)}</text>')

    body.append(f'<line x1="278" y1="130" x2="278" y2="316" stroke="{FAINT}" stroke-dasharray="2 6"/>')

    for index, (label, value, color) in enumerate(rows[6:]):
        y = 144 + index * 32
        body.append(f'<text x="294" y="{y}" font-size="11.5" fill="{MUTED}">{esc(label)}</text>')
        body.append(f'<line x1="414" y1="{y - 4}" x2="510" y2="{y - 4}" stroke="{FAINT}" stroke-dasharray="2 4"/>')
        body.append(f'<text x="532" y="{y}" text-anchor="end" font-size="13.5" font-weight="700" fill="{color}">{esc(value)}</text>')

    return svg_doc(
        560,
        360,
        "5evenTeam@github — gh stats — 80×24",
        "gh stats --all",
        "public profile · trailing 365 days",
        "\n    ".join(body),
        "auto-refresh · daily",
        "5evenTeam",
    )


def langs_card(data: dict) -> str:
    rows = data["languages"][:5]
    body: list[str] = []
    for index, row in enumerate(rows):
        y = 150 + index * 40
        pct = row["pct"]
        bar_width = max(4, round(300 * pct / 100.0))
        body.append(f'<circle cx="34" cy="{y - 4}" r="4" fill="{row["color"]}"/>')
        body.append(f'<text x="48" y="{y}" font-size="13.5" fill="{BRIGHT}">{esc(row["name"])}</text>')
        body.append(f'<rect x="164" y="{y - 12}" width="300" height="8" rx="4" fill="{CHROME}"/>')
        body.append(f'<rect x="164" y="{y - 12}" width="{bar_width}" height="8" rx="4" fill="{row["color"]}"/>')
        body.append(f'<text x="532" y="{y}" text-anchor="end" font-size="12" fill="{TEXT}">{pct:.1f}%</text>')

    if not rows:
        body.append(f'<text x="28" y="160" font-size="13" fill="{MUTED}">no language data yet</text>')

    return svg_doc(
        560,
        360,
        "5evenTeam@github — top languages — 80×24",
        "gh top-langs --by bytes",
        "public repos · linguist sizes",
        "\n    ".join(body),
        f"total {fmt_bytes(data['total_bytes'])}",
        "5evenTeam",
    )


def activity_card(data: dict) -> str:
    weeks = data["weeks"]
    cell = 14
    gap = 3
    step = cell + gap
    grid_width = len(weeks) * step - gap
    x0 = max(100, (1180 - grid_width) // 2)
    y0 = 128
    today = data["today"]

    body: list[str] = []

    last_month = None
    for col, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        first = dt.date.fromisoformat(days[0]["date"])
        if first.month != last_month:
            x = x0 + col * step
            anchor = "start" if col == 0 else "middle"
            body.append(f'<text x="{x}" y="114" text-anchor="{anchor}" font-size="10" fill="{MUTED}">{calendar.month_abbr[first.month]}</text>')
            last_month = first.month

    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append(f'<text x="{x0 - 18}" y="{y0 + row * step + 11}" text-anchor="end" font-size="9.5" fill="{DIM}">{label}</text>')

    def heat(count: int) -> str:
        if count <= 0:
            return "#161b22"
        if count == 1:
            return "#0e4429"
        if count == 2:
            return "#006d32"
        if count == 3:
            return "#26a641"
        return GREEN_BRIGHT

    for col, week in enumerate(weeks):
        for row, day in enumerate(week["contributionDays"]):
            date = dt.date.fromisoformat(day["date"])
            count = int(day["contributionCount"])
            x = x0 + col * step
            y = y0 + row * step
            if date > today:
                body.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{BODY}" stroke="{FAINT}"/>')
                continue
            stroke = f' stroke="{GREEN}" stroke-width="1.5"' if date == today else ""
            body.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{heat(count)}"{stroke}>'
                f'<title>{day["date"]} · {count} contribution{"s" if count != 1 else ""}</title></rect>'
            )

    legend_y = 270
    body.append(f'<text x="880" y="{legend_y}" text-anchor="end" font-size="10" fill="{MUTED}">less</text>')
    for index, color in enumerate(("#161b22", "#0e4429", "#006d32", "#26a641", GREEN_BRIGHT)):
        body.append(f'<rect x="{892 + index * 18}" y="{legend_y - 10}" width="12" height="12" rx="2" fill="{color}"/>')
    body.append(f'<text x="992" y="{legend_y}" font-size="10" fill="{MUTED}">more</text>')

    body.append(f'<text x="1152" y="76" text-anchor="end" font-size="10.5" fill="{MUTED}">contributions</text>')
    body.append(f'<text x="1152" y="98" text-anchor="end" font-size="20" font-weight="700" fill="{GREEN}">{data["contributions"]:,}</text>')
    body.append(f'<text x="1152" y="114" text-anchor="end" font-size="10" fill="{MUTED}">current streak {data["current_streak"]}d</text>')

    return svg_doc(
        1180,
        320,
        "5evenTeam@github — contribution graph — 160×24",
        "gh contributions --last 365d",
        f"public calendar · joined {data['created']}",
        "\n    ".join(body),
        "auto-refresh · daily",
        "5evenTeam",
    )


def repos_card(data: dict) -> str:
    body: list[str] = []
    header_y = 116
    body.append(f'<text x="36" y="{header_y}" font-size="9.5" letter-spacing="1.5" fill="{DIM}">REPO</text>')
    body.append(f'<text x="320" y="{header_y}" font-size="9.5" letter-spacing="1.5" fill="{DIM}">LANG</text>')
    body.append(f'<text x="480" y="{header_y}" text-anchor="end" font-size="9.5" letter-spacing="1.5" fill="{DIM}">STARS</text>')
    body.append(f'<text x="560" y="{header_y}" font-size="9.5" letter-spacing="1.5" fill="{DIM}">DESCRIPTION</text>')
    body.append(f'<line x1="36" y1="{header_y + 10}" x2="1144" y2="{header_y + 10}" stroke="{FAINT}"/>')

    for index, repo in enumerate(data["repos"][:6]):
        y = 158 + index * 44
        language = repo.get("primaryLanguage") or {}
        lang_name = language.get("name") or "—"
        lang_color = language.get("color") or DIM
        stars = repo["stargazerCount"]
        star_color = YELLOW if stars else MUTED
        body.append(f'<text x="24" y="{y}" font-size="13" fill="{GREEN}">›</text>')
        body.append(f'<text x="36" y="{y}" font-size="15" font-weight="700" fill="{BRIGHT}">{esc(repo["name"])}</text>')
        body.append(f'<circle cx="320" cy="{y - 4}" r="4" fill="{lang_color}"/>')
        body.append(f'<text x="334" y="{y}" font-size="12.5" fill="{TEXT}">{esc(lang_name)}</text>')
        body.append(f'<text x="480" y="{y}" text-anchor="end" font-size="13" fill="{star_color}">★ {stars}</text>')
        body.append(f'<text x="560" y="{y}" font-size="12.5" fill="{MUTED}">{esc(truncate(repo.get("description"), 74))}</text>')
        if index < min(6, len(data["repos"])) - 1:
            body.append(f'<line x1="36" y1="{y + 21}" x2="1144" y2="{y + 21}" stroke="{FAINT}" opacity="0.65"/>')

    if not data["repos"]:
        body.append(f'<text x="36" y="158" font-size="13" fill="{MUTED}">no public repositories yet</text>')

    return svg_doc(
        1180,
        450,
        "5evenTeam@github — projects — 160×24",
        "ls -lh ~/projects",
        "public repos · sorted by last update",
        "\n    ".join(body),
        f"{data['repo_count']} public repos · {data['stars']} stars",
        "github.com/5evenTeam",
    )


def main() -> None:
    data = collect()
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "stats.svg").write_text(stats_card(data), encoding="utf-8")
    (ASSETS / "langs.svg").write_text(langs_card(data), encoding="utf-8")
    (ASSETS / "activity.svg").write_text(activity_card(data), encoding="utf-8")
    (ASSETS / "repos.svg").write_text(repos_card(data), encoding="utf-8")
    print(
        f"generated cards for {data['login']}: "
        f"{data['repo_count']} repos, {data['stars']} stars, "
        f"{data['contributions']} contributions, "
        f"{data['current_streak']}d current streak"
    )


if __name__ == "__main__":
    main()
