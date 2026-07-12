import json
from pathlib import Path

from deploypilot.cli import main


FIXTURES = Path(__file__).parent / "fixtures"


def test_cli_writes_reports_and_returns_block_for_high_fixture(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code = main([
        "--results-dir",
        str(FIXTURES / "bad-readiness-probe/deploypilot-results"),
        "--config",
        str(FIXTURES / "bad-readiness-probe/deploypilot.yml"),
        "--no-comment",
    ])
    assert code == 1
    assert (tmp_path / "deploypilot-report.md").exists()
    report = json.loads((tmp_path / "deploypilot-report.json").read_text())
    assert report["risk"]["level"] == "high"


def test_cli_returns_input_error_for_missing_file(tmp_path):
    config = tmp_path / "deploypilot.yml"
    config.write_text("app:\n  name: x\n  namespace: n\n  deployment: d\n")
    assert main(["--results-dir", str(tmp_path), "--config", str(config), "--no-comment"]) == 2
