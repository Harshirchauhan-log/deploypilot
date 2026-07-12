import json
import os
import urllib.request


MARKER = "<!-- deploypilot-report -->"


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


def _request(url, token, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read().decode()
        return json.loads(raw) if raw else {}


def post_comment(markdown, token):
    number = pr_number()
    url = api_url(number=number)
    if not url or not token:
        return False
    body = f"{MARKER}\n{markdown}"
    for comment in _request(url, token):
        if MARKER in comment.get("body", ""):
            _request(comment["url"], token, method="PATCH", body={"body": body})
            return True
    _request(url, token, method="POST", body={"body": body})
    return True
