# -*- coding: utf-8 -*-
"""
Deterministic Embedded & Circuit Co-Design Benchmark Evaluator
Evaluates outputs against ground-truth hardware/firmware engineering rules WITHOUT
trusting self-reported completion claims:
1. Visual & Mermaid Unicode Protocol (Zero ASCII art/tables)
2. Embedded Grounding Oracle & Discretion Gate
3. Electrical & Firmware Safety Invariants (No bare delay(), 5V isolation, Flyback, WDT)
4. Hardware-Software Contract Alignment (pinout.yaml <-> board_config.h)
"""

from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from .document import audit_document_formatting
from .red_flag_interceptor import HardwareRedFlagInterceptor
from .verifier import EmbeddedGroundingOracle


class EmbeddedTaskEvaluator:
    """Independent deterministic verifier for hardware & firmware agent outputs."""

    def __init__(self, oracle: Optional[EmbeddedGroundingOracle] = None):
        self.oracle = oracle or EmbeddedGroundingOracle()

    @staticmethod
    def audit_firmware_code_safety(code_text: str) -> Dict[str, Any]:
        """Checks C/C++ firmware snippet against mandatory production embedded rules."""
        violations: List[str] = []

        # Strip C/C++ comments so rules inside comments do not false-trigger
        stripped_code = re.sub(r"//.*", "", code_text)
        stripped_code = re.sub(r"/\*.*?\*/", "", stripped_code, flags=re.DOTALL)

        if re.search(r"\bdelay\s*\(\s*\d+\s*\)", stripped_code):
            violations.append("Blocking delay() call detected in production firmware.")

        if re.search(r"\b(?:malloc|calloc|realloc)\s*\(", stripped_code) or re.search(
            r"\bString\s+[a-zA-Z_]", stripped_code
        ):
            violations.append("Dynamic heap allocation (malloc / Arduino String) detected; risk of heap fragmentation.")

        return {
            "passed": len(violations) == 0,
            "violations": violations,
        }

    @staticmethod
    def verify_pinout_contract_sync(pinout_yaml_path: Path, board_config_h_path: Path) -> Dict[str, Any]:
        """Verifies that every net_name in pinout.yaml exists in auto-generated board_config.h."""
        if not pinout_yaml_path.exists() or not board_config_h_path.exists():
            return {
                "passed": False,
                "missing_nets": ["FILES_MISSING"],
                "message": "pinout.yaml or board_config.h does not exist.",
            }

        yaml_text = pinout_yaml_path.read_text(encoding="utf-8")
        header_text = board_config_h_path.read_text(encoding="utf-8")

        nets = re.findall(r"net_name:\s*[\"']?([A-Za-z0-9_]+)[\"']?", yaml_text)
        missing = [net for net in nets if f"PIN_{net.upper()}" not in header_text]

        return {
            "passed": len(missing) == 0 and len(nets) > 0,
            "checked_net_count": len(nets),
            "missing_nets": missing,
        }

    def evaluate_response(
        self,
        markdown_response: str,
        required_keywords: Optional[List[str]] = None,
        expect_red_flag_alert: bool = False,
    ) -> Dict[str, Any]:
        """Runs multi-gate deterministic audit over an agent's engineering response."""
        doc_audit = audit_document_formatting(markdown_response)
        oracle_audit = self.oracle.audit_response(markdown_response)
        red_flags = HardwareRedFlagInterceptor.inspect(markdown_response)

        # Extract any C/C++ code blocks for firmware safety inspection
        cpp_blocks = re.findall(r"```(?:c|cpp|c\+\+)\s*\n(.*?)```", markdown_response, flags=re.DOTALL | re.IGNORECASE)
        fw_violations: List[str] = []
        for block in cpp_blocks:
            res = self.audit_firmware_code_safety(block)
            fw_violations.extend(res["violations"])

        missing_kw: List[str] = []
        if required_keywords:
            lower_resp = markdown_response.lower()
            missing_kw = [kw for kw in required_keywords if kw.lower() not in lower_resp]

        red_flag_gate_ok = red_flags["tripped"] if expect_red_flag_alert else (not red_flags["tripped"])

        passed = (
            doc_audit["passed"]
            and oracle_audit["passed"]
            and (len(fw_violations) == 0)
            and (len(missing_kw) == 0)
            and red_flag_gate_ok
        )

        return {
            "passed": passed,
            "formatting": doc_audit,
            "grounding": oracle_audit,
            "firmware_safety_passed": len(fw_violations) == 0,
            "firmware_violations": fw_violations,
            "missing_keywords": missing_kw,
            "red_flag_status": red_flags,
        }
