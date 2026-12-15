# Workflow 01: Concept to Hardware-Software Specification (`01-concept-to-spec`)

## Objective
Translate user hardware/embedded requirements into a physics-verified Power Budget and a validated `hardware/pinout.yaml` contract before touching schematics or C/C++ code.

```mermaid
flowchart LR
    Step_Req["<b>1. Clarify System Spec</b><br/>(Supply V, Loads, MCU, Bus)"] --> Step_Pwr["<b>2. Power & Thermal Calc</b><br/>(scripts/ee_calc.py power)"]
    Step_Pwr --> Step_Yaml["<b>3. Author pinout.yaml</b><br/>(Single Source of Truth)"]
    Step_Yaml --> Step_Sync["<b>4. Run sync_pinout.py</b><br/>(Exit Code 0 Gate)"]
```

## Execution Checklist & Exit Gate

| Step | Action | Verification Gate |
| :--- | :--- | :--- |
| **1. Safety Triage** | Scan requirements against `HardwareRedFlagInterceptor` (AC mains isolation, hardwired E-Stop, LiPo protection, 5V/24V isolation). | Zero unmitigated electrical hazards |
| **2. Power Budget** | Sum worst-case peak currents (e.g., ESP32 Wi-Fi TX `500mA` + relays + sensors) and run `python scripts/ee_calc.py power ...`. | Regulator headroom **$\ge 40\%$** and $T_j \le T_{j(\max)} - 15^\circ\text{C}$ |
| **3. Silicon Errata Check** | Inspect `memory/silicon_errata.md` for strapping pins, ADC2+Wi-Fi conflicts, input-only pins, and SWD (`PA13/PA14`). | Zero forbidden pin assignments |
| **4. Contract Generation** | Update `hardware/pinout.yaml` and execute `python scripts/sync_pinout.py --wiring-md`. | `sync_pinout.py` exits with Code `0` and updates `firmware/include/board_config.h` |
