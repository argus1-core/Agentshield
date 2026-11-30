"""
Backward compatibility with the project's previous name (AgentShield).

* Environment variables: ``CUSTOS_*`` wins, ``AGENTSHIELD_*`` still works.
* Request headers: ``X-Custos-*`` wins, ``X-AgentShield-*`` still works.
* Data: on first start, ``~/.agentshield`` is copied to ``~/.custos`` (the old
  folder is left untouched).
"""
import os
import shutil
from pathlib import Path
from typing import Mapping, Optional


def env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Read CUSTOS_<name>, falling back to the legacy AGENTSHIELD_<name>."""
    value = os.getenv(f"CUSTOS_{name}")
    if value is None:
        value = os.getenv(f"AGENTSHIELD_{name}")
    return default if value is None else value


def header(headers: Mapping[str, str], name: str) -> str:
    """Read X-Custos-<name>, falling back to the legacy X-AgentShield-<name> (case-insensitive mappings)."""
    return headers.get(f"x-custos-{name}") or headers.get(f"x-agentshield-{name}") or ""


def migrate_legacy_data(home: Optional[Path] = None) -> bool:
    """Copy ~/.agentshield to ~/.custos once. Returns True when data was migrated."""
    home = home or Path.home()
    old, new = home / ".agentshield", home / ".custos"
    if new.exists() or not old.is_dir():
        return False
    try:
        shutil.copytree(old, new)
        return True
    except OSError:
        return False
