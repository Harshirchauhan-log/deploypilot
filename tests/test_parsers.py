import pytest

from deploypilot.config import ConfigError, load_config
from deploypilot.parsers import EvidenceError, read_evidence


FIXTURES = "tests/fixtures"


def test_valid_config_loads():
    config = load_config(f"{FIXTURES}/bad-readiness-probe/deploypilot.yml")
    assert config["app"]["deployment"] == "demo-api"
    assert config["policy"]["fail_on"] == "high"


def test_invalid_fail_on_fails(tmp_path):
    path = tmp_path / "deploypilot.yml"
    path.write_text("app:\n  name: x\n  namespace: n\n  deployment: d\npolicy:\n  fail_on: huge\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_deployment_fails(tmp_path):
    path = tmp_path / "deploypilot.yml"
    path.write_text("app:\n  name: x\n  namespace: n\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_required_result_file_fails(tmp_path):
    for name in ("tests.txt", "trivy.json", "kube-linter.json", "rollout.txt", "pods.txt"):
        (tmp_path / name).write_text("")
    with pytest.raises(EvidenceError):
        read_evidence(tmp_path)


def test_optional_logs_missing_does_not_fail():
    evidence = read_evidence(f"{FIXTURES}/medium-vuln/deploypilot-results")
    assert "logs.txt" in evidence["optional_missing"]


def test_trivy_counts_parse():
    evidence = read_evidence(f"{FIXTURES}/medium-vuln/deploypilot-results")
    assert evidence["trivy"] == {"high": 1, "critical": 0}


def test_kube_linter_ignores_check_catalog():
    evidence = read_evidence(f"{FIXTURES}/bad-readiness-probe/deploypilot-results")
    assert evidence["kube_linter"] == []


def test_readiness_probe_404_detected():
    evidence = read_evidence(f"{FIXTURES}/bad-readiness-probe/deploypilot-results")
    assert evidence["probe_failed"] is True
    assert evidence["rollout_failed"] is True
