# Workflow 01: Concept to Hardware-Software Specification (`01-concept-to-spec`)

## Objective
Translate user hardware/embedded requirements into a physics-verified Power Budget and a validated `hardware/pinout.yaml` contract before touching schematics or C/C++ code.

```mermaid
flowchart LR
    Step_Clarify["<b>1. Clarify & Scope</b><br/>(1-5 Qs + Defaults, In/Out Scope)"] --> Step_ADR["<b>2. Simplicity & MADR ADR</b><br/>(Simplest Viable MCU/Power)"]
    Step_ADR --> Step_Pwr["<b>3. Power & Thermal Calc</b><br/>(scripts/ee_calc.py power)"]
    Step_Pwr --> Step_Yaml["<b>4. Author pinout.yaml</b><br/>(Single Source of Truth)"]
    Step_Yaml --> Step_Sync["<b>5. Run sync_pinout.py</b><br/>(Exit Code 0 Gate)"]
```

## Execution Checklist & Exit Gate

| Step | Action | Verification Gate |
| :--- | :--- | :--- |
| **1. Discovery & Clarify** | Read existing repo/memory files first (never ask what the repo already answers). If voltage, loads, environment, MCU, or safety boundaries are ambiguous, ask **1–5 compact numbered questions** with bolded **Recommended** defaults and a fast-path reply (e.g., `Reply: defaults`). Separate **Observed Evidence** vs **Assumptions** and lock **In-Scope** vs **Out-of-Scope**. | Unambiguous requirements & explicit assumptions |
| **2. Safety Triage** | Scan requirements against `HardwareRedFlagInterceptor` (AC mains isolation, hardwired E-Stop, LiPo protection, 5V/24V isolation). | Zero unmitigated electrical hazards |
| **3. Simplicity-First & MADR ADR** | Start with the simplest viable MCU, power topology, and bus architecture before adding extra MCUs, RTOS complexity, or wireless links. Capture major trade-offs in a concise **MADR ADR** (`Context/Drivers`, `>= 2 Options Considered`, `Decision & Rationale`, `Consequences`, `Status`). | Simpler baseline evaluated & trade-offs documented |
| **4. Power Budget** | Sum worst-case peak currents (e.g., ESP32 Wi-Fi TX `500mA` + relays + sensors) and run `python scripts/ee_calc.py power ...`. | Regulator headroom **$\ge 40\%$** and $T_j \le T_{j(\max)} - 15^\circ\text{C}$ |
| **5. Silicon Errata Check** | Inspect `memory/silicon_errata.md` for strapping pins, ADC2+Wi-Fi conflicts, input-only pins, and SWD (`PA13/PA14`). | Zero forbidden pin assignments |
| **6. Contract Generation** | Update `hardware/pinout.yaml` and execute `python scripts/sync_pinout.py --wiring-md`. | `sync_pinout.py` exits with Code `0` and updates `firmware/include/board_config.h` |
