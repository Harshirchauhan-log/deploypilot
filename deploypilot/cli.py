import argparse
import sys

from .ai_explainer import explain
from .config import load_config
from .github_commenter import post_comment
from .parsers import load_evidence
from .reporter import build_report, write_reports
from .risk_engine import analyze


def _github_output(report, md, js):
    import os
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a") as f:
        f.write(f"risk-level={report['risk']['level']}\n")
        f.write(f"risk-score={report['risk']['score']}\n")
        f.write(f"report-md={md}\n")
        f.write(f"report-json={js}\n")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--results-dir", default="deploypilot-results")
    p.add_argument("--config", default="deploypilot.yml")
    p.add_argument("--github-token", default="")
    p.add_argument("--output-dir", default=".")
    p.add_argument("--no-comment", action="store_true")
    args = p.parse_args(argv)

    try:
        config = load_config(args.config)
        evidence = load_evidence(args.results_dir)
    except Exception as e:
        print(f"DeployPilot input error: {e}", file=sys.stderr)
        return 2

    risk = analyze(evidence, config)
    report = build_report(config, risk, explain(config, risk, evidence))
    md, js = write_reports(report, args.output_dir)
    _github_output(report, md, js)

    if config["policy"].get("comment_on_pr", True) and not args.no_comment:
        try:
            post_comment(md.read_text(), args.github_token)
        except Exception as e:
            print(f"DeployPilot comment warning: {e}", file=sys.stderr)

    return 1 if report["risk"]["decision"] == "block" else 0


if __name__ == "__main__":
    raise SystemExit(main())
