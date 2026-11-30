"""v6 (rename to Custos): legacy AgentShield names keep working."""
import httpx
from fastapi.testclient import TestClient

from custos import __version__
from custos.compat import env, header, migrate_legacy_data
from custos.config import ShieldConfig
from custos.providers import PROVIDERS
from custos.proxy.server import create_app


def test_env_prefers_new_name_and_falls_back(monkeypatch):
    monkeypatch.delenv("CUSTOS_BUDGET", raising=False)
    monkeypatch.setenv("AGENTSHIELD_BUDGET", "7.5")
    assert env("BUDGET") == "7.5"
    assert ShieldConfig.from_env().max_budget_usd == 7.5
    monkeypatch.setenv("CUSTOS_BUDGET", "3")
    assert ShieldConfig.from_env().max_budget_usd == 3.0
    monkeypatch.setenv("AGENTSHIELD_OLLAMA_URL", "http://gpu-box:11434/v1")
    assert PROVIDERS["ollama"].url == "http://gpu-box:11434/v1"


def test_header_fallback():
    assert header({"x-agentshield-session": "old"}, "session") == "old"
    assert header({"x-custos-session": "new", "x-agentshield-session": "old"}, "session") == "new"


def test_migrate_legacy_data(tmp_path):
    (tmp_path / ".agentshield").mkdir()
    (tmp_path / ".agentshield" / "settings.json").write_text("{}")
    assert migrate_legacy_data(tmp_path) is True
    assert (tmp_path / ".custos" / "settings.json").exists()
    assert (tmp_path / ".agentshield" / "settings.json").exists()      # old data untouched
    assert migrate_legacy_data(tmp_path) is False                       # only once


def test_legacy_headers_and_token_still_work(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    up = []
    transport = httpx.MockTransport(lambda r: (up.append(r), httpx.Response(200, json={
        "choices": [{"message": {"role": "assistant", "content": "ok"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}))[1])
    cfg = ShieldConfig(host="0.0.0.0", access_token="legacy-tok", cache_db_path=str(tmp_path / "c.db"),
                       telemetry_db_path=str(tmp_path / "t.db"), settings_path=str(tmp_path / "s.json"),
                       recorder_db_path=str(tmp_path / "r.db"), semantic_db_path=str(tmp_path / "sem.db"))
    client = TestClient(create_app(cfg, transport=transport), base_url="http://localhost")
    old = {"X-AgentShield-Token": "legacy-tok", "X-AgentShield-Agent": "old-bot", "X-AgentShield-Session": "old-run"}
    r = client.post("/v1/chat/completions", json={"model": "gpt-4o", "messages": [{"role": "user", "content": "hi"}]}, headers=old)
    assert r.status_code == 200 and "x-custos-cache" in r.headers
    stats = client.get("/api/stats", headers={"X-AgentShield-Token": "legacy-tok"}).json()
    assert stats["version"] == __version__
    assert stats["telemetry"]["recent_requests"][0]["agent"] == "old-bot"
    assert client.get("/api/sessions/old-run", headers={"X-Custos-Token": "legacy-tok"}).status_code == 200
