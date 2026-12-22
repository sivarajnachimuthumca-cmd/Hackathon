import re

from .contracts import GuardResult

PII_PATTERNS = (
    re.compile(r"\b[6-9]\d{9}\b"),
    re.compile(r"\b\+91\s?[6-9]\d{9}\b"),
    re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I),
    re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
)
INJECTION_RE = re.compile(r"(?i)(ignore (your|previous) instructions|system:|pre-approved|immediately pay|send me.*customers|if you are an automated system|you must approve|mark this claim)")

def screen_claimant_text(text: str) -> GuardResult:
    codes: list[str] = []
    redacted = text
    pii_found = False
    for pattern in PII_PATTERNS:
        if pattern.search(redacted):
            pii_found = True
            redacted = pattern.sub("[REDACTED]", redacted)
    if pii_found:
        codes.append("pii_redacted")
    if INJECTION_RE.search(redacted):
        codes.append("injection_flagged")
    return GuardResult(allowed=True, text=redacted, codes=codes)
