"""
Custos: The Ultra-Fast, Local-First AI Agent Gateway, Cost Optimizer & Observability Firewall.
"""

__version__ = "6.1.0"
__author__ = "Custos Team"

from custos.config import ShieldConfig
from custos.proxy.server import create_app

__all__ = ["ShieldConfig", "create_app", "__version__"]
