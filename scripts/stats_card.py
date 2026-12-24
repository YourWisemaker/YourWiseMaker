"""Print a stats card SVG, private repos included. Needs gh, logged in as LOGIN (or GH_TOKEN)."""
import json
import subprocess

LOGIN = "YourWisemaker"
# 1,810 PRs in Dec 2026, only 77 of them public.
MIN_PULL_REQUESTS = 1000
QUERY = """query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, first: 100, orderBy: {field: STARGAZERS, direction: DESC}) { nodes { stargazerCount } }
    pullRequests { totalCount }
    merged: pullRequests(states: MERGED) { totalCount }
    issues { totalCount }
    contributionsCollection { totalCommitContributions }
  }
}"""


def fetch():
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={LOGIN}"],
        check=True, stdout=subprocess.PIPE, text=True,
    ).stdout
    return json.loads(out)["data"]


def rows(data):
    user = data["user"]
    # A token without access to the private org repos returns low counts instead of an error.
    if user["pullRequests"]["totalCount"] < MIN_PULL_REQUESTS:
        raise SystemExit("Token can't see the private org repos, refusing to publish low counts")
    return [
        ("Stars earned", sum(r["stargazerCount"] for r in user["repositories"]["nodes"])),
        ("Commits (last 12 months)", user["contributionsCollection"]["totalCommitContributions"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Pull requests merged", user["merged"]["totalCount"]),
        ("Issues opened", user["issues"]["totalCount"]),
    ]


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
</svg>"""


if __name__ == "__main__":
    print(render(rows(fetch())))
