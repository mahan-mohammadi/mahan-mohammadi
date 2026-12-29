#!/usr/bin/env python3
"""Auto-update the dynamic section of the profile README.

Fetches repo stats from the GitHub API and rewrites everything between
<!-- START:dynamic --> and <!-- END:dynamic --> in README.md.
Run from the repository root (the Action does this automatically).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "mahan-mohammadi")
README = os.environ.get("README_PATH", "README.md")
START = "<!-- START:dynamic -->"
END = "<!-- END:dynamic -->"
MAX_REPOS = 5


def gh_api(path: str) -> dict | list:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-readme-updater",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def language_badge(lang: str) -> str:
    colors = {
        "C": "A80000", "C++": "00599C", "Python": "3572A5", "TeX": "3D6117",
        "HTML": "e34c26", "Jupyter Notebook": "DA5B0B", "Shell": "89e051",
        "GLSL": "5686a5", "OpenCL": "#8f5902", "CMake": "da3434",
    }
    color = colors.get(lang, "8b949e")
    label = lang.replace("-", "--").replace(" ", "%20")
    return f"![{lang}](https://img.shields.io/badge/{label}-{color}?style=flat-square&logoColor=white)"


def main() -> int:
    repos = gh_api(f"/users/{USER}/repos?per_page=100&sort=pushed")
    profile_repo = f"{USER.lower()}/{USER.lower()}"  # owner/name of the profile repo
    repos = [
        r for r in repos
        if not r.get("fork") and not r.get("archived")
        and r["full_name"].lower() != profile_repo
    ]

    total_stars = sum(r["stargazers_count"] for r in repos)
    langs: dict[str, int] = {}
    for r in repos:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1

    top_langs = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)[:8]
    recent = sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[:MAX_REPOS]

    lines = []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines.append(f"<p><sub>last update: <b>{now}</b></sub></p>")
    lines.append("")
    lines.append(
        f"**{len(repos)}** original public repos · "
        f"**{total_stars}** stars · most often in "
        + " ".join(language_badge(l) for l, _ in top_langs[:5])
    )
    lines.append("")
    lines.append("**Recently pushed:**")
    lines.append("")
    for r in recent:
        desc = (r.get("description") or "").strip()
        desc = (desc[:70] + "…") if len(desc) > 70 else desc
        lines.append(f"- [`{r['name']}`](https://github.com/{USER}/{r['name']})"
                     + (f" — {desc}" if desc else ""))
    dynamic = "\n".join(lines) + "\n"

    text = open(README, encoding="utf-8").read()
    if START not in text or END not in text:
        print("dynamic markers missing from README; nothing to update", file=sys.stderr)
        return 1
    pre, _, rest = text.partition(START)
    _, _, post = rest.partition(END)
    new = pre + START + "\n" + dynamic + END + post

    if new == text:
        print("no changes")
        return 0
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"README updated ({len(repos)} repos, {total_stars} stars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
