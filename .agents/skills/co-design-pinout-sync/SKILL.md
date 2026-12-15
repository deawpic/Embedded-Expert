---
name: co-design-pinout-sync
description: >-
  Hardware-Software Co-Design Single Source of Truth synchronization. Validates GPIO strapping,
  input-only pins, SWD debug reservation, ADC2+WiFi errata, and voltage isolation in
  hardware/pinout.yaml, auto-generating firmware/include/board_config.h and wiring guides.
---

# Hardware-Software Co-Design Pinout Synchronizer (`co-design-pinout-sync`)

Activate this skill BEFORE drawing schematics or writing GPIO/BSP firmware whenever pins, peripherals, active logic levels, or power rails are defined or modified.

## 1. The Iron Contract (`hardware/pinout.yaml`)

Hardware schematics and firmware source files MUST NEVER define conflicting GPIO numbers or inverted active-high/active-low assumptions.

```mermaid
flowchart LR
    Node_Spec["<b>hardware/pinout.yaml</b><br/>(Single Source of Truth)"] --> Node_Sync["<b>scripts/sync_pinout.py</b><br/>(Strapping + Voltage Gate)"]
    Node_Sync --> Node_Header["<b>firmware/include/board_config.h</b><br/>(Auto-Generated C/C++ Macros)"]
    Node_Sync --> Node_Netlist["<b>netlist_contract.json</b><br/>(KiCad ERC & Breadboard Table)"]
```

## 2. Execution Procedure

1. **Edit `hardware/pinout.yaml`**:
   - Define `project` (`name`, `mcu`, `framework`, `system_voltage`).
   - Define `power_rails` (`nominal_v`, `max_current_a`, `estimated_load_a` enforcing $\ge 40\%$ margin).
   - Define every signal in `pins` with explicit `net_name`, `mcu_pin`, `direction`, `peripheral`, `voltage_domain`, `active_logic` (`HIGH`/`LOW`), `initial_state`, and `isolation` (mandatory whenever `voltage_domain` > `system_voltage`).
2. **Run Deterministic Synchronizer**:
   - Validate and generate outputs: `python scripts/sync_pinout.py`
   - Generate a Pin-by-Pin Breadboard / Prototype Wiring Table for the user: `python scripts/sync_pinout.py --wiring-md`
3. **Enforce Firmware Hygiene**:
   - Firmware files (`src/bsp/`, `src/drivers/`, `src/main.cpp`) MUST `#include "board_config.h"` and use `PIN_<NET_NAME>` and `PIN_<NET_NAME>_ACTIVE_LEVEL`.
   - Never hardcode magic GPIO integers (e.g., `digitalWrite(17, HIGH)`) in driver or application code, and never manually edit `firmware/include/board_config.h`.
