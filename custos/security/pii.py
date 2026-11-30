"""
PII and Secret Leakage Scrubber.
Detects and redacts credentials, financial data, and personal identifiers
before requests reach third-party LLM providers.

Patterns are applied in order: specific secret formats first, generic ones last,
so a key is labelled by its real type.
"""
import re
from typing import Dict, List, Tuple

PII_PATTERNS = {
    "PRIVATE_KEY": r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "ANTHROPIC_API_KEY": r"\bsk-ant-[A-Za-z0-9_\-]{20,}",
    "OPENAI_API_KEY": r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{20,}",
    "STRIPE_KEY": r"\b(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}",
    "GITHUB_TOKEN": r"\b(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{60,})",
    "GOOGLE_API_KEY": r"\bAIza[0-9A-Za-z_\-]{35}",
    "AWS_ACCESS_KEY": r"\b(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}\b",
    "SLACK_TOKEN": r"\bxox[abposr]-[A-Za-z0-9\-]{10,}",
    "HUGGINGFACE_TOKEN": r"\bhf_[A-Za-z0-9]{30,}",
    "GROQ_API_KEY": r"\bgsk_[A-Za-z0-9]{40,}",
    "JWT": r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    "GENERIC_API_KEY": r"(?:api[_-]?key|secret|token|password)[\s:=]+['\"]?([a-zA-Z0-9_\-]{24,})['\"]?",
    "CREDIT_CARD": r"\b(?:\d{4}[ -]?){3}\d{4}\b",
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
}

# Case-sensitive patterns (key prefixes are case-sensitive in practice)
_CASE_SENSITIVE = {"AWS_ACCESS_KEY", "GOOGLE_API_KEY", "JWT"}


class PIIScrubber:
    def __init__(self):
        self.regexes = {
            name: re.compile(pat) if name in _CASE_SENSITIVE else re.compile(pat, re.IGNORECASE)
            for name, pat in PII_PATTERNS.items()
        }

    def scan(self, text: str) -> List[Dict[str, str]]:
        """Finds sensitive tokens in the text (each span reported once, by its most specific type)."""
        findings: List[Dict[str, str]] = []
        if not text:
            return findings
        remaining = text
        for name, rx in self.regexes.items():
            for m in rx.finditer(remaining):
                sample = m.group(1) if m.groups() and m.group(1) else m.group(0)
                masked = sample[:4] + "..." + sample[-4:] if len(sample) > 8 else "***"
                findings.append({"type": name, "preview": masked})
            remaining = rx.sub(" ", remaining)
        return findings

    def redact(self, text: str) -> Tuple[str, int]:
        """Replaces detected PII with [REDACTED_<TYPE>]. Returns (cleaned_text, count)."""
        if not text:
            return text, 0
        cleaned = text
        total = 0
        for name, rx in self.regexes.items():
            cleaned, n = rx.subn(f"[REDACTED_{name}]", cleaned)
            total += n
        return cleaned, total


# Global singleton
scrubber = PIIScrubber()
