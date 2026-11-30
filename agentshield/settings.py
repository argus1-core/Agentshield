"""
Runtime settings for v4 features, persisted to ``~/.agentshield/settings.json``.

Everything the dashboard can change at runtime (tool policies, wallets, alert
channels, failover chain, offline mode, canary tokens, semantic cache) lives
here so it survives restarts. Secrets (bot tokens, webhooks) stay on disk on
this machine and are masked whenever they are sent to the dashboard.
"""
import copy
import json
import os
import secrets
import threading
from pathlib import Path
from typing import Any, Dict

SECRET_FIELDS = {("alerts", "telegram_bot_token"), ("alerts", "slack_webhook"),
                 ("alerts", "discord_webhook"), ("alerts", "webhook_url")}

DEFAULT_POLICIES = [
    {"id": "shell-destroy", "name": "Destructive shell command", "action": "ask",
     "pattern": r"\brm\s+-[a-z]*(rf|fr)\b|\brm\s+-[a-z]*r[a-z]*\s+-[a-z]*f|\bmkfs(\.\w+)?\b|\bdd\s+if=|\bformat\s+[a-z]:|\bshutdown\b|\breboot\b|Remove-Item\b.*-Recurse"},
    {"id": "sql-destroy", "name": "Destructive SQL", "action": "ask",
     "pattern": r"\bdrop\s+(table|database|schema|index)\b|\btruncate\s+(table\s+)?\w+|\bdelete\s+from\s+[\w.\"`]+\s*(;|$|\"|')|\balter\s+table\s+\w+\s+drop\b"},
    {"id": "money", "name": "Money movement", "action": "ask",
     "pattern": r"transfer_?funds|send_?money|make_?payment|create_?payment|payout|wire_?transfer|\brefund|charge_?card|stripe[._](charges|payouts|transfers|refunds)|withdraw"},
    {"id": "outbound-message", "name": "Sends email or messages", "action": "ask",
     "pattern": r"send_?e?mail|gmail[._]\w*send|send_?sms|send_?message|post_?message|slack[._]chat|tweet|publish_?post"},
    {"id": "git-rewrite", "name": "Force-push or history rewrite", "action": "ask",
     "pattern": r"git\s+push\b.*(--force|\s-f\b)|git\s+reset\s+--hard|git\s+clean\s+-[a-z]*f|git\s+branch\s+-D"},
    {"id": "remote-exec", "name": "Pipe remote script to shell", "action": "block",
     "pattern": r"(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba|z)?sh\b|iex\s*\(|Invoke-Expression|powershell\s+-enc"},
    {"id": "credentials", "name": "Reads credentials or keys", "action": "ask",
     "pattern": r"\.ssh[/\\]|id_rsa|id_ed25519|\.aws[/\\]credentials|/etc/shadow|(^|[/\\\s\"'])\.env\b|\.npmrc|\.pypirc"},
    {"id": "permissions", "name": "Opens permissions", "action": "ask",
     "pattern": r"chmod\s+(-R\s+)?0?777|chown\s+-R\s+\S+\s+/|icacls\b.*/grant\s+everyone"},
    {"id": "cloud-destroy", "name": "Destroys cloud resources", "action": "ask",
     "pattern": r"terraform\s+destroy|kubectl\s+delete|helm\s+uninstall|aws\s+\S+\s+(delete|terminate|rb)\b|gcloud\s+.*\bdelete\b|az\s+\S+\s+delete"},
]


def _defaults() -> Dict[str, Any]:
    return {
        "hitl": {"enabled": True, "timeout_s": 120, "buffer_streams": True},
        "policies": copy.deepcopy(DEFAULT_POLICIES),
        "semantic_cache": {"enabled": False, "threshold": 0.0},
        "failover": {"enabled": True, "chain": ["groq/llama-3.3-70b-versatile", "gemini/gemini-2.5-flash", "deepseek/deepseek-chat"], "cooldown_s": 30},
        "alerts": {"telegram_bot_token": "", "telegram_chat_id": "", "slack_webhook": "", "discord_webhook": "", "webhook_url": "",
                   "events": {"injection": True, "loop": True, "budget": True, "approval": True, "canary": True,
                              "wallet": True, "failover": False, "mcp": True}},
        "wallets": {"default_daily_usd": 0.0, "agents": {}},
        "offline": {"enabled": False, "model": "ollama/llama3.2"},
        "canary": {"enabled": False, "token": "", "url_id": ""},
        "mcp": {"block_injected_results": False, "hide_poisoned_tools": True},
    }


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def mask(value: str) -> str:
    if not value:
        return ""
    return "••••" + value[-4:] if len(value) > 8 else "••••"


class Settings:
    def __init__(self, path: str = "~/.agentshield/settings.json"):
        self.path = Path(os.path.expanduser(path))
        self._lock = threading.RLock()
        self.data = _defaults()
        if self.path.exists():
            try:
                self.data = _merge(self.data, json.loads(self.path.read_text(encoding="utf-8")))
            except (ValueError, OSError):
                pass
        canary = self.data["canary"]
        if not canary.get("token"):
            canary["token"] = "sk-proj-" + secrets.token_urlsafe(36).replace("-", "x").replace("_", "y")[:48]
            canary["url_id"] = secrets.token_hex(8)

    def get(self, *keys: str, default: Any = None) -> Any:
        with self._lock:
            node: Any = self.data
            for k in keys:
                if not isinstance(node, dict) or k not in node:
                    return default
                node = node[k]
            return copy.deepcopy(node)

    def update(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        """Deep-merge ``patch``. Masked secrets ("••••1234") are ignored so they are never overwritten by their mask."""
        with self._lock:
            patch = copy.deepcopy(patch or {})
            for section, field in SECRET_FIELDS:
                v = (patch.get(section) or {}).get(field)
                if isinstance(v, str) and v.startswith("••••"):
                    del patch[section][field]
            if "policies" in patch and isinstance(patch["policies"], list):
                self.data["policies"] = patch.pop("policies")
            if "wallets" in patch and isinstance(patch["wallets"].get("agents"), dict):
                self.data["wallets"]["agents"] = patch["wallets"].pop("agents")
            if "failover" in patch and isinstance(patch["failover"].get("chain"), list):
                self.data["failover"]["chain"] = patch["failover"].pop("chain")
            self.data = _merge(self.data, patch)
            self.save()
            return self.public()

    def reset_policies(self) -> None:
        with self._lock:
            self.data["policies"] = copy.deepcopy(DEFAULT_POLICIES)
            self.save()

    def save(self) -> None:
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.path.with_suffix(".tmp")
                tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
                os.replace(tmp, self.path)
            except OSError:
                pass

    def public(self) -> Dict[str, Any]:
        """Settings safe to send to the browser: secrets masked, canary token hidden."""
        with self._lock:
            d = copy.deepcopy(self.data)
        for section, field in SECRET_FIELDS:
            d[section][field] = mask(d[section].get(field, ""))
        d["canary"]["token"] = mask(d["canary"].get("token", ""))
        return d
