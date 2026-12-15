# -*- coding: utf-8 -*-
"""
Embedded & Electronic Circuit Design Expert Harness (Enterprise Profile)
Core Engine: Dual-Layer Cache, Grounding Oracle, Hardware Red-Flag Interceptor,
Mermaid Unicode Guardian, Clean Markdown Exporter, Token/Test Policy Guardian,
and Deterministic Co-Design Evaluator.
"""

from .cache import DualLayerCache, call_with_exponential_backoff
from .document import (
    audit_document_formatting,
    detect_ascii_tables_or_diagrams,
    export_markdown_document,
    get_pdf_export_guidance,
    run_safe_python_script,
)
from .mermaid_guardian import MermaidUnicodeGuardian, sanitize_mermaid, validate_mermaid
from .red_flag_interceptor import HardwareRedFlagInterceptor, LoopDetector, RunawayBudgetGuard
from .test_guardian import TestControlGuardian, audit_test_policy_compliance
from .verifier import EmbeddedGroundingOracle

__all__ = [
    "DualLayerCache",
    "call_with_exponential_backoff",
    "EmbeddedGroundingOracle",
    "HardwareRedFlagInterceptor",
    "RunawayBudgetGuard",
    "LoopDetector",
    "MermaidUnicodeGuardian",
    "sanitize_mermaid",
    "validate_mermaid",
    "audit_document_formatting",
    "detect_ascii_tables_or_diagrams",
    "export_markdown_document",
    "get_pdf_export_guidance",
    "run_safe_python_script",
    "TestControlGuardian",
    "audit_test_policy_compliance",
]
