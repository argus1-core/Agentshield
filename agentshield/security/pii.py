"""
PII and Secret Leakage Scrubber.
Detects and redacts credentials, financial data, and personal identifiers
before requests reach third-party LLM providers.
"""
import re
from typing import Dict, List, Tuple

PII_PATTERNS = {
    "OPENAI_API_KEY": r"sk-[a-zA-Z0-9]{20,T3BlbkFJ[a-zA-Z0-9]{20,}",
    "GENERIC_API_KEY": r"(?:api[_-]?key|secret|token)[\s:=]+['\"]?([a-zA-Z0-9_\-]{24,})['\"]?",
    "AWS_ACCESS_KEY": r"(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}",
    "GITHUB_TOKEN": r"(?:ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36}",
    "CREDIT_CARD": r"\b(?:\d{4}[ -]?){3}\d{4}\b",
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "PRIVATE_KEY": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
}

class PIIScrubber:
    def __init__(self):
        self.regexes = {name: re.compile(pat, re.IGNORECASE) for name, pat in PII_PATTERNS.items()}

    def scan(self, text: str) -> List[Dict[str, str]]:
        """Finds any sensitive tokens in the text."""
        findings = []
        if not text:
            return findings
            
        for name, rx in self.regexes.items():
            matches = rx.findall(text)
            for m in matches:
                sample = m if isinstance(m, str) else m[0] if isinstance(m, tuple) else str(m)
                # Obfuscate sample for logging
                masked_sample = sample[:4] + "..." + sample[-4:] if len(sample) > 8 else "***"
                findings.append({"type": name, "preview": masked_sample})
        return findings

    def redact(self, text: str) -> Tuple[str, int]:
        """Replaces detected PII with [REDACTED_<TYPE>]. Returns (cleaned_text, count)."""
        if not text:
            return text, 0
            
        cleaned = text
        total_redacted = 0
        for name, rx in self.regexes.items():
            matches = list(rx.finditer(cleaned))
            if matches:
                total_redacted += len(matches)
                cleaned = rx.sub(f"[REDACTED_{name}]", cleaned)
        return cleaned, total_redacted

# Global singleton
scrubber = PIIScrubber()
