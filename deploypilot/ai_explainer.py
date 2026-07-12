import json
import os
import urllib.request


def deterministic(report, evidence):
    ids = {f["id"] for f in report["findings"]}
    if "probe_failed" in ids:
        return "Pods started but never became Ready because the readiness probe failed. In the demo case, Kubernetes is probing /bad-health while the app exposes /health."
    if "rollout_failed" in ids:
        return "Kubernetes could not complete the rollout. Check the rollout, pod, describe, logs, and events evidence for the failing condition."
    if "tests_failed" in ids:
        return "The deployment is risky because tests failed before rollout."
    if report["findings"]:
        return "DeployPilot found deployment risk in the collected CI/CD evidence."
    return "No blocking deployment risk was found in the collected evidence."


def explain(config, report, evidence):
    if config.get("ai", {}).get("provider") != "ollama":
        return deterministic(report, evidence)
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    prompt = (
        "Explain this deployment risk in one short paragraph. "
        "Do not invent new facts. Findings: "
        + json.dumps(report["findings"][:5])
    )
    data = json.dumps({
        "model": config["ai"].get("model", "llama3.1"),
        "prompt": prompt,
        "stream": False,
    }).encode()
    try:
        req = urllib.request.Request(f"{host}/api/generate", data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode()).get("response") or deterministic(report, evidence)
    except Exception:
        return deterministic(report, evidence)
