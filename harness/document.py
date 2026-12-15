# -*- coding: utf-8 -*-
"""
Markdown-Native Document Exporter & Strict ASCII Prohibition Auditor
- Exports pure UTF-8 Markdown (without BOM) into ./output/<filename>.md
- Strictly prohibits ASCII border tables (+----+), ASCII trees (├──, └──),
  Unicode box drawings (┌─┐), and ASCII flowchart arrows ([A] ---> [B])
- Preserves LaTeX / KaTeX electrical formulas (P = I^2 R, V_out, R_theta_JA)
- Enforces Clean File Gate: PDF/Print export advice is NEVER written to saved files
- Cross-OS subprocess execution safety using sys.executable + NamedTemporaryFile
"""

import logging
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional

from .mermaid_guardian import MermaidUnicodeGuardian

logger = logging.getLogger("EmbeddedExpert.DocumentExporter")

BOX_DRAWING_REGEX = re.compile(r"[\u2500-\u257F]")
ASCII_BOX_BORDER_REGEX = re.compile(r"^\s*(?:\+[=\-+]{2,}\+\s*)+$")
ASCII_FLOWCHART_ARROW_REGEX = re.compile(r"(?:\[.+?\]|\|.+?\|)\s*(?:-{2,}>|={2,}>)\s*(?:\[.+?\]|\|.+?\|)")
ASCII_TREE_REGEX = re.compile(r"[\u251C\u2514\u2502\u2500]?\s*[├└][─\-]+")
MARKDOWN_TABLE_SEPARATOR_REGEX = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$")
MERMAID_BLOCK_REGEX = re.compile(r"```mermaid\s*\n.*?```", re.DOTALL | re.IGNORECASE)
PDF_GUIDE_LEAK_REGEX = re.compile(r"Printing & PDF Export Guide|คำแนะนำสำหรับการพิมพ์หรือแปลงเป็น PDF", re.IGNORECASE)


def detect_ascii_tables_or_diagrams(text: str) -> List[Dict[str, Any]]:
    """Scans Markdown text (outside ```mermaid blocks and inline `code`) for forbidden ASCII art/tables."""
    violations: List[Dict[str, Any]] = []
    in_mermaid = False

    for idx, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.lower().startswith("```mermaid"):
            in_mermaid = True
            continue
        if in_mermaid and stripped.startswith("```"):
            in_mermaid = False
            continue
        if in_mermaid:
            continue

        clean_line = re.sub(r"`[^`\n]+`", "", stripped)
        if not clean_line:
            continue

        if ASCII_BOX_BORDER_REGEX.match(clean_line):
            violations.append(
                {
                    "line": idx,
                    "content": stripped,
                    "type": "ascii_table_border",
                    "recommendation": "Convert ASCII border table to GFM Markdown table (| ... |).",
                }
            )
        elif ASCII_TREE_REGEX.search(clean_line):
            violations.append(
                {
                    "line": idx,
                    "content": stripped,
                    "type": "ascii_tree_diagram",
                    "recommendation": "Convert ASCII tree to Mermaid flowchart (flowchart TD/LR) or Markdown table.",
                }
            )
        elif BOX_DRAWING_REGEX.search(clean_line):
            violations.append(
                {
                    "line": idx,
                    "content": stripped,
                    "type": "box_drawing_characters",
                    "recommendation": "Replace box-drawing art with Mermaid diagram or Markdown table.",
                }
            )
        elif ASCII_FLOWCHART_ARROW_REGEX.search(clean_line):
            violations.append(
                {
                    "line": idx,
                    "content": stripped,
                    "type": "ascii_flowchart_arrow",
                    "recommendation": "Convert ASCII arrow diagram into Mermaid flowchart.",
                }
            )

    return violations


def audit_document_formatting(markdown_text: str, check_clean_file_gate: bool = True) -> Dict[str, Any]:
    """Audits Markdown text for ASCII art absence, Mermaid Unicode safety, and Clean File Gate."""
    mermaid_audit = MermaidUnicodeGuardian.audit_markdown_text(markdown_text)
    table_count = sum(1 for ln in markdown_text.splitlines() if MARKDOWN_TABLE_SEPARATOR_REGEX.match(ln))
    ascii_violations = detect_ascii_tables_or_diagrams(markdown_text)

    pdf_leak = bool(PDF_GUIDE_LEAK_REGEX.search(markdown_text)) if check_clean_file_gate else False
    passed = (len(ascii_violations) == 0) and mermaid_audit["passed"] and (not pdf_leak)

    return {
        "passed": passed,
        "has_mermaid": mermaid_audit["has_mermaid"],
        "mermaid_block_count": mermaid_audit["block_count"],
        "mermaid_unicode_passed": mermaid_audit["passed"],
        "has_markdown_table": table_count > 0,
        "markdown_table_count": table_count,
        "ascii_violations": ascii_violations,
        "violation_count": len(ascii_violations),
        "clean_file_gate_passed": not pdf_leak,
        "summary": (
            "Document formatting 100% compliant (Mermaid + GFM Tables + Clean File Gate)"
            if passed
            else f"Formatting issues: ascii={len(ascii_violations)}, mermaid_ok={mermaid_audit['passed']}, pdf_leak={pdf_leak}"
        ),
    }


def get_pdf_export_guidance() -> str:
    """
    Chat-Only PDF/Printing Advisory Callout.
    NEVER save this string inside ./output/*.md files.
    """
    return (
        "> [!TIP]\n"
        "> **คำแนะนำสำหรับการพิมพ์หรือแปลงเป็น PDF (Chat-Only Printing & PDF Export Guide):**\n"
        "> รายงานวิศวกรรมถูกบันทึกเป็นไฟล์ Markdown (`.md`) เข้ารหัส UTF-8 ในโฟลเดอร์ `./output/` เพื่อคงความแม่นยำของแผนภาพวงจร/สถาปัตยกรรม Mermaid และสมการไฟฟ้า $\\LaTeX$\n"
        "> 1. **Obsidian** (แนะนำสูงสุด): เปิดไฟล์ `.md` แล้วเลือก `Export to PDF` (รองรับภาษาไทย + Mermaid + $\\LaTeX$ ครบ 100%)\n"
        "> 2. **VS Code**: ใช้ส่วนขยาย *Markdown PDF* หรือ *Markdown Preview Enhanced* -> `Export (pdf)`\n"
        "> 3. **Typora**: เมนู `File -> Export -> PDF`\n"
        "> 4. **Web Browser**: เปิดผ่าน *Markdown Viewer* แล้วกด `Ctrl + P` -> `Save as PDF`"
    )


def export_markdown_document(
    title: str,
    markdown_content: str,
    filename: str,
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Exports sanitized, clean UTF-8 (no BOM) Markdown report into ./output/<filename>.md.
    Strictly enforces Clean File Gate (strips any accidental PDF export advice).
    """
    base_root = Path(__file__).resolve().parent.parent
    base_dir = output_dir or (base_root / "output")
    base_dir.mkdir(parents=True, exist_ok=True)

    if not filename.endswith(".md"):
        filename += ".md"
    target_file = base_dir / filename

    # Auto-heal Mermaid Unicode blocks before saving
    mermaid_res = MermaidUnicodeGuardian.audit_markdown_text(markdown_content)
    cleaned_body = mermaid_res["sanitized_markdown"].strip()

    # Enforce Clean File Gate
    if PDF_GUIDE_LEAK_REGEX.search(cleaned_body):
        raise ValueError("Clean File Gate Violation: PDF export guidance must never be written into ./output/*.md")

    ascii_issues = detect_ascii_tables_or_diagrams(cleaned_body)
    if ascii_issues:
        raise ValueError(
            f"Visual Protocol Violation: {len(ascii_issues)} ASCII art/table issue(s) detected in {filename}: "
            f"{ascii_issues[0]}"
        )

    if cleaned_body.startswith(f"# {title}") or cleaned_body.startswith("# "):
        full_text = cleaned_body + "\n"
    else:
        full_text = f"# {title}\n\n{cleaned_body}\n"

    target_file.write_text(full_text, encoding="utf-8")
    logger.info("Exported clean Markdown engineering report to %s", target_file)
    return target_file


def run_safe_python_script(
    script_code: str,
    args: Optional[List[str]] = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess:
    """Executes Python safely across Windows/Linux via sys.executable + NamedTemporaryFile."""
    with tempfile.NamedTemporaryFile("w", suffix=".py", encoding="utf-8", delete=False) as tmp:
        tmp.write(script_code)
        temp_path = Path(tmp.name)

    try:
        cmd = [sys.executable, str(temp_path)]
        if args:
            cmd.extend(args)
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    finally:
        temp_path.unlink(missing_ok=True)
