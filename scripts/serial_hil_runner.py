#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hardware-in-the-Loop (HIL) Serial Capture & Crash Signature Triage Runner
- Flashes board optionally via PlatformIO (`pio run -t upload`)
- Captures bounded serial output (Token-Lean: max lines & timeout bounded!)
- Automatically diagnoses hardware/firmware crash signatures:
  * ESP32 Guru Meditation Error / LoadProhibited / InstrFetchProhibited
  * ESP32 Brownout detector was triggered (Power rail droop / decoupling shortage)
  * Task Watchdog / Interrupt Watchdog timeout (Blocking loop or ISR starvation)
  * STM32 HardFault / BusFault / Stack Overflow
"""

import argparse
import json
import re
import subprocess
import sys
import time
from typing import Any, Dict, List

CRASH_SIGNATURES = [
    (
        "ESP32_BROWNOUT",
        re.compile(r"Brownout detector was triggered", re.IGNORECASE),
        "Power Supply Droop! Check 3.3V regulator peak current margin (>=40%, >500mA for Wi-Fi TX), add 22uF-47uF bulk cap near 3V3/GND, and inspect USB cable resistance.",
    ),
    (
        "ESP32_GURU_MEDITATION",
        re.compile(r"Guru Meditation Error:\s*Core\s*\d+\s*panic'ed\s*\(([^)]+)\)", re.IGNORECASE),
        "CPU Exception on ESP32! Decode PC/Backtrace with `pio device monitor -f esp32_exception_decoder`. Check null pointers, ISR missing IRAM_ATTR, or stack overflow.",
    ),
    (
        "WATCHDOG_TIMEOUT",
        re.compile(r"(?:Task watchdog got triggered|Interrupt wdt timeout|IWDG_RESET)", re.IGNORECASE),
        "Watchdog Reset! Remove blocking while-loops / delay(), yield in FreeRTOS tasks, or shorten critical sections.",
    ),
    (
        "STM32_HARDFAULT",
        re.compile(r"(?:HardFault_Handler|CFSR=|UsageFault|BusFault)", re.IGNORECASE),
        "ARM Cortex-M HardFault! Inspect CFSR, HFSR, and BFAR/MMFAR registers; check 32-byte DMA alignment and stack watermark.",
    ),
]


def analyze_serial_lines(lines: List[str]) -> Dict[str, Any]:
    findings = []
    joined = "\n".join(lines)
    for code, pat, advice in CRASH_SIGNATURES:
        m = pat.search(joined)
        if m:
            findings.append({"signature": code, "matched": m.group(0), "remediation": advice})
    return {
        "healthy": len(findings) == 0,
        "crash_count": len(findings),
        "findings": findings,
        "captured_lines_count": len(lines),
        "tail_preview": lines[-25:],
    }


def capture_serial(port: str, baud: int, duration_sec: float, max_lines: int) -> List[str]:
    try:
        import serial  # type: ignore
    except ImportError as exc:
        raise RuntimeError("PySerial not installed (`pip install pyserial`).") from exc

    captured: List[str] = []
    deadline = time.time() + duration_sec
    with serial.Serial(port=port, baudrate=baud, timeout=0.25) as ser:
        while time.time() < deadline and len(captured) < max_lines:
            raw = ser.readline()
            if raw:
                captured.append(raw.decode("utf-8", errors="replace").rstrip())
    return captured


def main() -> int:
    parser = argparse.ArgumentParser(description="Bounded HIL Serial Log Capture & Crash Analyzer")
    parser.add_argument("--port", help="Serial port (e.g. COM3 or /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--duration", type=float, default=5.0, help="Capture window in seconds")
    parser.add_argument("--max-lines", type=int, default=120, help="Token-lean line cap")
    parser.add_argument("--analyze-log", help="Analyze an existing captured log file offline")
    parser.add_argument("--upload-env", help="Optional PlatformIO environment to flash before capture")
    args = parser.parse_args()

    if args.upload_env:
        proc = subprocess.run(
            ["pio", "run", "-d", "firmware", "-e", args.upload_env, "-t", "upload"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(json.dumps({"status": "upload_failed", "tail": proc.stderr.splitlines()[-10:]}))
            return 1

    if args.analyze_log:
        with open(args.analyze_log, "r", encoding="utf-8", errors="replace") as fh:
            lines = [ln.rstrip() for ln in fh.readlines()[: args.max_lines]]
    elif args.port:
        lines = capture_serial(args.port, args.baud, args.duration, args.max_lines)
    else:
        print(json.dumps({"status": "error", "message": "Provide --port <COMx> or --analyze-log <file>."}))
        return 2

    report = analyze_serial_lines(lines)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["healthy"] else 1


if __name__ == "__main__":
    sys.exit(main())
