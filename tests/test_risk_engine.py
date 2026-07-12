import json

from deploypilot.ai_explainer import deterministic
from deploypilot.config import load_config
from deploypilot.parsers import read_evidence
from deploypilot.reporter import build_report, markdown
from deploypilot.risk_engine import analyze


FIXTURES = "tests/fixtures"


def _risk(name):
    config = load_config(f"{FIXTURES}/{name}/deploypilot.yml")
    evidence = read_evidence(f"{FIXTURES}/{name}/deploypilot-results")
    return config, evidence, analyze(config, evidence)


def test_rollout_timeout_plus_readiness_404_is_high_risk():
    _, _, risk = _risk("bad-readiness-probe")
    assert risk["level"] == "high"
    assert risk["score"] == 60
    assert risk["decision"] == "block"
    assert "probe_failed" in {item["id"] for item in risk["findings"]}


def test_critical_vulnerability_is_high_risk():
    config, evidence, _ = _risk("clean")
    evidence["trivy"] = {"high": 0, "critical": 1}
    evidence["trivy_counts"] = {"HIGH": 0, "CRITICAL": 1}
    risk = analyze(config, evidence)
    assert risk["level"] == "high"


def test_high_vulnerability_is_medium_risk():
    _, _, risk = _risk("medium-vuln")
    assert risk["level"] == "medium"
    assert risk["decision"] == "allow"


def test_missing_resource_limits_is_medium_risk():
    config, evidence, _ = _risk("clean")
    evidence["kube_linter"] = [{"Check": "unset-cpu-requirements", "Diagnostic": {"Message": "container has no cpu request"}}]
    risk = analyze(config, evidence)
    assert risk["level"] == "medium"


def test_medium_warnings_do_not_escalate_rollout_to_critical():
    config, evidence, _ = _risk("bad-readiness-probe")
    evidence["trivy"] = {"high": 3, "critical": 0}
    risk = analyze(config, evidence)
    assert risk["level"] == "high"


def test_fail_on_none_passes_high_risk():
    config, evidence, _ = _risk("bad-readiness-probe")
    config["policy"]["fail_on"] = "none"
    assert analyze(config, evidence)["decision"] == "allow"


def test_report_contains_required_fields(tmp_path):
    config, evidence, risk = _risk("bad-readiness-probe")
    report = build_report(config, risk, deterministic(risk, evidence))
    text = markdown(report)
    assert "Risk Report" in text
    assert "Block merge" in text
    assert "Suggested Fix" in text
    assert "kubectl rollout undo deployment/demo-api -n staging" in text
    encoded = json.loads(json.dumps(report))
    assert encoded["app"]["name"] == "demo-api"
    assert encoded["risk"]["decision"] == "block"
