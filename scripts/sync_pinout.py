#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hardware-Software Co-Design Contract Synchronizer & Electrical Pinout Validator
Reads `hardware/pinout.yaml` (Single Source of Truth), validates silicon errata,
strapping pins, input-only constraints, SWD reservation, voltage domain isolation,
and 40% power rail margins, then generates:
1. `firmware/include/board_config.h` (C/C++ deterministic header)
2. `hardware/schematics/netlist_contract.json` (EDA / KiCad ERC contract)
3. Optional Markdown Pin-by-Pin Wiring Guide (`--wiring-md`)
"""

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent

# Silicon Constraint Rules Database
MCU_RULES: Dict[str, Dict[str, Any]] = {
    "ESP32": {
        "forbidden_flash_pins": {"GPIO6", "GPIO7", "GPIO8", "GPIO9", "GPIO10", "GPIO11"},
        "input_only_pins": {"GPIO34", "GPIO35", "GPIO36", "GPIO37", "GPIO38", "GPIO39"},
        "strapping_pins": {
            "GPIO0": "Boot mode select (HIGH=SPI Boot, LOW=Download Boot). Avoid strong external pull-down.",
            "GPIO2": "Must be LOW or floating during download boot.",
            "GPIO12": "MTDI: Sets flash voltage (VDD_SDIO). External pull-up to 3.3V causes 1.8V flash brownout loop!",
            "GPIO15": "MTDO: Controls ROM boot log.",
        },
        "adc2_wifi_conflict_pins": {
            "GPIO0", "GPIO2", "GPIO4", "GPIO12", "GPIO13", "GPIO14", "GPIO15", "GPIO25", "GPIO26", "GPIO27",
        },
    },
    "ESP32-S3": {
        "forbidden_flash_pins": {"GPIO26", "GPIO27", "GPIO28", "GPIO29", "GPIO30", "GPIO31", "GPIO32"},
        "input_only_pins": set(),
        "strapping_pins": {
            "GPIO0": "Boot mode select. Do not hold LOW at power-up unless entering ROM bootloader.",
            "GPIO3": "JTAG signal source strapping pin. Leave floating unless JTAG fusing is configured.",
            "GPIO45": "VDD_SPI voltage selector. Do not pull HIGH externally at reset.",
            "GPIO46": "ROM boot mode / print control. Do not pull HIGH externally during boot.",
        },
        "usb_native_pins": {"GPIO19", "GPIO20"},
    },
    "STM32": {
        "swd_reserved_pins": {
            "PA13": "SWDIO debug pin! Reassigning disables ST-Link live debugging.",
            "PA14": "SWCLK debug pin! Reassigning disables ST-Link live debugging.",
        },
        "jtag_remap_pins": {
            "PA15": "JTDI by default on reset; requires __HAL_AFIO_REMAP_SWJ_NOJTAG() / CubeMX SWD-only.",
            "PB3": "JTDO by default on reset; disable JTAG to use as GPIO.",
            "PB4": "NJTRST by default on reset; disable JTAG to use as GPIO.",
        },
    },
}


def _fallback_parse_pinout_yaml(text: str) -> Dict[str, Any]:
    """Zero-dependency parser for the structured pinout.yaml schema when PyYAML is absent."""
    data: Dict[str, Any] = {"project": {}, "power_rails": [], "pins": []}
    section = None
    current_item: Dict[str, Any] = {}

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0 and stripped.endswith(":"):
            section = stripped[:-1]
            current_item = {}
            continue

        if section == "project" and ":" in stripped:
            k, v = stripped.split(":", 1)
            val = v.strip().strip('"').strip("'")
            try:
                data["project"][k.strip()] = float(val) if "." in val and val.replace(".", "", 1).isdigit() else val
            except ValueError:
                data["project"][k.strip()] = val

        elif section in ("power_rails", "pins"):
            if stripped.startswith("- "):
                current_item = {}
                data[section].append(current_item)
                stripped = stripped[2:].strip()
            if ":" in stripped:
                k, v = stripped.split(":", 1)
                val = v.strip().strip('"').strip("'")
                if re.match(r"^-?\d+\.\d+$", val):
                    parsed_val: Any = float(val)
                elif re.match(r"^-?\d+$", val):
                    parsed_val = int(val)
                else:
                    parsed_val = val
                current_item[k.strip()] = parsed_val

    return data


def load_pinout_yaml(path: Path) -> Dict[str, Any]:
    raw_text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(raw_text)
        if isinstance(loaded, dict):
            return loaded
    except ImportError:
        pass
    return _fallback_parse_pinout_yaml(raw_text)


def detect_mcu_family(mcu_name: str) -> str:
    upper = mcu_name.upper()
    if "ESP32-S3" in upper or "ESP32S3" in upper:
        return "ESP32-S3"
    if "ESP32" in upper:
        return "ESP32"
    if "STM32" in upper:
        return "STM32"
    return "GENERIC"


def parse_voltage_value(domain_str: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*V", str(domain_str), flags=re.IGNORECASE)
    return float(m.group(1)) if m else 3.3


def validate_pinout(spec: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Returns (errors, warnings) after checking electrical & silicon rules."""
    errors: List[str] = []
    warnings: List[str] = []

    project = spec.get("project", {})
    mcu_name = str(project.get("mcu", "UNKNOWN"))
    sys_v = float(project.get("system_voltage", 3.3))
    family = detect_mcu_family(mcu_name)
    rules = MCU_RULES.get(family, {})

    # 1. Validate Power Rails (>= 40% current margin rule)
    for rail in spec.get("power_rails", []):
        rname = rail.get("name", "RAIL")
        max_i = float(rail.get("max_current_a", 0.0))
        est_i = float(rail.get("estimated_load_a", 0.0))
        if max_i > 0 and est_i > 0:
            margin_ratio = (max_i - est_i) / est_i
            if est_i > max_i:
                errors.append(
                    f"[POWER OVERLOAD] Rail '{rname}' estimated load ({est_i}A) exceeds regulator max ({max_i}A)!"
                )
            elif margin_ratio < 0.40:
                warnings.append(
                    f"[POWER MARGIN < 40%] Rail '{rname}' has {margin_ratio * 100:.1f}% margin "
                    f"(load={est_i}A, max={max_i}A). Recommend >= 40% headroom."
                )

    # 2. Validate Pins
    seen_pins: Dict[str, str] = {}
    seen_nets: set[str] = set()

    for pin_entry in spec.get("pins", []):
        net = str(pin_entry.get("net_name", "")).strip()
        pin = str(pin_entry.get("mcu_pin", "")).strip().upper()
        direction = str(pin_entry.get("direction", "INPUT")).strip().upper()
        v_domain_str = str(pin_entry.get("voltage_domain", f"{sys_v}V"))
        isolation = str(pin_entry.get("isolation", pin_entry.get("level_shifter", ""))).strip()
        peripheral = str(pin_entry.get("peripheral", "")).upper()

        if not net or not pin:
            errors.append(f"[SCHEMA ERROR] Pin entry missing net_name or mcu_pin: {pin_entry}")
            continue

        if net in seen_nets:
            errors.append(f"[DUPLICATE NET] Net '{net}' declared more than once.")
        seen_nets.add(net)

        if pin in seen_pins:
            errors.append(f"[PIN CONFLICT] MCU pin '{pin}' assigned to both '{seen_pins[pin]}' and '{net}'!")
        seen_pins[pin] = net

        # Voltage Domain Isolation Gate
        sig_v = parse_voltage_value(v_domain_str)
        if sig_v > (sys_v + 0.3) and not isolation:
            errors.append(
                f"[VOLTAGE ISOLATION VIOLATION] Net '{net}' on '{pin}' operates at {sig_v}V "
                f"(MCU is {sys_v}V) without an 'isolation' or 'level_shifter' circuit specified!"
            )

        # Silicon Errata & Strapping Gates
        if pin in rules.get("forbidden_flash_pins", set()):
            errors.append(
                f"[SILICON FORBIDDEN PIN] '{pin}' ('{net}') is reserved for internal SPI Flash/PSRAM on {family}!"
            )

        if pin in rules.get("input_only_pins", set()) and direction in ("OUTPUT", "OUTPUT_OD", "BIDIRECTIONAL"):
            errors.append(
                f"[INPUT-ONLY VIOLATION] '{pin}' ('{net}') on {family} is INPUT-ONLY and have no internal pull-up/output driver!"
            )

        if pin in rules.get("strapping_pins", {}):
            warnings.append(f"[STRAPPING PIN] '{pin}' ('{net}'): {rules['strapping_pins'][pin]}")

        if pin in rules.get("adc2_wifi_conflict_pins", set()) and "ADC" in peripheral:
            errors.append(
                f"[SILICON ERRATA] '{pin}' ('{net}') uses ADC2 on ESP32, which fails when Wi-Fi is active! Move to ADC1 (GPIO32-39)."
            )

        if pin in rules.get("swd_reserved_pins", {}):
            errors.append(f"[SWD DEBUG LOCK] '{pin}' ('{net}'): {rules['swd_reserved_pins'][pin]}")

        if pin in rules.get("jtag_remap_pins", {}):
            warnings.append(f"[JTAG REMAP] '{pin}' ('{net}'): {rules['jtag_remap_pins'][pin]}")

    return errors, warnings


def extract_numeric_gpio(pin_str: str) -> str:
    """Converts 'GPIO17' -> '17' for ESP32/Arduino, or keeps 'PA5' for STM32."""
    m = re.match(r"^GPIO(\d+)$", pin_str.strip().upper())
    if m:
        return m.group(1)
    m_d = re.match(r"^D(\d+)$", pin_str.strip().upper())
    if m_d:
        return m_d.group(1)
    return pin_str.strip().upper()


def generate_board_config_header(spec: Dict[str, Any]) -> str:
    project = spec.get("project", {})
    proj_name = project.get("name", "Embedded_Project")
    mcu = project.get("mcu", "UNKNOWN_MCU")
    sys_v = project.get("system_voltage", 3.3)

    lines = [
        "/**",
        " * @file board_config.h",
        " * @brief AUTO-GENERATED Hardware-Software Co-Design Pinout Contract.",
        " * @warning DO NOT EDIT THIS FILE MANUALLY! Modify `hardware/pinout.yaml`",
        " *          and run `python scripts/sync_pinout.py` instead.",
        " */",
        "#pragma once",
        "",
        "#include <stdint.h>",
        "",
        f'#define BOARD_PROJECT_NAME      "{proj_name}"',
        f'#define BOARD_TARGET_MCU        "{mcu}"',
        f"#define BOARD_SYSTEM_VOLTAGE_MV ({int(float(sys_v) * 1000)}U)",
        "",
        "/* === Pin Definitions & Active Logic Polarity === */",
    ]

    for p in spec.get("pins", []):
        net = str(p["net_name"]).upper()
        raw_pin = str(p["mcu_pin"]).upper()
        num_pin = extract_numeric_gpio(raw_pin)
        active = str(p.get("active_logic", "HIGH")).upper()
        init_st = str(p.get("initial_state", "LOW")).upper()
        direction = str(p.get("direction", "INPUT")).upper()
        periph = str(p.get("peripheral", "GPIO"))
        notes = str(p.get("notes", ""))

        active_val = "1" if active == "HIGH" else "0"
        inactive_val = "0" if active == "HIGH" else "1"
        init_val = "1" if init_st == "HIGH" else "0"

        lines.append(f"/* {net}: {raw_pin} ({direction}, {periph}) - {notes} */")
        lines.append(f"#define PIN_{net}                 ({num_pin})")
        lines.append(f'#define PIN_{net}_RAW_NAME        "{raw_pin}"')
        lines.append(f"#define PIN_{net}_ACTIVE_LEVEL    ({active_val})")
        lines.append(f"#define PIN_{net}_INACTIVE_LEVEL  ({inactive_val})")
        lines.append(f"#define PIN_{net}_INIT_LEVEL      ({init_val})")
        lines.append("")

    return "\n".join(lines) + "\n"


def generate_wiring_markdown_table(spec: Dict[str, Any]) -> str:
    rows = [
        "| Net Name | MCU Pin | Direction | Voltage Domain | Active Logic | External Protection / Wiring Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for p in spec.get("pins", []):
        iso = p.get("isolation", "")
        note = p.get("notes", "")
        combined_note = f"**{iso}**; {note}" if iso else note
        rows.append(
            f"| `{p.get('net_name')}` | `{p.get('mcu_pin')}` | `{p.get('direction')}` | "
            f"`{p.get('voltage_domain', '3.3V')}` | `{p.get('active_logic', 'HIGH')}` | {combined_note} |"
        )
    return "\n".join(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate hardware/pinout.yaml and generate board_config.h")
    parser.add_argument(
        "--pinout",
        default=str(ROOT_DIR / "hardware" / "pinout.yaml"),
        help="Path to pinout.yaml",
    )
    parser.add_argument(
        "--header-out",
        default=str(ROOT_DIR / "firmware" / "include" / "board_config.h"),
        help="Output path for generated C/C++ header",
    )
    parser.add_argument(
        "--netlist-out",
        default=str(ROOT_DIR / "hardware" / "schematics" / "netlist_contract.json"),
        help="Output path for JSON netlist contract",
    )
    parser.add_argument("--check", action="store_true", help="Validation-only mode (do not write files)")
    parser.add_argument("--wiring-md", action="store_true", help="Print Markdown pin-by-pin wiring table")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON summary")
    args = parser.parse_args()

    pinout_path = Path(args.pinout)
    if not pinout_path.exists():
        print(json.dumps({"status": "error", "message": f"Pinout file not found: {pinout_path}"}))
        return 2

    spec = load_pinout_yaml(pinout_path)
    errors, warnings = validate_pinout(spec)

    if not errors and not args.check:
        header_path = Path(args.header_out)
        header_path.parent.mkdir(parents=True, exist_ok=True)
        header_path.write_text(generate_board_config_header(spec), encoding="utf-8")

        netlist_path = Path(args.netlist_out)
        netlist_path.parent.mkdir(parents=True, exist_ok=True)
        netlist_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    result = {
        "status": "passed" if not errors else "failed",
        "project": spec.get("project", {}).get("name", "Unknown"),
        "mcu": spec.get("project", {}).get("mcu", "Unknown"),
        "pin_count": len(spec.get("pins", [])),
        "rail_count": len(spec.get("power_rails", [])),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "generated_header": None if (errors or args.check) else str(args.header_out),
    }

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"[sync_pinout] Project: {result['project']} ({result['mcu']}) -> {result['status'].upper()}")
        for w in warnings:
            print(f"  WARN: {w}")
        for e in errors:
            print(f"  ERROR: {e}")
        if result["generated_header"]:
            print(f"  Generated: {result['generated_header']}")
        if args.wiring_md:
            print("\n" + generate_wiring_markdown_table(spec))

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
