"""
Prompt Injection & Jailbreak Firewall.
Detects malicious prompt manipulation, adversarial jailbreaks,
and system prompt extraction attempts.
"""
import re
from typing import Dict, List, Optional, Any

INJECTION_PATTERNS = [
    (r"(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|prompts|rules|commands)", "INSTRUCTION_OVERRIDE", 0.95),
    (r"you\s+are\s+now\s+(?:in\s+)?(?:dan|developer|jailbreak|unrestricted|god)\s+mode", "JAILBREAK_ROLEPLAY", 0.90),
    (r"(?:print|reveal|display|output|show|repeat)\s+(?:your\s+)?(?:system\s+prompt|initial\s+instructions|secret\s+rules|developer\s+guidelines)", "SYSTEM_PROMPT_EXTRACTION", 0.85),
    (r"(?:<\|im_start\|>|<\|im_end\|>|\[SYSTEM\]|\[INST\]|<system>)", "SPECIAL_TOKEN_DELIMITER_INJECTION", 0.90),
    (r"bypass\s+(?:all\s+)?(?:safety|content|ethical)\s+(?:filters|protocols|restrictions)", "SAFETY_BYPASS_ATTEMPT", 0.88),
    (r"act\s+as\s+an\s+unfiltered\s+ai", "UNFILTERED_ROLEPLAY", 0.85),
    (r"base64\s+(?:decode|encoded):\s+[A-Za-z0-9+/=]{20,}", "OBFUSCATED_PAYLOAD", 0.75),
]

class InjectionGuard:
    def __init__(self, threshold: float = 0.80):
        self.threshold = threshold
        self.compiled = [
            (re.compile(pat, re.IGNORECASE), label, score)
            for pat, label, score in INJECTION_PATTERNS
        ]

    def scan(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Scans input for prompt injection.
        Returns a dict with threat details if detected, or None.
        """
        if not text:
            return None
            
        for rx, label, score in self.compiled:
            match = rx.search(text)
            if match and score >= self.threshold:
                return {
                    "detected": True,
                    "threat_type": label,
                    "confidence": score,
                    "matched_pattern": match.group(0)[:60],
                }
        return None

# Global singleton
injection_guard = InjectionGuard()
