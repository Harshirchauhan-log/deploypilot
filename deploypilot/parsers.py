import json
from pathlib import Path


REQUIRED = [
    "tests.txt",
    "trivy.json",
    "kube-linter.json",
    "rollout.txt",
    "pods.txt",
    "describe.txt",
]
OPTIONAL = ["logs.txt", "events.txt"]


class EvidenceError(RuntimeError):
    pass


def _text(path):
    return path.read_text(errors="replace") if path.exists() else ""


def _json(path):
    if not path.exists() or not path.read_text().strip():
        return {}
    return json.loads(path.read_text())


def _trivy_counts(doc):
    counts = {"HIGH": 0, "CRITICAL": 0}
    for result in doc.get("Results", []) or []:
        for vuln in result.get("Vulnerabilities", []) or []:
            severity = str(vuln.get("Severity", "")).upper()
            if severity in counts:
                counts[severity] += 1
    return counts


def _kube_findings(doc):
    if isinstance(doc, list):
        return doc
    for key in ("Checks", "Reports", "Findings", "diagnostics"):
        val = doc.get(key)
        if isinstance(val, list):
            return val
    return []


def load_evidence(results_dir):
    root = Path(results_dir)
    missing = [name for name in REQUIRED if not (root / name).exists()]
    if missing:
        raise EvidenceError(f"missing required result files: {', '.join(missing)}")

    texts = {name: _text(root / name) for name in REQUIRED + OPTIONAL}
    trivy = _json(root / "trivy.json")
    kube_linter = _json(root / "kube-linter.json")
    all_text = "\n".join(texts.values())
    raw = all_text + "\n" + _text(root / "kube-linter.json")

    trivy_counts = _trivy_counts(trivy)
    return {
        "root": str(root),
        "texts": texts,
        "trivy": {"high": trivy_counts["HIGH"], "critical": trivy_counts["CRITICAL"]},
        "trivy_counts": trivy_counts,
        "kube_linter": _kube_findings(kube_linter),
        "kube_findings": _kube_findings(kube_linter),
        "tests_failed": any(x in texts["tests.txt"] for x in ("FAILED", "Error", "TESTS_FAILED")),
        "rollout_failed": any(x.lower() in texts["rollout.txt"].lower() for x in ("timed out", "progress deadline", "error:")),
        "bad_pods": any(x in texts["pods.txt"] for x in ("CrashLoopBackOff", "ImagePullBackOff", "ErrImagePull", "0/1", "0/2")),
        "probe_failed": "Readiness probe failed" in all_text or "Liveness probe failed" in all_text,
        "probe_404": "404" in all_text,
        "optional_missing": [name for name in OPTIONAL if not (root / name).exists()],
        "raw": raw,
    }


read_evidence = load_evidence
