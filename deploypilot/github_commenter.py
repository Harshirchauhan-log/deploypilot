import json
import os
import urllib.request


def pr_number(event_path=None):
    path = event_path or os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return None
    with open(path) as f:
        event = json.load(f)
    pr = event.get("pull_request")
    return pr.get("number") if pr else None


def api_url(repo=None, number=None):
    repo = repo or os.environ.get("GITHUB_REPOSITORY")
    if not repo or not number:
        return None
    return f"https://api.github.com/repos/{repo}/issues/{number}/comments"


def post_comment(markdown, token):
    number = pr_number()
    url = api_url(number=number)
    if not url or not token:
        return False
    body = json.dumps({"body": markdown}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=10):
        return True
