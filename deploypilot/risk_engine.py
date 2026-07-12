LEVEL_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _finding(findings, id_, title, severity, score, evidence_file, evidence):
    findings.append({
        "id": id_,
        "title": title,
        "severity": severity,
        "score": score,
        "evidence_file": evidence_file,
        "evidence": evidence[:300],
    })


def _level(score):
    if score >= 90:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def _max_level(levels):
    return max(levels, key=lambda x: LEVEL_ORDER[x]) if levels else "low"


def analyze(first, second):
    if "policy" in first:
        config, evidence = first, second
    else:
        evidence, config = first, second
    findings = []
    floors = []
    texts = evidence["texts"]

    if evidence["tests_failed"]:
        _finding(findings, "tests_failed", "Tests failed", "high", 60, "tests.txt", texts["tests.txt"])
        floors.append("high")
    if evidence["rollout_failed"]:
        _finding(findings, "rollout_failed", "Kubernetes rollout failed", "high", 60, "rollout.txt", texts["rollout.txt"])
        floors.append("high")
    if evidence["probe_failed"]:
        score = 0 if evidence["rollout_failed"] else 50
        _finding(findings, "probe_failed", "Readiness or liveness probe failed", "high", score, "events.txt", texts.get("events.txt") or texts["describe.txt"])
        floors.append("high")
    if evidence["bad_pods"]:
        score = 0 if evidence["rollout_failed"] else 40
        _finding(findings, "pod_unhealthy", "Pod is not healthy", "high", score, "pods.txt", texts["pods.txt"])

    trivy = evidence.get("trivy", {})
    critical = trivy.get("critical", evidence.get("trivy_counts", {}).get("CRITICAL", 0))
    high = trivy.get("high", evidence.get("trivy_counts", {}).get("HIGH", 0))
    if critical:
        _finding(findings, "critical_cve", f"{critical} critical container vulnerabilities", "high", min(critical * 40, 80), "trivy.json", f"CRITICAL={critical}")
        floors.append("high")
    if high:
        _finding(findings, "high_cve", f"{high} high container vulnerabilities", "medium", min(high * 15, 45), "trivy.json", f"HIGH={high}")
        floors.append("medium")

    kube_text_parts = []
    for finding in evidence.get("kube_linter", []):
        if finding.get("privileged"):
            kube_text_parts.append("privileged true")
        if finding.get("missing_limits"):
            kube_text_parts.append("no resources requests/limits")
        if finding.get("missing_readiness"):
            kube_text_parts.append("readinessprobe not found")
        if finding.get("latest"):
            kube_text_parts.append("image: latest")
        check = str(finding.get("Check", finding.get("check", ""))).lower()
        message = str(finding.get("message", finding.get("Diagnostic", {}).get("Message", "")))
        kube_text_parts.extend([check, message.lower()])
    kube_text = "\n".join(kube_text_parts)
    if "privileged true" in kube_text or "privileged-container" in kube_text or "privileged mode" in kube_text:
        _finding(findings, "privileged_container", "Privileged container finding", "high", 60, "kube-linter.json", "privileged container")
        floors.append("high")
    if (
        "no resources requests/limits" in kube_text
        or "unset-cpu-requirements" in kube_text
        or "unset-memory-requirements" in kube_text
        or "unset cpu requirements" in kube_text
        or "unset memory requirements" in kube_text
    ):
        _finding(findings, "missing_resources", "Missing CPU or memory limits", "medium", 20, "kube-linter.json", "resource limits missing")
        floors.append("medium")
    if "no readinessprobe" in kube_text or "readinessprobe not found" in kube_text:
        _finding(findings, "missing_readiness_probe", "Missing readiness probe", "medium", 20, "kube-linter.json", "readiness probe missing")
        floors.append("medium")
    if "image: latest" in kube_text or ":latest" in kube_text:
        _finding(findings, "latest_tag", "Image tag is latest", "medium", 20, "kube-linter.json", "latest image tag")
        floors.append("medium")

    for name in evidence["optional_missing"]:
        _finding(findings, "optional_evidence_missing", f"Optional evidence file missing: {name}", "low", 5, name, "missing optional file")

    score = sum(f["score"] for f in findings)
    level = _max_level([_level(score)] + floors)
    if level == "critical" and not any(f["id"] == "critical_cve" for f in findings):
        level = "high"
    fail_on = config["policy"]["fail_on"]
    decision = "allow"
    if fail_on != "none" and LEVEL_ORDER[level] >= LEVEL_ORDER[fail_on]:
        decision = "block"

    app = config["app"]
    return {
        "score": score,
        "level": level,
        "decision": decision,
        "fail_on": fail_on,
        "findings": findings,
        "suggested_fix": suggested_fix(evidence),
        "rollback": f"kubectl rollout undo deployment/{app['deployment']} -n {app['namespace']}",
    }


def suggested_fix(evidence):
    if evidence.get("probe_failed"):
        return "Check readinessProbe.httpGet.path in k8s/deployment.yaml. The app exposes /health; the demo failure probes /bad-health."
    if evidence.get("rollout_failed"):
        return "Inspect kubectl describe/logs output and fix the manifest or image causing the rollout failure."
    if evidence.get("tests_failed"):
        return "Fix failing tests before deploying."
    return "Review the findings above before merging."
