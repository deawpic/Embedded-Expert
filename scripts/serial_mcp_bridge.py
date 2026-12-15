#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lightweight Model Context Protocol (MCP) JSON-RPC 2.0 Stdio Bridge for Serial HIL
Exposes safe, token-bounded tools to MCP clients (`.mcp.json`):
- `list_serial_ports`: Lists connected COM / tty ports
- `read_serial_bounded`: Reads up to N lines within timeout and runs crash triage
"""

import argparse
import json
import sys
from typing import Any, Dict

from serial_hil_runner import analyze_serial_lines, capture_serial


TOOLS_MANIFEST = [
    {
        "name": "list_serial_ports",
        "description": "List available hardware UART/USB-CDC serial ports (COMx / ttyUSBx).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "read_serial_bounded",
        "description": "Capture bounded serial log lines from target MCU and detect Guru Meditation / HardFault / Brownout.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "port": {"type": "string", "description": "Serial port name e.g. COM4 or /dev/ttyUSB0"},
                "baud": {"type": "integer", "default": 115200},
                "duration_sec": {"type": "number", "default": 3.0},
                "max_lines": {"type": "integer", "default": 80},
            },
            "required": ["port"],
        },
    },
]


def list_ports() -> Any:
    try:
        from serial.tools import list_ports as lp  # type: ignore

        return [{"device": p.device, "description": p.description, "hwid": p.hwid} for p in lp.comports()]
    except ImportError:
        return {"warning": "pyserial not installed; run `pip install pyserial`."}


def handle_rpc(req: Dict[str, Any], default_baud: int) -> Dict[str, Any]:
    method = req.get("method", "")
    req_id = req.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "embedded-serial-hil-mcp", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_MANIFEST}}
    if method == "tools/call":
        params = req.get("params", {})
        tname = params.get("name")
        targs = params.get("arguments", {})
        try:
            if tname == "list_serial_ports":
                payload = list_ports()
            elif tname == "read_serial_bounded":
                lines = capture_serial(
                    port=targs["port"],
                    baud=int(targs.get("baud", default_baud)),
                    duration_sec=min(10.0, float(targs.get("duration_sec", 3.0))),
                    max_lines=min(200, int(targs.get("max_lines", 80))),
                )
                payload = analyze_serial_lines(lines)
            else:
                raise ValueError(f"Unknown tool: {tname}")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": f"Serial HIL Error: {exc}"}],
                },
            }

    return {"jsonrpc": "2.0", "id": req_id, "result": {}}


def main() -> int:
    parser = argparse.ArgumentParser(description="Serial HIL MCP Stdio Server")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--self-check", action="store_true", help="Print MCP manifest JSON and exit")
    args = parser.parse_args()

    if args.self_check:
        print(json.dumps({"server": "embedded-serial-hil-mcp", "tools": [t["name"] for t in TOOLS_MANIFEST]}))
        return 0

    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            req = json.loads(stripped)
            if "id" in req:
                resp = handle_rpc(req, args.baud)
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except json.JSONDecodeError:
            continue
    return 0


if __name__ == "__main__":
    sys.exit(main())
