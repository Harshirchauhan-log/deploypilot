import json

from deploypilot.github_commenter import MARKER, api_url, pr_number


def test_extracts_pr_number(tmp_path):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"number": 42}}))
    assert pr_number(event) == 42


def test_skips_without_pr_number(tmp_path):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"push": {}}))
    assert pr_number(event) is None


def test_builds_api_url():
    assert api_url("owner/repo", 42) == "https://api.github.com/repos/owner/repo/issues/42/comments"


def test_comment_marker():
    assert "deploypilot-report" in MARKER
