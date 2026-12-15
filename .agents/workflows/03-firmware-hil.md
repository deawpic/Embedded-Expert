# Workflow 03: Layered Firmware, Co-Simulation & HIL Verification (`03-firmware-hil`)

## Objective
Implement production non-blocking firmware aligned with `board_config.h`, pass static analysis and memory budget gates, co-simulate, and verify on physical hardware.

```mermaid
flowchart LR
    Step_Code["<b>1. Layered C/C++ Firmware</b><br/>(BSP -> Drivers -> App)"] --> Step_Check["<b>2. Static & Size Gate</b><br/>(pio check & pio run)"]
    Step_Check --> Step_Sim["<b>3. MCU Co-Simulation</b><br/>(Wokwi / Renode)"]
    Step_Sim --> Step_HIL["<b>4. Physical HIL & Memory</b><br/>(serial_hil_runner.py)"]
```

## Execution Checklist & Exit Gate

| Step | Action | Verification Gate |
| :--- | :--- | :--- |
| **1. Firmware Implementation** | Write layered code (`bsp/`, `drivers/`, `middleware/`, `main.cpp`) consuming `board_config.h`. Zero `delay()`, zero heap allocation in loops, WDT enabled. | Matches `embedded-c-cpp-pro` & `industrial-state-machine` rules |
| **2. Build & Static Analysis** | Run `pio check --severity=high` and `pio run -d firmware`. | Build succeeds with `0` high-severity defects; **RAM `< 80%`** and **Flash `< 80%`** |
| **3. Digital Co-Simulation** | Validate GPIO polarity, UART/RS485 framing, and timeout fault states in Wokwi CLI / MCP or Renode. | Normal and fault-injection scenarios pass |
| **4. HIL & Post-Mortem** | Flash board (with safe probing: no USB-TTL VCC back-feeding!), run `python scripts/serial_hil_runner.py`, and log hardware discoveries to `memory/lessons_learned.md`. | Zero Watchdog resets, zero Brownouts, zero Guru Meditation / HardFault panics |
