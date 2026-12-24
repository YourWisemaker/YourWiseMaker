"""Refresh assets/stats.svg on GitHub, private repos included.

Runs daily from launchd on Arief's Mac, using the local gh login. It can't run in
Actions: one of the orgs blocks classic tokens and a fine-grained token covers one owner.
Use --dry-run to print the card without publishing it.
"""
import base64
import json
import re
import subprocess
import sys

LOGIN = "YourWisemaker"
CARD = "repos/YourWisemaker/YourWiseMaker/contents/assets/stats.svg"
COMMITS = "Commits (last 12 months)"
# Not a GitHub account, so the daily commit doesn't count as a contribution.
BOT = {"name": "stats-card job", "email": "stats-card@localhost"}
QUERY = """query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, first: 100, orderBy: {field: STARGAZERS, direction: DESC}) { nodes { stargazerCount } }
    pullRequests { totalCount }
    merged: pullRequests(states: MERGED) { totalCount }
    issues { totalCount }
    contributionsCollection { totalCommitContributions }
  }
}"""


def gh(*args, body=None):
    out = subprocess.run(
        ["gh", "api", *args], input=body, check=True, stdout=subprocess.PIPE, text=True, timeout=60,
    ).stdout
    return json.loads(out)


def rows(data):
    user = data["user"]
    return [
        ("Stars earned", sum(r["stargazerCount"] for r in user["repositories"]["nodes"])),
        (COMMITS, user["contributionsCollection"]["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Pull requests merged", user["merged"]["totalCount"]),
        ("Issues opened", user["issues"]["totalCount"]),
    ]


def check_drop(stats, published):
    """Losing access to an org lowers the commit count without an error, so stop on a big drop."""
    old = int(re.search(re.escape(COMMITS) + r": ([\d,]+)", published)[1].replace(",", ""))
    new = dict(stats)[COMMITS]
    if new < old * 0.75:
        raise SystemExit(f"Commits fell from {old:,} to {new:,}, not publishing. Check gh's repo access")


def render(stats):
    label = ", ".join(f"{name}: {value:,}" for name, value in stats)
    lines = "\n".join(
        f'  <text x="25" y="{75 + i * 27}">{name}</text>'
        f'<text x="442" y="{75 + i * 27}" text-anchor="end" class="n">{value:,}</text>'
        for i, (name, value) in enumerate(stats)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="467" height="220" viewBox="0 0 467 220" role="img" aria-label="{label}">
  <style>text {{ font: 600 14px 'Segoe UI', Ubuntu, Sans-Serif; fill: #38bdae }} .t {{ font-size: 18px; fill: #70a5fd }} .n {{ fill: #bf91f3 }} .s {{ font-size: 11px; font-weight: 400 }}</style>
  <rect width="467" height="220" rx="4.5" fill="#1a1b27"/>
  <text x="25" y="38" class="t">Arief Fitranto's GitHub Stats</text>
{lines}
  <text x="25" y="207" class="s">Public and private repos</text>
</svg>
"""


def main():
    stats = rows(gh("graphql", "-f", f"query={QUERY}", "-f", f"login={LOGIN}")["data"])
    card = render(stats)
    if "--dry-run" in sys.argv:
        print(card)
        return
    current = gh(CARD)
    published = base64.b64decode(current["content"]).decode()
    check_drop(stats, published)
    if card == published:
        print("No change")
        return
    gh("-X", "PUT", CARD, "--input", "-", body=json.dumps({
        "message": "Refresh stats card",
        "content": base64.b64encode(card.encode()).decode(),
        "sha": current["sha"],
        "author": BOT,
        "committer": BOT,
    }))
    print("Published", dict(stats))


if __name__ == "__main__":
    main()
