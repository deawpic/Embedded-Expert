# -*- coding: utf-8 -*-
"""
Mermaid Diagram Unicode, Thai & Non-ASCII Safety Guardian
Prevents Mermaid lexer crashes in circuit/firmware block diagrams, pinout flows,
and state-machine diagrams containing Thai or engineering symbols ((), [], /, :).
"""

import re
from typing import Any, Dict, List, Tuple

NON_ASCII_REGEX = re.compile(r"[^\x00-\x7F]")
THAI_REGEX = re.compile(r"[\u0E00-\u0E7F]")

INCOMPATIBLE_UNICODE_DIAGRAMS = {
    "classdiagram",
    "statediagram",
    "statediagram-v2",
    "erdiagram",
    "gitgraph",
}

MERMAID_BLOCK_REGEX = re.compile(r"(```mermaid\s*\n)(.*?)(```)", re.DOTALL | re.IGNORECASE)


class MermaidSyntaxErrorDetail:
    """Represents a detected Mermaid syntax or Unicode violation."""

    def __init__(
        self,
        rule: str,
        line_number: int,
        line_content: str,
        message: str,
        severity: str = "ERROR",
    ):
        self.rule = rule
        self.line_number = line_number
        self.line_content = line_content.strip()
        self.message = message
        self.severity = severity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule": self.rule,
            "line_number": self.line_number,
            "line_content": self.line_content,
            "message": self.message,
            "severity": self.severity,
        }


class MermaidUnicodeGuardian:
    """Automated Validator, Linter & Auto-Sanitizer for Mermaid diagrams."""

    @staticmethod
    def contains_non_ascii(text: str) -> bool:
        return bool(NON_ASCII_REGEX.search(text))

    @staticmethod
    def contains_thai(text: str) -> bool:
        return bool(THAI_REGEX.search(text))

    @classmethod
    def extract_diagram_type(cls, mermaid_code: str) -> Tuple[str, str]:
        for line in mermaid_code.strip().splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("%%"):
                continue
            return stripped.split()[0].lower(), stripped
        return "unknown", ""

    @classmethod
    def validate(cls, mermaid_code: str) -> Dict[str, Any]:
        errors: List[MermaidSyntaxErrorDetail] = []
        warnings: List[MermaidSyntaxErrorDetail] = []

        code_clean = mermaid_code.strip()
        if not code_clean:
            return {"passed": True, "errors": [], "warnings": [], "diagram_type": "empty"}

        diag_type, header_line = cls.extract_diagram_type(code_clean)
        has_unicode = cls.contains_non_ascii(code_clean)

        if diag_type in INCOMPATIBLE_UNICODE_DIAGRAMS and has_unicode:
            errors.append(
                MermaidSyntaxErrorDetail(
                    rule="Incompatible Diagram Type with Unicode",
                    line_number=1,
                    line_content=header_line,
                    message=(
                        f"'{diag_type}' crashes Mermaid lexer with Thai/Non-ASCII text. "
                        "Must convert to 'flowchart TD' or 'flowchart LR'."
                    ),
                    severity="FATAL",
                )
            )

        lines = code_clean.splitlines()
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("%%"):
                continue
            if idx == 1 and diag_type in line.lower():
                continue

            if stripped.lower().startswith("subgraph"):
                subgraph_match = re.match(r"subgraph\s+([^\s\[\]\(\)]+)(.*)", stripped, re.IGNORECASE)
                if subgraph_match:
                    sub_id = subgraph_match.group(1).strip()
                    sub_rest = subgraph_match.group(2).strip()
                    if cls.contains_non_ascii(sub_id) and not sub_rest:
                        errors.append(
                            MermaidSyntaxErrorDetail(
                                rule="ASCII Subgraph ID Required",
                                line_number=idx,
                                line_content=stripped,
                                message=f"Subgraph ID '{sub_id}' contains Non-ASCII. Use: subgraph Sub_1 [\"Label\"]",
                            )
                        )

            for m in re.finditer(r"\b([a-zA-Z0-9_]+)\[([^\"\]\n]*[\u0E00-\u0E7F][^\"\]\n]*)\]", line):
                errors.append(
                    MermaidSyntaxErrorDetail(
                        rule="Unquoted Square Label with Thai",
                        line_number=idx,
                        line_content=m.group(0),
                        message=f"Node '{m.group(1)}' label must be wrapped in double quotes [\"...\"].",
                    )
                )

            for m in re.finditer(r"\b([a-zA-Z0-9_]+)\(([^\"\)\n]*[\u0E00-\u0E7F][^\"\)\n]*)\)", line):
                errors.append(
                    MermaidSyntaxErrorDetail(
                        rule="Unquoted Round Label with Thai",
                        line_number=idx,
                        line_content=m.group(0),
                        message=f"Node '{m.group(1)}' label must be wrapped in double quotes (\"...\").",
                    )
                )

            line_outside_quotes = re.sub(r"\"[^\"\n]*\"", "\"\"", line)
            for m in re.finditer(
                r"([\u0E00-\u0E7F][\u0E00-\u0E7F0-9_]*)\s*(\[|\(|\{|\-\-|\-\.\-|==>|-->)",
                line_outside_quotes,
            ):
                errors.append(
                    MermaidSyntaxErrorDetail(
                        rule="ASCII Node ID Required",
                        line_number=idx,
                        line_content=line,
                        message=f"Node ID '{m.group(1)}' contains Thai characters. Node IDs must be ASCII.",
                    )
                )

        return {
            "passed": len(errors) == 0,
            "diagram_type": diag_type,
            "has_unicode": has_unicode,
            "errors": [e.to_dict() for e in errors],
            "warnings": [w.to_dict() for w in warnings],
        }

    @classmethod
    def sanitize(cls, mermaid_code: str) -> Tuple[str, List[str]]:
        fixes: List[str] = []
        lines = mermaid_code.strip().splitlines()
        if not lines:
            return mermaid_code, fixes

        diag_type, _ = cls.extract_diagram_type(mermaid_code)
        has_unicode = cls.contains_non_ascii(mermaid_code)

        sanitized_lines: List[str] = []
        first_line_processed = False
        id_counter = 1
        thai_id_map: Dict[str, str] = {}

        for line in lines:
            stripped = line.strip()
            if not first_line_processed and (diag_type in stripped.lower() or stripped.startswith("graph")):
                if diag_type in INCOMPATIBLE_UNICODE_DIAGRAMS and has_unicode:
                    sanitized_lines.append("flowchart TD")
                    fixes.append(f"Converted '{diag_type}' to 'flowchart TD'")
                else:
                    sanitized_lines.append(line)
                first_line_processed = True
                continue

            if not stripped or stripped.startswith("%%"):
                sanitized_lines.append(line)
                continue

            current_line = line

            sub_m = re.match(r"^(\s*subgraph\s+)([\u0E00-\u0E7F][^\s\[\]\(\)]+)\s*$", current_line)
            if sub_m:
                sub_id = f"Sub_{id_counter}"
                id_counter += 1
                current_line = f'{sub_m.group(1)}{sub_id} ["{sub_m.group(2)}"]'
                fixes.append(f"Normalized Subgraph ID to '{sub_id}'")

            sub_named = re.match(
                r"^(\s*subgraph\s+)([a-zA-Z0-9_]+)\s+([\u0E00-\u0E7F][^\"\[\]\n]+)$",
                current_line,
            )
            if sub_named:
                current_line = f'{sub_named.group(1)}{sub_named.group(2)} ["{sub_named.group(3).strip()}"]'
                fixes.append("Wrapped Subgraph label in quotes")

            def fix_sq(m: re.Match) -> str:
                content = m.group(2)
                if content.startswith('"') and content.endswith('"'):
                    return m.group(0)
                fixes.append(f"Quoted square label [{content[:18]}...]")
                return f'{m.group(1)}["{content}"]'

            current_line = re.sub(
                r"(\b[a-zA-Z0-9_]+)\[([^\"\]\n]*[\u0E00-\u0E7F][^\"\]\n]*)\]",
                fix_sq,
                current_line,
            )

            def fix_rd(m: re.Match) -> str:
                content = m.group(2)
                if content.startswith('"') and content.endswith('"'):
                    return m.group(0)
                fixes.append(f"Quoted round label ({content[:18]}...)")
                return f'{m.group(1)}("{content}")'

            current_line = re.sub(
                r"(\b[a-zA-Z0-9_]+)\(([^\"\)\n]*[\u0E00-\u0E7F][^\"\)\n]*)\)",
                fix_rd,
                current_line,
            )

            thai_ids = re.findall(
                r"(?:^|\s)([\u0E00-\u0E7F][\u0E00-\u0E7F0-9_]*)\s*(?:\[|\(|\{|\-\-|\-\.\-|==>|-->)",
                current_line,
            )
            for tid in dict.fromkeys(thai_ids):
                if tid not in thai_id_map:
                    thai_id_map[tid] = f"Node_{id_counter}"
                    id_counter += 1
                ascii_id = thai_id_map[tid]
                pat = re.compile(r"(^|\s)" + re.escape(tid) + r"(\s*(?:\[|\(|\{|\-\-|\-\.\-|==>|-->))")
                current_line = pat.sub(r"\g<1>" + ascii_id + r"\g<2>", current_line)
                fixes.append(f"Replaced Thai Node ID '{tid}' -> '{ascii_id}'")

            sanitized_lines.append(current_line)

        final_code = "\n".join(sanitized_lines)
        for tid, ascii_id in thai_id_map.items():
            edge_pat = re.compile(
                r"(---|-->|-\.->|==>)\s*" + re.escape(tid) + r"(?=[^a-zA-Z0-9_\u0E00-\u0E7F]|$)"
            )
            final_code = edge_pat.sub(r"\g<1> " + ascii_id, final_code)

        return final_code, fixes

    @classmethod
    def audit_markdown_text(cls, markdown_text: str) -> Dict[str, Any]:
        matches = list(MERMAID_BLOCK_REGEX.finditer(markdown_text))
        if not matches:
            return {
                "has_mermaid": False,
                "block_count": 0,
                "passed": True,
                "reports": [],
                "sanitized_markdown": markdown_text,
            }

        reports = []
        all_passed = True
        sanitized_text = markdown_text

        for m in reversed(matches):
            prefix, body, suffix = m.group(1), m.group(2), m.group(3)
            val_res = cls.validate(body)
            sanitized_body, fixes = cls.sanitize(body)
            if not val_res["passed"]:
                all_passed = False

            reports.append(
                {
                    "validation": val_res,
                    "fixes_applied": fixes,
                    "sanitized_code": sanitized_body.strip(),
                }
            )
            sanitized_block = f"{prefix}{sanitized_body.strip()}\n{suffix}"
            start, end = m.span()
            sanitized_text = sanitized_text[:start] + sanitized_block + sanitized_text[end:]

        reports.reverse()
        return {
            "has_mermaid": True,
            "block_count": len(matches),
            "passed": all_passed,
            "reports": reports,
            "sanitized_markdown": sanitized_text,
        }


def sanitize_mermaid(code: str) -> Tuple[str, List[str]]:
    return MermaidUnicodeGuardian.sanitize(code)


def validate_mermaid(code: str) -> Dict[str, Any]:
    return MermaidUnicodeGuardian.validate(code)
