import datetime
import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_USER", "NgLoc1207")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SVG_FILES = [
    "assets/neofetch_dark_v4.svg",
    "assets/neofetch_light_v4.svg",
]


def fetch_github_stats(username: str, token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(ownerAffiliations: OWNER, isFork: false, first: 100) {
          totalCount
          nodes {
            stargazerCount
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "NgLoc1207-Neofetch-Updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    user = data["data"]["user"]
    created = datetime.datetime.strptime(user["createdAt"], "%Y-%m-%dT%H:%M:%SZ").date()
    today = datetime.datetime.now(datetime.timezone.utc).date()

    years = today.year - created.year
    months = today.month - created.month
    days = today.day - created.day
    if days < 0:
        months -= 1
    if months < 0:
        years -= 1
        months += 12

    parts = []
    if years > 0:
        parts.append(f"{years} year{'s' if years != 1 else ''}")
    if months > 0:
        parts.append(f"{months} month{'s' if months != 1 else ''}")
    uptime_str = (", ".join(parts) if parts else "0 months") + " (GMT+7)"

    repos = user["repositories"]["totalCount"]
    stars = sum(node["stargazerCount"] for node in user["repositories"]["nodes"])
    commits = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    followers = user["followers"]["totalCount"]

    return {
        "uptime": uptime_str,
        "repos": str(repos),
        "stars": str(stars),
        "commits": str(commits),
        "followers": str(followers),
    }


def make_dots(key: str, val: str, total_width: int) -> str:
    used = len(key) + len(val) + 2
    count = max(3, total_width - used)
    return " " + ("." * count) + " "


def replace_tspan(svg: str, tspan_id: str, new_text: str) -> str:
    pattern = rf'(<tspan id="{re.escape(tspan_id)}"[^>]*>).*?(</tspan>)'
    return re.sub(pattern, rf"\g<1>{new_text}\g<2>", svg, count=1)


def update_svg(path: str, stats: dict) -> bool:
    with open(path, "r", encoding="utf-8") as f:
        original = f.read()

    updated = original
    updated = replace_tspan(updated, "uptime_dots", make_dots(". Uptime:", stats["uptime"], 56))
    updated = replace_tspan(updated, "uptime_val", stats["uptime"])
    updated = replace_tspan(updated, "repos_dots", make_dots(". Repos:", stats["repos"], 24))
    updated = replace_tspan(updated, "repos_val", stats["repos"])
    updated = replace_tspan(updated, "stars_dots", make_dots(". Stars:", stats["stars"], 27))
    updated = replace_tspan(updated, "stars_val", stats["stars"])
    updated = replace_tspan(updated, "commits_dots", make_dots(". Commits:", stats["commits"], 24))
    updated = replace_tspan(updated, "commits_val", stats["commits"])
    updated = replace_tspan(updated, "followers_dots", make_dots(". Followers:", stats["followers"], 27))
    updated = replace_tspan(updated, "followers_val", stats["followers"])

    if updated != original:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(updated)
        return True
    return False


def main() -> None:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required")
    stats = fetch_github_stats(USERNAME, TOKEN)
    changed = False
    for svg_path in SVG_FILES:
        if os.path.exists(svg_path) and update_svg(svg_path, stats):
            changed = True
    print(f"Updated stats={stats} changed={changed}")


if __name__ == "__main__":
    main()
