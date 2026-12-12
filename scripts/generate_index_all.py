#!/usr/bin/env python3
"""Build the site's generated pages from the issue folders.

- public/archive/index.html : archive hub, grouped by year
- public/index.html         : redirect to the latest issue
- public/.nojekyll          : keeps GitHub Pages from processing the output

Issues are read from public/<year>/<week>/index.html (ISO weeks). Preview
images come from the R2 bucket when the matching og_image.jpg exists locally.
"""

import datetime
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
ASSETS = ROOT / "assets"
R2_URL = "https://pub-a487484fbe344fe49a0e3237a2c1fafc.r2.dev"

# Extra pages that can sit next to an issue's index.html
EXTRA_LABELS = {"news.html": "Viewer", "a.html": "Variant A"}

CSS = """
:root { color-scheme: dark; --bg: #0e0f13; --panel: #171922; --line: #262a36;
        --text: #e7e9ee; --muted: #8b90a0; --accent: #7aa2f7; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text);
       font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { padding: 56px 24px 24px; max-width: 1200px; margin: 0 auto; }
h1 { margin: 0 0 8px; font-size: 40px; letter-spacing: -0.02em; }
.lede { color: var(--muted); margin: 0 0 24px; }
.hero { display: inline-block; background: var(--accent); color: #0b0d12;
        text-decoration: none; padding: 10px 16px; border-radius: 8px; font-weight: 600; }
nav.years { max-width: 1200px; margin: 0 auto; padding: 0 24px 8px;
            display: flex; flex-wrap: wrap; gap: 8px; }
nav.years a { color: var(--muted); text-decoration: none; border: 1px solid var(--line);
              padding: 4px 12px; border-radius: 999px; font-size: 14px; }
nav.years a:hover { color: var(--text); border-color: var(--accent); }
main { max-width: 1200px; margin: 0 auto; padding: 16px 24px 64px; }
section { margin-top: 40px; }
section h2 { font-size: 22px; margin: 0 0 16px; padding-bottom: 8px; border-bottom: 1px solid var(--line); }
section h2 span { color: var(--muted); font-size: 15px; font-weight: 400; margin-left: 8px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
.grid.compact { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; margin-top: 16px; }
.card.compact { padding: 10px 12px; }
.card.compact .week { font-size: 15px; }
.card.compact .meta { padding: 0; }
.card { display: flex; flex-direction: column; background: var(--panel); border: 1px solid var(--line);
        border-radius: 12px; overflow: hidden; text-decoration: none; color: inherit; transition: border-color .15s; }
.card:hover { border-color: var(--accent); }
.thumb { aspect-ratio: 16 / 9; background: linear-gradient(135deg, #1f2433, #12141c);
         background-size: cover; background-position: center; display: flex;
         align-items: center; justify-content: center; color: var(--muted);
         font-size: 36px; font-weight: 700; }
.meta { padding: 12px 14px 4px; }
.meta .week { font-weight: 600; }
.meta .dates { color: var(--muted); font-size: 14px; }
.extras { padding: 4px 14px 14px; display: flex; gap: 8px; flex-wrap: wrap; }
.extras span { color: var(--accent); font-size: 13px; }
footer { color: var(--muted); font-size: 13px; text-align: center; padding: 24px; }
"""


def load_issues():
    issues = []
    for year_dir in PUBLIC.glob("[0-9][0-9][0-9][0-9]"):
        for week_dir in year_dir.glob("[0-9][0-9]"):
            if not (week_dir / "index.html").exists():
                continue
            year, week = int(year_dir.name), int(week_dir.name)
            extras = [p.name for p in sorted(week_dir.glob("*.html"))
                      if p.name != "index.html" and p.name in EXTRA_LABELS]
            og_local = ASSETS / f"slide_{year}_{week:02d}" / "og_image.jpg"
            issues.append({
                "year": year,
                "week": week,
                "extras": extras,
                "og_url": f"{R2_URL}/slide_{year}_{week:02d}/og_image.jpg" if og_local.exists() else None,
            })
    issues.sort(key=lambda i: (i["year"], i["week"]), reverse=True)
    return issues


def week_dates(year, week):
    try:
        start = datetime.date.fromisocalendar(year, week, 1)
    except ValueError:
        return ""
    end = start + datetime.timedelta(days=6)
    if start.month == end.month:
        return f"{start:%b} {start.day}–{end.day}"
    return f"{start:%b} {start.day} – {end:%b} {end.day}"


def issue_href(issue):
    """Link from archive/ (one level below public/) to an issue."""
    return f"../{issue['year']}/{issue['week']:02d}/index.html"


def compact_card(issue):
    """Text-only card for issues without a preview image."""
    year, week = issue["year"], issue["week"]
    extras = "".join(f"<span>{EXTRA_LABELS[e]}</span>" for e in issue["extras"])
    extras_block = f'<div class="extras">{extras}</div>' if extras else ""
    return (
        f'<a class="card compact" href="{issue_href(issue)}">'
        f'<div class="meta"><div class="week">Week {week:02d}</div>'
        f'<div class="dates">{html.escape(week_dates(year, week))}</div></div>'
        f"{extras_block}</a>"
    )


def card(issue):
    year, week = issue["year"], issue["week"]
    if not issue["og_url"]:
        return compact_card(issue)
    if issue["og_url"]:
        thumb = f'<div class="thumb" style="background-image:url(\'{issue["og_url"]}\')"></div>'
    else:
        thumb = f'<div class="thumb">{week:02d}</div>'
    extras = "".join(f"<span>{EXTRA_LABELS[e]}</span>" for e in issue["extras"])
    extras_block = f'<div class="extras">{extras}</div>' if extras else ""
    return (
        f'<a class="card" href="{issue_href(issue)}">{thumb}'
        f'<div class="meta"><div class="week">Week {week:02d}</div>'
        f'<div class="dates">{html.escape(week_dates(year, week))}</div></div>'
        f"{extras_block}</a>"
    )


def render_hub(issues):
    years = sorted({i["year"] for i in issues}, reverse=True)
    latest = issues[0] if issues else None
    total = len(issues)

    nav = "".join(f'<a href="#y{y}">{y}</a>' for y in years)
    sections = []
    for y in years:
        year_issues = [i for i in issues if i["year"] == y]
        with_preview = [i for i in year_issues if i["og_url"]]
        without = [i for i in year_issues if not i["og_url"]]
        grids = f'<div class="grid">{"".join(card(i) for i in with_preview)}</div>' if with_preview else ""
        if without:
            grids += f'<div class="grid compact">{"".join(compact_card(i) for i in without)}</div>'
        sections.append(
            f'<section id="y{y}"><h2>{y}<span>{len(year_issues)} issues</span></h2>{grids}</section>'
        )

    hero = ""
    if latest:
        hero = (f'<a class="hero" href="{issue_href(latest)}">'
                f'Latest issue: {latest["year"]} · week {latest["week"]:02d}</a>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ML NEWS / Archive</title>
    <style>{CSS}</style>
</head>
<body>
<header>
    <h1>ML NEWS</h1>
    <p class="lede">Weekly AI news digest. {total} issues, {len(years)} years.</p>
    {hero}
</header>
<nav class="years">{nav}</nav>
<main>
{''.join(sections)}
</main>
<footer>Generated by scripts/generate_index_all.py</footer>
</body>
</html>
"""


def render_root_redirect(latest):
    target = f"{latest['year']}/{latest['week']:02d}/index.html"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="0;url={target}">
    <link rel="canonical" href="{target}">
    <title>ML NEWS / Redirecting to the latest issue</title>
    <script>location.replace("{target}");</script>
</head>
<body>
    <p>Redirecting to the latest issue: <a href="{target}">{target}</a></p>
</body>
</html>
"""


def main():
    issues = load_issues()
    archive_dir = PUBLIC / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    (archive_dir / "index.html").write_text(render_hub(issues), encoding="utf-8")
    if issues:
        (PUBLIC / "index.html").write_text(render_root_redirect(issues[0]), encoding="utf-8")
    (PUBLIC / ".nojekyll").touch()
    print(f"Archive: {archive_dir / 'index.html'} ({len(issues)} issues)")
    if issues:
        print(f"Root redirect -> {issues[0]['year']}/{issues[0]['week']:02d}")


if __name__ == "__main__":
    main()
