# DeployPilot

DeployPilot is a composite GitHub Action that reviews deployment risk from CI/CD evidence.

It reads `deploypilot-results/`, writes `deploypilot-report.md` and `deploypilot-report.json`, comments on same-repo PRs, and fails the workflow when `policy.fail_on` says the risk is too high.

## Usage

```yaml
permissions:
  contents: read
  pull-requests: write
  issues: write
  checks: write

- name: DeployPilot Analyze
  uses: yourname/deploypilot@main
  with:
    results-dir: deploypilot-results
    config: deploypilot.yml
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

## Required Evidence

```txt
deploypilot-results/tests.txt
deploypilot-results/trivy.json
deploypilot-results/kube-linter.json
deploypilot-results/rollout.txt
deploypilot-results/pods.txt
deploypilot-results/describe.txt
```

Optional:

```txt
deploypilot-results/logs.txt
deploypilot-results/events.txt
```

## Local

```bash
scripts/preflight.sh
```

Expected fixture exits:

```bash
# bad readiness probe: exits 1 because risk is high
python3 -m deploypilot.cli --results-dir tests/fixtures/bad-readiness-probe/deploypilot-results --config tests/fixtures/bad-readiness-probe/deploypilot.yml --no-comment

# medium vulnerability: exits 0 because policy.fail_on is high
python3 -m deploypilot.cli --results-dir tests/fixtures/medium-vuln/deploypilot-results --config tests/fixtures/medium-vuln/deploypilot.yml --no-comment
```

Skipped: SaaS, database, Argo CD, VPS, AWS, Terraform, and log scraping. Add only after the PR demo works.
