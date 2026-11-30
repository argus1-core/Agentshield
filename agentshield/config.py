from pydantic import BaseModel, Field
import os
from typing import Optional

class ShieldConfig(BaseModel):
    # Server settings
    host: str = Field(default="127.0.0.1", description="Host address to bind proxy server")
    port: int = Field(default=8765, description="Port number to listen on")
    upstream_url: str = Field(
        default="https://api.openai.com/v1", 
        description="Target upstream LLM API provider base URL"
    )
    
    # Cost & Budget limits
    max_budget_usd: float = Field(default=10.0, description="Max session budget in USD before circuit breaker trips")
    max_requests_per_minute: int = Field(default=60, description="Rate limit per client")
    max_identical_prompts: int = Field(default=4, description="Max repeating prompt cycles to detect infinite agent loops")
    
    # Prompt Cache
    enable_cache: bool = Field(default=True, description="Enable local zero-latency prompt caching")
    cache_ttl_seconds: int = Field(default=86400, description="Cache Time-To-Live (24 hours default)")
    cache_db_path: str = Field(default="~/.agentshield/cache.db", description="Path to SQLite cache DB")
    
    # Security Firewall
    enable_pii_redaction: bool = Field(default=True, description="Detect & mask sensitive PII (API keys, cards, emails)")
    enable_injection_guard: bool = Field(default=True, description="Detect and block prompt injection / jailbreak attempts")
    block_on_injection: bool = Field(default=True, description="Reject request if malicious injection is detected")
    
    # Telemetry & UI
    enable_web_dashboard: bool = Field(default=True, description="Expose /dashboard web UI")
    telemetry_db_path: str = Field(default="~/.agentshield/telemetry.db", description="Path to SQLite telemetry DB")
    settings_path: str = Field(default="~/.agentshield/settings.json", description="Runtime settings (policies, alerts, wallets...)")
    recorder_db_path: str = Field(default="~/.agentshield/recorder.db", description="Agent flight recorder DB")
    semantic_db_path: str = Field(default="~/.agentshield/semantic.db", description="Semantic cache DB")
    access_token: str = Field(default="", description="Access token for the dashboard/API (required when exposed beyond localhost)")

    @classmethod
    def from_env(cls) -> "ShieldConfig":
        return cls(
            host=os.getenv("AGENTSHIELD_HOST", "127.0.0.1"),
            port=int(os.getenv("AGENTSHIELD_PORT", "8765")),
            upstream_url=os.getenv("AGENTSHIELD_UPSTREAM", "https://api.openai.com/v1"),
            max_budget_usd=float(os.getenv("AGENTSHIELD_BUDGET", "10.0")),
            max_requests_per_minute=int(os.getenv("AGENTSHIELD_RPM", "60")),
            access_token=os.getenv("AGENTSHIELD_TOKEN", ""),
            enable_cache=os.getenv("AGENTSHIELD_CACHE", "true").lower() in ("true", "1", "yes"),
            enable_pii_redaction=os.getenv("AGENTSHIELD_PII", "true").lower() in ("true", "1", "yes"),
            enable_injection_guard=os.getenv("AGENTSHIELD_INJECTION_GUARD", "true").lower() in ("true", "1", "yes"),
        )
