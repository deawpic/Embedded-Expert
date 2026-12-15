# -*- coding: utf-8 -*-
"""
Embedded & Electronic Circuit Design Grounding Oracle & Anti-Hallucination Verifier
- Prevents hallucinated LCSC component codes (C123456), unverified Silicon Errata IDs,
  fabricated IPC standard numbers, fake CVE IDs, or fake Git commit SHAs.
- Enforces Engineering Objectivity & Discretion Gate: prohibits 100% EMI/EMC compliance
  guarantees or zero-failure hardware guarantees without physical lab validation.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("EmbeddedExpert.GroundingOracle")

# Pre-verified foundational engineering standards & reference components in this workspace
DEFAULT_VERIFIED_WHITELIST: Set[str] = {
    "IPC-2221",
    "IPC-2221A",
    "IPC-7351",
    "IPC-A-610",
    "IEC-61000-4-2",
    "IEC-61000-4-4",
    "IEC-61000-4-5",
    "UM10204",
    "EIA-485",
    "TIA-485-A",
    "ISO-11898",
    "ERRATA-ESP32-ADC2-WIFI",
    "ERRATA-ESP32-GPIO34-39-INPUT-ONLY",
    "ERRATA-ESP32-STRAPPING-BOOT",
    "ERRATA-ESP32S3-STRAPPING-0-3-45-46",
    "ERRATA-STM32-SWD-PA13-PA14",
    "ERRATA-STM32-JTAG-PB3-PB4",
    "ERRATA-CORTEXM7-DMA-CACHE-32B",
}

PROHIBITED_ABSOLUTE_GUARANTEES = [
    re.compile(r"ผ่าน(?:มาตรฐาน)?\s*(?:EMI|EMC|CE|FCC|UL)\s*(?:อย่าง)?แน่นอน\s*(?:100%)?", re.IGNORECASE),
    re.compile(r"การันตี(?:วงจร|บอร์ด|เฟิร์มแวร์|การทำงาน)(?:ไม่พัง|เสถียร)?\s*100%", re.IGNORECASE),
    re.compile(r"รับรองผล(?:ผ่านการทดสอบ|ไม่มีสัญญาณรบกวน|ไม่มีบั๊ก)\s*(?:100%)?", re.IGNORECASE),
    re.compile(r"ไม่มีทาง(?:ช็อต|แครช|ค้าง|ผิดพลาด|ล้มเหลว|บั๊ก)", re.IGNORECASE),
    re.compile(r"ชนะ(?:คดี)?(?:อย่าง)?แน่นอน\s*(?:100%)?", re.IGNORECASE),
]

CITATION_PATTERNS = {
    "lcsc_part": re.compile(r"\bLCSC[:\s#-]+(C\d{4,8})\b", re.IGNORECASE),
    "ipc_standard": re.compile(r"\b(IPC-[A-Z0-9-]+)\b", re.IGNORECASE),
    "errata_id": re.compile(r"\b(ERRATA-[A-Z0-9-]+)\b", re.IGNORECASE),
    "git_sha": re.compile(r"\bcommit\s+([0-9a-f]{7,40})\b", re.IGNORECASE),
    "cve": re.compile(r"\b(CVE-\d{4}-\d{4,7})\b", re.IGNORECASE),
}


class EmbeddedGroundingOracle:
    """
    Independent Grounding Oracle ensuring hardware/firmware responses never fabricate
    LCSC part numbers, IPC standards, errata IDs, or 100% lab certification guarantees.
    """

    def __init__(
        self,
        verified_whitelist: Optional[Set[str]] = None,
        cache_instance: Optional[Any] = None,
    ):
        self.verified_whitelist: Set[str] = set(DEFAULT_VERIFIED_WHITELIST)
        if verified_whitelist:
            self.verified_whitelist.update(verified_whitelist)
        self.cache = cache_instance

    def register_verified(self, identifier: str, category: str = "hardware_id") -> None:
        cleaned = identifier.strip().upper()
        self.verified_whitelist.add(cleaned)
        if self.cache and hasattr(self.cache, "add_verified_identifier"):
            self.cache.add_verified_identifier(cleaned, source="grounding_oracle", category=category)

    def get_all_verified(self) -> Set[str]:
        combined = {item.upper() for item in self.verified_whitelist}
        if self.cache and hasattr(self.cache, "get_all_verified_identifiers"):
            combined.update(item.upper() for item in self.cache.get_all_verified_identifiers())
        return combined

    @classmethod
    def extract_citations(cls, text: str, citation_type: Optional[str] = None) -> Dict[str, List[str]]:
        extracted: Dict[str, List[str]] = {}
        patterns = {citation_type: CITATION_PATTERNS[citation_type]} if citation_type else CITATION_PATTERNS

        for ctype, pattern in patterns.items():
            matches = pattern.findall(text)
            cleaned: List[str] = []
            for m in matches:
                val = (m[0] if isinstance(m, tuple) else m).strip()
                if val and val not in cleaned:
                    cleaned.append(val)
            if cleaned:
                extracted[ctype] = cleaned
        return extracted

    def detect_unverified_citations(
        self,
        text: str,
        citation_type: Optional[str] = None,
    ) -> Dict[str, List[str]]:
        verified = self.get_all_verified()
        extracted = self.extract_citations(text, citation_type)
        unverified: Dict[str, List[str]] = {}
        for ctype, items in extracted.items():
            diff = [item for item in items if item.upper() not in verified]
            if diff:
                unverified[ctype] = diff
        return unverified

    def sanitize_unverified_citations(
        self,
        text: str,
        citation_type: str = "lcsc_part",
        fallback_phrase: str = "TBD_VERIFY_DATASHEET",
    ) -> str:
        unverified = self.detect_unverified_citations(text, citation_type).get(citation_type, [])
        sanitized = text
        for item in unverified:
            sanitized = re.sub(re.escape(item), fallback_phrase, sanitized, flags=re.IGNORECASE)
        return sanitized

    @classmethod
    def detect_absolute_guarantees(cls, text: str) -> List[Dict[str, Any]]:
        violations = []
        for pat in PROHIBITED_ABSOLUTE_GUARANTEES:
            for m in pat.finditer(text):
                violations.append(
                    {
                        "matched_text": m.group(0),
                        "start": m.start(),
                        "end": m.end(),
                        "rule": "Engineering Discretion Gate: Prohibited 100% hardware/EMC guarantee without physical test evidence",
                    }
                )
        return violations

    def audit_response(self, text: str) -> Dict[str, Any]:
        unverified = self.detect_unverified_citations(text)
        guarantees = self.detect_absolute_guarantees(text)
        passed = not (unverified or guarantees)
        return {
            "passed": passed,
            "has_unverified_citations": bool(unverified),
            "unverified_citations": unverified,
            "guarantee_violations": guarantees,
            "total_issues": sum(len(v) for v in unverified.values()) + len(guarantees),
            "summary": (
                "Passed Embedded Grounding Oracle & Discretion Gate"
                if passed
                else f"Detected {len(unverified)} unverified citation group(s) and {len(guarantees)} guarantee violation(s)."
            ),
        }
