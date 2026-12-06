"""What the library's users ask for: open requests on its public issue tracker.

A snapshot is kept in assets/requests*.json, so runs do not depend on GitHub.
`python -m taskfactory requests` takes a new one.
"""

from __future__ import annotations

import json
import re
import urllib.request
from datetime import date
from pathlib import Path

from .config import REPO

SNAPSHOT = Path(__file__).parent / "assets" / (
    "requests.json" if REPO.name == "click" else f"requests-{REPO.name}.json")
API = REPO.url.removesuffix(".git").replace("github.com", "api.github.com/repos")


def _pages(kind: str) -> list[dict]:
    items: list[dict] = []
    for page in range(1, 20):
        request = urllib.request.Request(f"{API}/{kind}?state=open&per_page=100&page={page}",
                                         headers={"User-Agent": "taskfactory"})
        with urllib.request.urlopen(request, timeout=60) as r:
            batch = json.loads(r.read())
        items += batch
        if len(batch) < 100:
            break
    return items


def select(issues: list[dict], pulls: list[dict]) -> list[dict]:
    """Open requests that nobody has an open pull request for, most wanted first."""
    started = {int(n) for p in pulls for n in re.findall(r"#(\d+)", f"{p['title']} {p['body'] or ''}")}
    found = []
    for issue in issues:
        labels = {label["name"] for label in issue["labels"]}
        if "pull_request" in issue or issue["number"] in started or (labels and labels <= REPO.not_features):
            continue
        found.append({"number": issue["number"], "title": issue["title"], "url": issue["html_url"],
                      "upvotes": issue["reactions"]["+1"], "comments": issue["comments"],
                      "excerpt": " ".join((issue["body"] or "").split())[:600]})
    return sorted(found, key=lambda r: (-r["upvotes"] * 2 - r["comments"], r["number"]))[:80]


def refresh() -> int:
    chosen = select(_pages("issues"), _pages("pulls"))
    SNAPSHOT.write_text(json.dumps({"taken_on": date.today().isoformat(), "requests": chosen},
                                   indent=1, ensure_ascii=False) + "\n")
    return len(chosen)


def load() -> dict[int, dict]:
    return {r["number"]: r for r in json.loads(SNAPSHOT.read_text())["requests"]}
