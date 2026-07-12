import json
from pathlib import Path


def build_report(config, risk, explanation):
    return {
        "app": config["app"],
        "risk": {
            "score": risk["score"],
            "level": risk["level"],
            "decision": risk["decision"],
            "fail_on": risk["fail_on"],
        },
        "findings": risk["findings"],
        "explanation": explanation,
        "suggested_fix": risk["suggested_fix"],
        "rollback": risk["rollback"],
    }


def write_reports(report, output_dir="."):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    md = out / "deploypilot-report.md"
    js = out / "deploypilot-report.json"
    report.setdefault("outputs", {})
    report["outputs"]["markdown"] = str(md)
    report["outputs"]["json"] = str(js)
    js.write_text(json.dumps(report, indent=2) + "\n")
    md.write_text(markdown(report))
    return md, js


def markdown(report):
    risk = report["risk"]["level"].title()
    decision = "Block merge" if report["risk"]["decision"] == "block" else "Allow merge"
    rows = "\n".join(
        f"| {f['severity'].title()} | {f['title']} | `{f['evidence_file']}` |"
        for f in report["findings"]
    ) or "| Low | No blocking findings | `deploypilot-results/` |"
    return f"""## DeployPilot Risk Report

**Risk:** {risk}
**Decision:** {decision}

### Findings

| Severity | Finding | Evidence |
| --- | --- | --- |
{rows}

### Explanation

{report["explanation"]}

### Suggested Fix

{report["suggested_fix"]}

### Rollback

```bash
{report["rollback"]}
```
"""
