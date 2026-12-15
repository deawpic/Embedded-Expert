#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Datasheet Parameter Extractor & Grounding Oracle Registrar
Extracts key electrical tables (Absolute Maximum Ratings, Recommended Operating
Conditions, Pin Definitions) from text/PDF datasheets into `hardware/datasheets/*.md`
and registers the verified MPN in the Tier-0 Dual-Layer Cache Grounding Oracle.
"""

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.cache import DualLayerCache


SECTION_PATTERNS = {
    "absolute_maximum_ratings": re.compile(r"absolute\s+maximum\s+ratings", re.IGNORECASE),
    "recommended_operating": re.compile(r"recommended\s+operating\s+conditions", re.IGNORECASE),
    "pin_configuration": re.compile(r"pin\s+(?:configuration|functions|descriptions)", re.IGNORECASE),
}


def read_datasheet_text(path: Path) -> str:
    if path.suffix.lower() in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".pdf":
        try:
            import pypdf  # type: ignore

            reader = pypdf.PdfReader(str(path))
            return "\n".join((page.extract_text() or "") for page in reader.pages[:25])
        except ImportError as exc:
            raise RuntimeError("Install 'pypdf' (`pip install pypdf`) to extract directly from PDF datasheets.") from exc
    return path.read_text(encoding="utf-8", errors="ignore")


def extract_sections(raw_text: str, window_lines: int = 25) -> Dict[str, List[str]]:
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    extracted: Dict[str, List[str]] = {}
    for key, pat in SECTION_PATTERNS.items():
        for idx, line in enumerate(lines):
            if pat.search(line):
                extracted[key] = lines[idx : idx + window_lines]
                break
    return extracted


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract critical sections from IC Datasheet & register in Grounding Oracle")
    parser.add_argument("--input", required=True, help="Path to PDF or TXT datasheet")
    parser.add_argument("--mpn", required=True, help="Manufacturer Part Number (e.g. TPS54302DDCR)")
    args = parser.parse_args()

    src = Path(args.input)
    if not src.exists():
        print(json.dumps({"status": "error", "message": f"File not found: {src}"}))
        return 1

    text = read_datasheet_text(src)
    sections = extract_sections(text)

    out_md = ROOT_DIR / "hardware" / "datasheets" / f"{args.mpn.upper()}_extracted.md"
    md_lines = [f"# Datasheet Summary: `{args.mpn.upper()}`", "", f"- **Source File**: `{src.name}`", ""]
    for sec_name, content_lines in sections.items():
        md_lines.append(f"## {sec_name.replace('_', ' ').title()}")
        for cl in content_lines:
            md_lines.append(f"- {cl}")
        md_lines.append("")

    out_md.write_text("\n".join(md_lines), encoding="utf-8")

    cache = DualLayerCache()
    cache.add_verified_identifier(args.mpn.upper(), source=src.name, category="verified_mpn")

    print(
        json.dumps(
            {
                "status": "ok",
                "mpn_registered": args.mpn.upper(),
                "sections_found": list(sections.keys()),
                "markdown_output": str(out_md),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
