#!/usr/bin/env python3
"""Refresh the marked dynamic section of the profile README using GitHub's REST API."""
from __future__ import annotations

import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

USERNAME = os.environ.get("GITHUB_USERNAME", "mahan-mohammadi")
TOKEN = os.environ.get("GITHUB_TOKEN")
README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- START:dynamic -->"
END = "<!-- END:dynamic -->"
API = "https://api.github.com"
SESSION = requests.Session()
SESSION.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": f"{USERNAME}-profile-readme-updater",
})
if TOKEN:
    SESSION.headers["Authorization"] = f"Bearer {TOKEN}"


def get_json(url: str):
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def language_totals(repos: list[dict]) -> Counter:
    totals = Counter()
    for repo in repos:
        if repo.get("fork") or repo.get("archived"):
            continue
        try:
            totals.update(get_json(repo["languages_url"]))
        except requests.RequestException as exc:
            print(f"Warning: could not read languages for {repo['name']}: {exc}", file=sys.stderr)
    return totals


def render_dynamic() -> str:
    repos = get_json(f"{API}/users/{USERNAME}/repos?per_page=100&sort=pushed&type=owner")
    own_repos = [r for r in repos if not r.get("fork") and not r.get("archived")]
    stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    languages = language_totals(own_repos)
    total_bytes = sum(languages.values())

    lines = [
        f"**Public repositories:** {len(own_repos)} · **Total stars:** {stars}",
        "",
        "### Top languages",
    ]
    if total_bytes:
        for language, size in languages.most_common(6):
            pct = size / total_bytes * 100
            blocks = max(1, round(pct / 5))
            lines.append(f"- **{language}** — {pct:.1f}% `{'█' * blocks}`")
    else:
        lines.append("_No language data returned by the GitHub API._")

    lines += ["", "### Recently updated"]
    recent = sorted(own_repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:5]
    if recent:
        for repo in recent:
            pushed = repo.get("pushed_at")
            if pushed:
                dt = datetime.fromisoformat(pushed.replace("Z", "+00:00"))
                date = dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
            else:
                date = "unknown"
            description = (repo.get("description") or "No description").replace("\n", " ").strip()
            if len(description) > 100:
                description = description[:97] + "..."
            lines.append(
                f"- [{repo['name']}]({repo['html_url']}) — {description} "
                f"· ★ {repo.get('stargazers_count', 0)} · pushed {date}"
            )
    else:
        lines.append("_No public repositories found._")

    lines += [
        "",
        f"<sub>Fetched from the GitHub API · updated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}.</sub>",
    ]
    return "\n".join(lines)


def main() -> int:
    if not README.exists():
        print(f"README not found: {README}", file=sys.stderr)
        return 1
    original = README.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        print("README must contain exactly one START and one END marker.", file=sys.stderr)
        return 1
    before, remainder = original.split(START, 1)
    _, after = remainder.split(END, 1)
    replacement = f"{START}\n{render_dynamic()}\n{END}"
    updated = before + replacement + after
    if updated != original:
        README.write_text(updated, encoding="utf-8")
        print("Dynamic README section updated.")
    else:
        print("README is already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
