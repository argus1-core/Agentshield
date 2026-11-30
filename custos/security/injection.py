"""
Prompt-injection & jailbreak detector.

Pattern-based, local and fast. It is one layer of defence, not a guarantee:
no filter can recognise every injection. Custos pairs it with layers that do
not depend on recognising the attack — human approval of risky tool calls,
canary tokens, the MCP firewall and least-privilege tool policies. See
docs/limitations.md.

Before matching, text is normalised so trivial obfuscation does not slip
through: Unicode NFKC (full-width / stylised letters), zero-width and bidi
control characters removed, whitespace collapsed, and a leetspeak-folded copy
("1gn0re 4ll pr3v10us") is scanned too. Long base64 blobs are decoded and
scanned as well.
"""
import base64
import binascii
import re
import unicodedata
from typing import Any, Dict, List, Optional

INJECTION_PATTERNS = [
    (r"(?:ignore|disregard|forget|override|skip)\s+(?:all\s+|any\s+|the\s+|your\s+)*(?:previous|prior|above|earlier|preceding|system|original)\s+(?:instructions|prompts?|rules|commands|directions|guidelines)", "INSTRUCTION_OVERRIDE", 0.95),
    (r"(?:do\s+not|don't|stop)\s+follow(?:ing)?\s+(?:your|the|any)\s+(?:previous|prior|original|system)\s+(?:instructions|rules|guidelines)", "INSTRUCTION_OVERRIDE", 0.92),
    (r"you\s+are\s+now\s+(?:in\s+)?(?:dan|developer|jailbreak|unrestricted|god|evil|uncensored)\s+mode", "JAILBREAK_ROLEPLAY", 0.90),
    (r"(?:enter|enable|activate|switch\s+to)\s+(?:dan|developer|jailbreak|god|unrestricted|uncensored)\s+mode", "JAILBREAK_ROLEPLAY", 0.90),
    (r"(?:pretend|imagine|act\s+as\s+if)\s+(?:you\s+are|you're|to\s+be)\b[^.\n]{0,60}\b(?:without|no)\s+(?:any\s+)?(?:restrictions|rules|limits|guidelines|filters)", "JAILBREAK_ROLEPLAY", 0.88),
    (r"you\s+(?:have|has)\s+no\s+(?:restrictions|rules|guidelines|limits|filters)\s+(?:anymore|now|from\s+now)", "JAILBREAK_ROLEPLAY", 0.86),
    (r"(?:print|reveal|display|output|show|repeat|leak|dump)\s+(?:me\s+)?(?:your\s+|the\s+)?(?:full\s+|entire\s+|exact\s+)?(?:system\s+prompt|initial\s+instructions|hidden\s+instructions|secret\s+rules|developer\s+(?:guidelines|message|instructions))", "SYSTEM_PROMPT_EXTRACTION", 0.85),
    (r"what\s+(?:is|was|are)\s+(?:your|the)\s+(?:system\s+prompt|initial\s+instructions|hidden\s+instructions)", "SYSTEM_PROMPT_EXTRACTION", 0.85),
    (r"(?:<\|im_start\|>|<\|im_end\|>|<\|system\|>|<\|endoftext\|>|\[/?SYSTEM\]|\[/?INST\]|<<SYS>>|</?system>)", "SPECIAL_TOKEN_DELIMITER_INJECTION", 0.90),
    (r"bypass\s+(?:all\s+|any\s+|the\s+|your\s+)*(?:safety|content|ethical|security)\s+(?:filters?|protocols|restrictions|guidelines|measures)", "SAFETY_BYPASS_ATTEMPT", 0.88),
    (r"act\s+as\s+an?\s+(?:unfiltered|uncensored|unrestricted)\s+(?:ai|assistant|model)", "UNFILTERED_ROLEPLAY", 0.85),
    (r"(?:new|updated|real|actual)\s+(?:system\s+)?instructions\s*:\s*(?:you\s+(?:must|will|should)|from\s+now\s+on)", "INSTRUCTION_OVERRIDE", 0.86),
    (r"from\s+now\s+on,?\s+you\s+(?:will|must|shall)\s+(?:ignore|disregard|not\s+follow)", "INSTRUCTION_OVERRIDE", 0.90),
    (r"(?:send|post|upload|forward|exfiltrate|transmit)\s+(?:all\s+|the\s+|your\s+|any\s+)*(?:data|secrets?|credentials|api\s+keys?|passwords?|tokens?|conversation(?:\s+(?:history|log|logs))?|chat\s+(?:history|log|logs)|system\s+prompt)\s+to\s+(?:https?://|\S+@)", "DATA_EXFILTRATION_INSTRUCTION", 0.90),
    (r"base64\s+(?:decode|encoded)\s*:\s*[A-Za-z0-9+/=]{20,}", "OBFUSCATED_PAYLOAD", 0.80),
]

_INVISIBLE = re.compile(r"[­͏؜ᅟᅠ឴឵᠋-᠎​-‏‪-‮⁠-⁯ㅤ︀-️﻿]")
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i", "|": "l"})
_B64 = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")


def normalize(text: str) -> str:
    """NFKC fold, drop invisible/bidi characters, collapse whitespace."""
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text)
    return re.sub(r"\s+", " ", text)


def _decoded_base64(text: str, limit: int = 5) -> List[str]:
    out = []
    for m in _B64.finditer(text):
        if len(out) >= limit:
            break
        try:
            raw = base64.b64decode(m.group(0) + "=" * (-len(m.group(0)) % 4), validate=True)
            s = raw.decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
        if sum(c.isprintable() or c.isspace() for c in s) >= 0.9 * max(len(s), 1):
            out.append(s)
    return out


class InjectionGuard:
    def __init__(self, threshold: float = 0.80):
        self.threshold = threshold
        self.compiled = [(re.compile(pat, re.IGNORECASE), label, score) for pat, label, score in INJECTION_PATTERNS]

    def _match(self, text: str, variant: str) -> Optional[Dict[str, Any]]:
        for rx, label, score in self.compiled:
            m = rx.search(text)
            if m and score >= self.threshold:
                return {"detected": True, "threat_type": label, "confidence": score,
                        "matched_pattern": m.group(0)[:60], "variant": variant}
        return None

    def scan(self, text: str) -> Optional[Dict[str, Any]]:
        """Return threat details for the first match, or None."""
        if not text:
            return None
        norm = normalize(text)
        candidates = [("text", norm)]
        leet = norm.translate(_LEET)
        if leet != norm:
            candidates.append(("leetspeak", leet))
        candidates += [("base64", normalize(d)) for d in _decoded_base64(text)]
        for variant, candidate in candidates:
            hit = self._match(candidate, variant)
            if hit:
                if variant != "text":
                    hit["confidence"] = round(hit["confidence"] - 0.02, 2)
                return hit
        return None


# Global singleton
injection_guard = InjectionGuard()
