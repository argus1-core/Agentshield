"""
AgentShield: The Ultra-Fast, Local-First AI Agent Gateway, Cost Optimizer & Observability Firewall.
"""

__version__ = "5.0.0"
__author__ = "AgentShield Team"

from agentshield.config import ShieldConfig
from agentshield.proxy.server import create_app

__all__ = ["ShieldConfig", "create_app", "__version__"]
