from pathlib import Path


VALID_FAIL_ON = {"none", "medium", "high", "critical"}
VALID_AI = {"none", "ollama"}


class ConfigError(ValueError):
    pass


def _value(raw):
    raw = raw.strip()
    if raw.lower() == "true":
        return True
    if raw.lower() == "false":
        return False
    if " #" in raw:
        raw = raw.split(" #", 1)[0].strip()
    return raw.strip('"').strip("'")


def _tiny_yaml(path):
    data = {}
    section = None
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            section = line.rstrip()[:-1]
            data[section] = {}
            continue
        if section and line.startswith("  ") and ":" in line:
            key, raw = line.strip().split(":", 1)
            data[section][key] = _value(raw)
    return data


def load_config(path):
    try:
        try:
            import yaml

            cfg = yaml.safe_load(Path(path).read_text()) or {}
        except ModuleNotFoundError:
            cfg = _tiny_yaml(path)
    except Exception as e:
        raise ConfigError(str(e)) from e
    app = cfg.get("app") or {}
    policy = cfg.setdefault("policy", {})
    ai = cfg.setdefault("ai", {})

    missing = [k for k in ("name", "namespace", "deployment") if not app.get(k)]
    if missing:
        raise ConfigError(f"missing app fields: {', '.join(missing)}")

    fail_on = policy.get("fail_on", "high")
    if fail_on not in VALID_FAIL_ON:
        raise ConfigError(f"policy.fail_on must be one of: {', '.join(sorted(VALID_FAIL_ON))}")
    policy["fail_on"] = fail_on
    policy["comment_on_pr"] = bool(policy.get("comment_on_pr", True))

    provider = ai.get("provider", "none")
    if provider not in VALID_AI:
        raise ConfigError(f"ai.provider must be one of: {', '.join(sorted(VALID_AI))}")
    ai["provider"] = provider
    ai.setdefault("model", "llama3.1")
    cfg["app"] = app
    return cfg
