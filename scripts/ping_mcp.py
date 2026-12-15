#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Active Toolchain & MCP Readiness Health Check (`ping_mcp.py`)
Inspects local EDA & Embedded CLI availability (Python, PlatformIO, KiCad CLI, ngspice,
uvx/npx) and validates `.mcp.json` while respecting the <= 3 live probe cap.
"""

import json
from pathlib import Path
import shutil
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent


def main() -> int:
    mcp_path = ROOT_DIR / ".mcp.json"
    mcp_valid = False
    mcp_servers = []
    if mcp_path.exists():
        cfg = json.loads(mcp_path.read_text(encoding="utf-8"))
        mcp_servers = list(cfg.get("mcpServers", {}).keys())
        mcp_valid = True

    tools = {
        "python": sys.executable,
        "pio (PlatformIO)": shutil.which("pio"),
        "kicad-cli": shutil.which("kicad-cli"),
        "ngspice": shutil.which("ngspice"),
        "npx (Wokwi MCP)": shutil.which("npx"),
        "uvx (KiCad MCP)": shutil.which("uvx"),
    }

    report = {
        "mcp_config_valid": mcp_valid,
        "configured_mcp_servers": mcp_servers,
        "host_cli_toolchains": {k: (v if v else "NOT_IN_PATH (optional until Phase 2-4)") for k, v in tools.items()},
    }
    print(json.dumps(report, indent=2))
    return 0 if mcp_valid else 1


if __name__ == "__main__":
    sys.exit(main())
