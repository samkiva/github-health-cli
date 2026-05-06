import requests
import json
from datetime import datetime, timezone

# ─── Load config ───────────────────────────────────────────
with open("config.json") as f:
    config = json.load(f)

TOKEN    = config["token"]
USERNAME = config["username"]
HEADERS  = {"Authorization": f"token {TOKEN}"}

# ─── Fetch repos ───────────────────────────────────────────
def get_repos():
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100"
    res = requests.get(url, headers=HEADERS)
    if res.status_code != 200:
        print(f"❌ GitHub API error: {res.status_code}")
        exit()
    return res.json()

# ─── Health checks ─────────────────────────────────────────
def check_repo(repo):
    issues = []
    score  = 0

    # 1. Has description
    if repo.get("description"):
        score += 1
    else:
        issues.append("No description")

    # 2. Has license
    if repo.get("license"):
        score += 1
    else:
        issues.append("No license")

    # 3. Has topics
    if repo.get("topics"):
        score += 1
    else:
        issues.append("No topics")

    # 4. Not stale (pushed within 30 days)
    pushed_at = repo.get("pushed_at")
    if pushed_at:
        pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
        days_ago = (datetime.now(timezone.utc) - pushed).days
        if days_ago <= 30:
            score += 1
        else:
            issues.append(f"Stale — last push {days_ago}d ago")
    
    # 5. Has README (separate API call)
    readme_url = f"https://api.github.com/repos/{USERNAME}/{repo['name']}/readme"
    readme_res = requests.get(readme_url, headers=HEADERS)
    if readme_res.status_code == 200:
        score += 1
    else:
        issues.append("No README")

    return score, issues

# ─── Report ────────────────────────────────────────────────
def health_bar(score, total=5):
    filled = "█" * score
    empty  = "░" * (total - score)
    return f"[{filled}{empty}] {score}/{total}"

def run():
    print(f"\n🔍 GitHub Repo Health Report — @{USERNAME}")
    print("=" * 50)

    repos = get_repos()
    
    if not repos:
        print("No repos found.")
        return

    total_score = 0
    results = []

    for repo in repos:
        if repo.get("fork"):
            continue  # skip forks
        score, issues = check_repo(repo)
        total_score += score
        results.append((repo["name"], score, issues))

    # Sort by score ascending (worst first)
    results.sort(key=lambda x: x[1])

    for name, score, issues in results:
        print(f"\n📁 {name}")
        print(f"   {health_bar(score)}")
        if issues:
            for i in issues:
                print(f"   ⚠️  {i}")
        else:
            print("   ✅ All checks passed!")

    # Summary
    repo_count = len(results)
    avg = total_score / repo_count if repo_count else 0
    print("\n" + "=" * 50)
    print(f"📊 Repos scanned : {repo_count}")
    print(f"📈 Average score : {avg:.1f}/5")
    print(f"🏆 Top repo      : {max(results, key=lambda x: x[1])[0]}")
    print(f"🔧 Needs work    : {min(results, key=lambda x: x[1])[0]}")
    print()

run()
