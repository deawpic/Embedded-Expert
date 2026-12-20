# Workflow 03: Layered Firmware, Co-Simulation & HIL Verification (`03-firmware-hil`)

## Objective
Implement production non-blocking firmware aligned with `board_config.h`, pass static analysis and memory budget gates, co-simulate, and verify on physical hardware.

```mermaid
flowchart LR
    Step_Code["<b>1. Layered C/C++ Firmware</b><br/>(BSP -> Drivers -> App)"] --> Step_Check["<b>2. Static & Size Gate</b><br/>(pio check & pio run)"]
    Step_Check --> Step_Rev["<b>3. Cross-Boundary Review</b><br/>(code-review 5-Element Gate)"]
    Step_Rev --> Step_QA["<b>4. QA Gate & Co-Sim</b><br/>(qa-verification-gate / Wokwi)"]
    Step_QA --> Step_HIL["<b>5. Physical HIL & Triage</b><br/>(serial_hil_runner + Debug)"]
```

## Execution Checklist & Exit Gate

| Step | Action | Verification Gate |
| :--- | :--- | :--- |
| **1. Firmware Implementation** | Write layered code (`bsp/`, `drivers/`, `middleware/`, `main.cpp`) consuming `board_config.h`. Zero `delay()`, zero heap allocation in loops, WDT enabled. | Matches `embedded-c-cpp-pro` & `industrial-state-machine` rules |
| **2. Build & Static Analysis** | Run `pio check --severity=high` and `pio run -d firmware`. | Build succeeds with `0` high-severity defects; **RAM `< 80%`** and **Flash `< 80%`** |
| **3. Cross-Boundary Code Review** | Run `code-review` across `pinout.yaml` / `board_config.h`, ISR/DMA, bus timing, and power-margin boundaries using the 5-element refutation gate. | `0` `Must fix` findings; report `"No supported findings in examined scope"` if clean |
| **4. QA Verification Gate & Co-Sim** | Run `qa-verification-gate` (Zero-Test Default; Opt-In only when requested), validate compatibility & boundary safety, and test GPIO polarity / framing / timeout states in Wokwi CLI / MCP or Renode. | Honest **Passed / Failed / Did Not Run** report logged with exit codes |
| **5. HIL, Root-Cause Triage & Memory** | Flash board (no USB-TTL `VCC` back-feeding!), run `python scripts/serial_hil_runner.py`, triage any failure using 4-phase `systematic-debugging` (Max 2 attempts), and log confirmed fixes to `memory/lessons_learned.md`. | Zero Watchdog resets, zero Brownouts, zero Guru Meditation / HardFault panics |
