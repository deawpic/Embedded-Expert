# -*- coding: utf-8 -*-
"""
Strict Token Optimization & Test Control Guardian for Embedded & Circuit Harness
1. Default: Strict Zero-Test Policy (Implementation-Only Mode)
2. Explicit Opt-In Trigger Words ("write test", "unit test", "test this", "run tests", "generate test suite")
3. Log Suppression Flags (pio test --without-uploading, pytest -q --tb=short --maxfail=1)
4. Hard Auto-Fix Loop Cap: Maximum 2 attempts before immediate stop
5. Fast Static Verification Alternatives (pio check, kicad-cli sch erc, ruff check, sync_pinout.py)
"""

import re
from typing import Any, Dict, List

TRIGGER_KEYWORDS: List[str] = [
    "write test",
    "unit test",
    "test this",
    "run tests",
    "generate test suite",
    "run test",
    "เขียนเทส",
    "รันเทส",
]

SUPPRESSED_COMMANDS: Dict[str, str] = {
    "python": "pytest {path} -q --tb=short --maxfail=1",
    "platformio": "pio test -e {pkg} -f {test_name} --without-uploading",
    "cpp": "ctest -R {test_name} --output-on-failure --stop-on-failure",
    "typescript": "npx vitest run {path} --reporter=compact",
}

STATIC_CHECKERS: Dict[str, List[str]] = {
    "firmware": ["pio check --severity=high --fail-on-defect=high", "pio run"],
    "hardware": ["kicad-cli sch erc --exit-code-violations", "python scripts/sync_pinout.py --check"],
    "python": ["python -m py_compile", "ruff check .", "mypy --quick ."],
}

MAX_AUTO_FIX_ATTEMPTS: int = 2


class TestControlGuardian:
    """Enforces Strict Zero-Test by default, log suppression, and max-2 auto-fix attempts."""

    def __init__(self, max_auto_fix_attempts: int = MAX_AUTO_FIX_ATTEMPTS):
        self.max_auto_fix_attempts = max_auto_fix_attempts
        self.current_attempt = 0

    @staticmethod
    def is_testing_triggered(prompt: str) -> bool:
        lower = prompt.lower()
        return any(kw.lower() in lower for kw in TRIGGER_KEYWORDS)

    @staticmethod
    def get_suppressed_command(
        language: str,
        path: str = "",
        test_name: str = "",
        pkg: str = "native",
    ) -> str:
        tmpl = SUPPRESSED_COMMANDS.get(language.lower(), SUPPRESSED_COMMANDS["python"])
        return tmpl.format(
            path=path or "<path>",
            test_name=test_name or "<test_filter>",
            pkg=pkg or "native",
        )

    @staticmethod
    def get_static_checkers(domain: str) -> List[str]:
        return STATIC_CHECKERS.get(domain.lower(), STATIC_CHECKERS["python"])

    def record_attempt(self) -> Dict[str, Any]:
        self.current_attempt += 1
        allowed = self.current_attempt <= self.max_auto_fix_attempts
        return {
            "attempt": self.current_attempt,
            "max_allowed": self.max_auto_fix_attempts,
            "allowed": allowed,
            "must_stop": not allowed,
            "message": (
                f"Attempt {self.current_attempt}/{self.max_auto_fix_attempts}"
                if allowed
                else f"HARD STOP: Max {self.max_auto_fix_attempts} auto-fix attempts reached. Revert broken test changes and report < 5 lines."
            ),
        }

    def reset_attempts(self) -> None:
        self.current_attempt = 0

    @staticmethod
    def format_concise_failure(raw_output: str, max_lines: int = 5) -> str:
        lines = [ln.strip() for ln in raw_output.splitlines() if ln.strip()]
        if not lines:
            return "Failed with empty output."
        matched = [
            ln for ln in lines if any(k in ln.lower() for k in ("error:", "failed", "assert", "undefined reference", "fatal"))
        ]
        selected = matched[-max_lines:] if matched else lines[-max_lines:]
        return "\n".join(selected[:max_lines])

    @staticmethod
    def audit_file_access(file_path: str, is_testing_mode: bool) -> Dict[str, Any]:
        normalized = file_path.replace("\\", "/")
        test_pat = re.compile(r"(^|/)(test_|.*_test\.|__tests__/|tests/|firmware/test/|\.spec\.|\.test\.)")
        if test_pat.search(normalized) and not is_testing_mode:
            return {
                "allowed": False,
                "reason": f"Zero-Test Policy Violation: '{file_path}' blocked in Implementation-Only Mode.",
            }
        return {"allowed": True, "reason": "Access allowed"}


def audit_test_policy_compliance(markdown_content: str) -> Dict[str, Any]:
    """Audits AGENTS.md / GEMINI.md / CLAUDE.md for Strict Token Optimization compliance."""
    indicators = [
        ("zero_test_policy", r"(zero-test|implementation-only|ห้ามเขียน.*test)", "Strict Zero-Test Policy"),
        ("explicit_opt_in", r"(opt-in|trigger words|write test|unit test)", "Explicit Opt-In Triggers"),
        ("log_suppression", r"(--tb=short|-q|--without-uploading|ระงับ.*log)", "Log Suppression Flags"),
        ("auto_fix_limit", r"(max.*2|ไม่เกิน 2|2 attempts|auto-fix)", "Max 2 Auto-Fix Attempts"),
        ("static_checks", r"(pio check|kicad-cli|ruff|mypy|static)", "Lightweight Static Verification"),
    ]
    found, missing = [], []
    for _, pat, label in indicators:
        if re.search(pat, markdown_content, re.IGNORECASE):
            found.append(label)
        else:
            missing.append(label)
    return {
        "passed": len(missing) == 0,
        "score": int((len(found) / len(indicators)) * 100),
        "found_rules": found,
        "missing_rules": missing,
    }
