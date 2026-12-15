---
name: industrial-state-machine
description: >-
  Five-stage gated industrial control and embedded finite state machine (FSM) methodology.
  Adapted from C:\ai_skills (plc-program-design) for ESP32/STM32 industrial controllers:
  action & interlock matrix, IO point list (>=20% spare, hardwired E-Stop), single-writer
  output discipline, non-blocking C/C++ FSM with timeout fault codes, and 4-gate verification.
metadata:
  adapted_from: "C:\\ai_skills\\antigravity-awesome-skills\\skills\\plc-program-design"
---

# Industrial Control & Non-Blocking State Machine Design (`industrial-state-machine`)

> **Provenance**: Adapted and upgraded from `C:\ai_skills` (`plc-program-design`) to bring industrial PLC five-gate acceptance discipline to ESP32 / STM32 industrial embedded controllers.

Activate this skill when designing multi-actuator control systems, relay sequencers, pump/valve controllers, HVAC/PID loops, RS485 IO stations, or safety-interlocked state machines.

## 1. Five Gated Engineering Stages

| Stage | Deliverable | Mandatory Pass Gate |
| :--- | :--- | :--- |
| **1. Action & Interlock Matrix** | GFM Table mapping `Actuator`, `Trigger Sensor`, `Pre-Condition`, `Safety Interlock`, `Max Timeout`, `Fault Path` | Every row binds to real pins in `hardware/pinout.yaml`; unconfirmed requirements are marked `TBD` (never guessed!) |
| **2. IO Point & Spare Plan** | Synchronized `hardware/pinout.yaml` + `sync_pinout.py` | Zero pin conflicts, isolated 24V field I/O, **$\ge 20\%$ spare GPIOs** where package permits, **Safety E-Stop excluded from software-only control** |
| **3. Single-Writer Module Split** | `bsp/` + `drivers/` + `app_fsm` interface | **Every physical output pin is written in exactly ONE function** at the end of the scan cycle (prevents double-coil / glitch hazards) |
| **4. Non-Blocking C++ FSM** | Explicit `enum class State`, entry/exit hooks, `millis()` timeout guards, hexadecimal fault codes (`0x8001`) | Zero `delay()`, safe power-on initial output levels before `pinMode(..., OUTPUT)` |
| **5. Four-Gate Verification** | Compile $\rightarrow$ Pinout Contract Readback $\rightarrow$ Sim/Wokwi Normal+Fault Cases $\rightarrow$ HIL Check | Every fault timeout transition verified; unexecuted physical gates reported transparently as `UNVERIFIED_NO_HW` |

## 2. Critical Industrial Safety Rule (Hardwired E-Stop)

> [!CAUTION]
> **Safety Functions Belong in Hardware**: Emergency Stop (`E-Stop`), light curtains, over-pressure cutouts, and Safe Torque Off (`STO`) MUST cut actuator power directly through hardwired safety relays or contactors. Never rely on MCU firmware or GPIO interrupts as the primary safety cutoff! The MCU may only read an isolated auxiliary contact to enter `STATE_FAULT_ESTOP`.
