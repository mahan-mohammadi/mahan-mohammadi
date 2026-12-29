```python
#!/usr/bin/env python3
"""Automatically update the profile README and generate SVG statistics cards."""

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlencode

USER = (
    os.environ.get("GITHUB_USERNAME")
    or os.environ.get("GH_USER")
    or "mahan-mohammadi"
)

README = Path(os.environ.get("README_PATH", "README.md"))
ASSETS = Path("assets")

START = "<!-- START:dynamic -->"
END = "<!-- END:dynamic -->"

MAX_REPOS = 5

LANGUAGE_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "Python": "#3572A5",
    "TeX": "#3D6117",
    "HTML": "#e34c26",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051",
    "GLSL": "#5686a5",
    "OpenCL": "#8f5902",
    "CMake": "#da3434",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Rust": "#dea584",
    "Java": "#b07219",
    "Go": "#00ADD8",
    "C#": "#178600",
    "CSS": "#563d7c",
}


def gh_api(path: str) -> dict | list:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    request = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-readme-updater",
            **(
                {"Authorization": f"Bearer {token}"}
                if token else {}
            ),
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_repositories() -> list:
    """Fetch all public repositories, handling GitHub API pagination."""

    repositories = []
    page = 1

    while True:
        params = urlencode({
            "per_page": 100,
            "page": page,
            "sort": "pushed",
        })

        batch = gh_api(f"/users/{USER}/repos?{params}")

        if not batch:
            break

        repositories.extend(batch)

        if len(batch) < 100:
            break

        page += 1

    profile_repo = f"{USER.lower()}/{USER.lower()}"

    return [
        repo for repo in repositories
        if not repo.get("fork")
        and not repo.get("archived")
        and repo["full_name"].lower() != profile_repo
    ]


def language_badge(language: str) -> str:
    colors = {
        "C": "A80000",
        "C++": "00599C",
        "Python": "3572A5",
        "TeX": "3D6117",
        "HTML": "e34c26",
        "Jupyter Notebook": "DA5B0B",
        "Shell": "89e051",
        "GLSL": "5686a5",
        "OpenCL": "8f5902",
        "CMake": "da3434",
    }

    color = colors.get(language, "8b949e")
    label = language.replace("-", "--").replace(" ", "%20")

    return (
        f"![{language}](https://img.shields.io/badge/"
        f"{label}-{color}?style=flat-square&logoColor=white)"
    )


def svg_header(width: int, height: int, title: str) -> list:
    """Return the common SVG opening elements."""

    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{escape(title)}">'
        ),
        """
        <defs>
          <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#161b22"/>
            <stop offset="100%" stop-color="#0d1117"/>
          </linearGradient>
        </defs>
        """,
        '<rect width="100%" height="100%" rx="12" fill="url(#background)"/>',
        '<rect x="0.5" y="0.5" width="99%" height="99%" rx="12" '
        'fill="none" stroke="#30363d"/>',
        """
        <style>
          text {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI",
                         Helvetica, Arial, sans-serif;
          }
          .title { fill: #c9d1d9; font-size: 15px; font-weight: 600; }
          .muted { fill: #8b949e; font-size: 11px; }
          .value { fill: #f0f6fc; font-size: 25px; font-weight: 650; }
          .label { fill: #c9d1d9; font-size: 12px; }
        </style>
        """,
    ]


def generate_stats_svg(repo_count: int, stars: int, languages: dict):
    """Generate the GitHub statistics card."""

    width = 460
    height = 190

    svg = svg_header(width, height, "GitHub statistics")

    svg.extend([
        '<text x="24" y="32" class="title">GitHub Statistics</text>',
        '<text x="24" y="49" class="muted">Public, original repositories</text>',
    ])

    stats = [
        ("Repositories", repo_count),
        ("Total Stars", stars),
        ("Languages", len(languages)),
    ]

    positions = [24, 176, 328]

    for (label, value), x in zip(stats, positions):
        svg.append(
            f'<rect x="{x}" y="72" width="132" height="82" '
            'rx="8" fill="#21262d" stroke="#30363d"/>'
        )
        svg.append(
            f'<text x="{x + 14}" y="108" class="value">'
            f'{value:,}</text>'
        )
        svg.append(
            f'<text x="{x + 14}" y="132" class="label">'
            f'{escape(label)}</text>'
        )

    svg.extend([
        '<text x="24" y="176" class="muted">'
        'Generated automatically with GitHub Actions</text>',
        '</svg>',
    ])

    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "github-stats.svg").write_text(
        "\n".join(svg), encoding="utf-8"
    )


def generate_languages_svg(languages: dict):
    """Generate a primary-language distribution card."""

    width = 460
    height = 250

    svg = svg_header(width, height, "Top programming languages")

    svg.append(
        '<text x="24" y="32" class="title">Top Languages</text>'
    )
    svg.append(
        '<text x="24" y="49" class="muted">'
        'Distribution by repository primary language</text>'
    )

    total = sum(languages.values())

    if total == 0:
        svg.append(
            '<text x="24" y="100" class="label">'
            'No language data available</text>'
        )
    else:
        sorted_languages = sorted(
            languages.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:8]

        bar_x = 24
        bar_y = 68
        bar_width = 412
        bar_height = 8

        # Distribution bar
        current_x = bar_x

        for language, count in sorted_languages:
            percentage = count / total
            segment_width = bar_width * percentage
            color = LANGUAGE_COLORS.get(language, "#8b949e")

            svg.append(
                f'<rect x="{current_x:.2f}" y="{bar_y}" '
                f'width="{segment_width:.2f}" height="{bar_height}" '
                f'fill="{color}"/>'
            )

            current_x += segment_width

        # Language labels and percentages
        for index, (language, count) in enumerate(sorted_languages):
            column = index % 2
            row = index // 2

            x = 24 + column * 215
            y = 110 + row * 32

            percentage = count / total * 100
            color = LANGUAGE_COLORS.get(language, "#8b949e")

            svg.append(
                f'<circle cx="{x + 5}" cy="{y - 4}" r="4" '
                f'fill="{color}"/>'
            )
            svg.append(
                f'<text x="{x + 16}" y="{y}" class="label">'
                f'{escape(language)}</text>'
            )
            svg.append(
                f'<text x="{x + 190}" y="{y}" '
                f'class="muted" text-anchor="end">'
                f'{percentage:.1f}%</text>'
            )

    svg.extend([
        '<text x="24" y="230" class="muted">'
        'Based on GitHub repository primary-language metadata</text>',
        '</svg>',
    ])

    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "top-languages.svg").write_text(
        "\n".join(svg), encoding="utf-8"
    )


def update_readme(repos: list, total_stars: int, languages: dict):
    """Update the marked dynamic section in README.md."""

    top_langs = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:8]

    recent = sorted(
        repos,
        key=lambda repo: repo["pushed_at"] or "",
        reverse=True,
    )[:MAX_REPOS]

    lines = []

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines.append(f"<p><sub>last update: <b>{now}</b></sub></p>")
    lines.append("")

    lines.append(
        f"**{len(repos)}** original public repos · "
        f"**{total_stars}** stars · most often in "
        + " ".join(
            language_badge(language)
            for language, _ in top_langs[:5]
        )
    )

    lines.append("")
    lines.append("**Recently pushed:**")
    lines.append("")

    for repo in recent:
        description = (repo.get("description") or "").strip()
        description = (
            description[:70] + "…"
            if len(description) > 70
            else description
        )

        lines.append(
            f"- [`{repo['name']}`]"
            f"(https://github.com/{USER}/{repo['name']})"
            + (f" — {description}" if description else "")
        )

    dynamic = "\n".join(lines) + "\n"

    if not README.exists():
        print(f"README not found: {README}", file=sys.stderr)
        return 1

    text = README.read_text(encoding="utf-8")

    if START not in text or END not in text:
        print(
            "Dynamic markers missing from README; nothing to update",
            file=sys.stderr,
        )
        return 1

    pre, _, rest = text.partition(START)
    _, _, post = rest.partition(END)

    new = pre + START + "\n" + dynamic + END + post

    if new == text:
        print("README dynamic section unchanged")
        return 0

    README.write_text(new, encoding="utf-8")
    print(f"README updated ({len(repos)} repos, {total_stars} stars)")

    return 0


def main() -> int:
    print(f"Fetching repositories for {USER}...")

    repos = fetch_repositories()

    total_stars = sum(
        repo["stargazers_count"]
        for repo in repos
    )

    languages = {}

    for repo in repos:
        language = repo.get("language")

        if language:
            languages[language] = languages.get(language, 0) + 1

    print("Generating SVG cards...")

    generate_stats_svg(
        repo_count=len(repos),
        stars=total_stars,
        languages=languages,
    )

    generate_languages_svg(languages)

    print("Generated:")
    print(f"  {ASSETS / 'github-stats.svg'}")
    print(f"  {ASSETS / 'top-languages.svg'}")

    return update_readme(repos, total_stars, languages)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Updater failed: {error}", file=sys.stderr)
        raise
```
