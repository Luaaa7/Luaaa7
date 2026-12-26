"""Actualiza el panel de actividad del perfil con las contribuciones de GitHub.

Lee el calendario del último año y genera assets/activity-es.svg y activity-en.svg.
"""
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = ["#24161a", "#5c1422", "#9c1a30", "#e0304a", "#ff8a9a"]
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
QUERY = """query($user:String!){user(login:$user){contributionsCollection{
totalCommitContributions totalPullRequestContributions
totalPullRequestReviewContributions totalIssueContributions
contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""
LEFT, TOP, STEP, SIZE = 46, 158, 22.45, 17.5


def fetch(user, token):
    """Devuelve (total, porcentajes, semanas) según lo que GitHub muestra al público."""
    body = json.dumps({"query": QUERY, "variables": {"user": user}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", body, {"Authorization": f"Bearer {token}"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(f"GitHub respondió con un error: {data['errors']}")
    info = data["data"]["user"]["contributionsCollection"]
    counts = [
        info["totalCommitContributions"],
        info["totalPullRequestContributions"],
        info["totalPullRequestReviewContributions"],
    ]
    base = max(1, sum(counts) + info["totalIssueContributions"])
    weeks = [
        [(d["date"], d["weekday"], LEVELS.index(d["contributionLevel"])) for d in w["contributionDays"]]
        for w in info["contributionCalendar"]["weeks"]
    ]
    return info["contributionCalendar"]["totalContributions"], [round(100 * c / base) for c in counts], weeks


def number(text, x, y, scale, glyphs, anchor="start"):
    """Escribe un número con los trazos guardados en numeros.json."""
    width = sum(glyphs[c][1] for c in text) * scale
    x -= width if anchor == "end" else 0
    out = []
    for char in text:
        path, advance = glyphs[char]
        out.append(f'<path transform="translate({x:.1f} {y}) scale({scale})" d="{path}"/>')
        x += advance * scale
    return "".join(out)


def draw(total, shares, weeks, lang):
    glyphs = json.loads((ROOT / "scripts" / "numeros.json").read_text(encoding="utf-8"))
    out = [f'<g fill="#f7ecea">{number(f"{total:,}", 44, 92, 0.6, glyphs)}</g>']
    for i, share in enumerate(shares):
        x = 700 + 184 * i
        out.append(f'<g fill="#f7ecea">{number(f"{share}%", x, 70, 0.32, glyphs)}</g>')
        out.append(f'<rect x="{x}" y="112" width="{max(3, 160 * share / 100):.1f}" height="6" rx="3" fill="#e0304a"/>')
    last = weeks[0][0][0][5:7]
    for i, week in enumerate(weeks):
        x = LEFT + STEP * i
        cells = "".join(
            f'<rect x="{x:.1f}" y="{TOP + STEP * day:.1f}" width="{SIZE}" height="{SIZE}" rx="4" fill="{COLORS[level]}"/>'
            for _, day, level in week
        )
        out.append(f'<g class="w" style="animation-delay:{i * 0.07 - 6:.2f}s">{cells}</g>')
        month = week[0][0][5:7]
        if month != last and i < len(weeks) - 2:
            out.append(f'<use href="#m{month}" x="{x:.0f}" y="342"/>')
        last = month
    template = (ROOT / "scripts" / f"panel-{lang}.svg").read_text(encoding="utf-8")
    svg = template.replace("<!--DATOS-->", "".join(out)).replace("{TOTAL}", f"{total:,}")
    (ROOT / "assets" / f"activity-{lang}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    result = fetch(os.environ["GITHUB_USER"], os.environ["GITHUB_TOKEN"])
    for language in ("es", "en"):
        draw(*result, language)
