---
name: systematic-debugging
description: >-
  Evidence-first 4-phase root-cause debugging for Embedded Hardware and Firmware (investigate
  across HW/FW boundaries, compare proven patterns, test one falsifiable hypothesis, apply single
  root-cause fix) aligned with Zero-Test and Max-2-Attempts rules.
metadata:
  adapted_from:
    - "C:\\Ai_code\\TeamAgents\\.agents\\skills\\systematic-debugging"
---

# Systematic Embedded Debugging Skill (`systematic-debugging`)

> **Provenance**: Adapted from `C:\Ai_code\TeamAgents\.agents\skills\systematic-debugging`, specialized for bottom-up Hardware-Software fault isolation (`Power/Clock` to `Physical Bus` to `BSP/HAL` to `ISR/DMA/RTOS` to `App FSM`).

Random fixes waste tokens, mask intermittent field failures, and can destroy hardware.

`IRON LAW: NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST`

---

## Token & Test Control Alignment

- **Default Mode (Zero-Test Policy)**: Investigate using full compiler/linker errors, bounded `scripts/serial_hil_runner.py` logs (`--max-lines 120`), `python scripts/sync_pinout.py --check`, `pio check`, `python scripts/ee_calc.py`, `git diff`, and read-only diagnostics. Do **not** create or execute unit tests unless Testing Mode is explicitly requested.
- **Testing Mode (Opt-In Only)**: When explicitly asked to write/run tests, build a minimal single-target reproduction with log-suppression flags (`pio test -e native -f <filter> --without-uploading`, `pytest <path> -q --tb=short --maxfail=1`).

---

## The Four Phases

Complete each phase before advancing to the next.

### Phase 1: Root Cause Investigation
1. **Read errors and crash logs completely**: Never skim stack traces or Guru Meditation dumps. Record exact file/line numbers, register values, reset reasons, and fault codes:
   - ESP32: `Brownout detector was triggered`, `Guru Meditation Error` (`EXCVADDR`, `PC`), `Task watchdog` (`TWDT`).
   - STM32: `HardFault_Handler` (`CFSR`, `HFSR`, `BFAR`, `MMFAR`), `IWDG` reset flags (`RCC->CSR`).
2. **Confirm exact trigger**: Capture minimal reproducible conditions (load state, Wi-Fi TX active, relay switching, bus traffic, input voltage). For intermittent faults, gather more evidence before guessing.
3. **Check recent changes**: Inspect `git diff`, `hardware/pinout.yaml`, `firmware/platformio.ini`, and toolchain/library version drift.
4. **Isolate bottom-up across HW/FW boundaries** *(always redact secrets; never connect USB-TTL `VCC` to an externally powered board)*:
   - **Layer 1 — Power / Clock / Reset**: Rail voltage, ripple/droop under peak load (`ee_calc.py power`), decoupling caps, `EN`/`NRST` pull-up, strapping pins.
   - **Layer 2 — Physical Bus / Isolation**: Level shifter / optocoupler polarity, common `GND`, `120Ω` RS485/CAN termination, I2C pull-up sizing (`ee_calc.py i2c`).
   - **Layer 3 — BSP / HAL Config**: `board_config.h` pin macros, clock trees, alternate function remapping, peripheral enables.
   - **Layer 4 — ISR / DMA / RTOS**: `IRAM_ATTR`, DMA buffer alignment/cache coherency (Cortex-M7 `32-byte`), stack high-water marks, critical sections, WDT feeding.
   - **Layer 5 — Application FSM**: Timeouts, error recovery, state transitions, frame parsing bounds.
5. **Trace data flow backward**: Follow the corrupted value, wrong pin state, or fault address upstream to its origin and fix at the source, not the symptom.

### Phase 2: Pattern Analysis
1. Locate a working driver/subcircuit in `firmware/src/` or `memory/proven_subcircuits.md`, and check `memory/silicon_errata.md`.
2. Read the working reference completely (do not skim).
3. List every difference between working and failing paths (pins, pull-ups, timing, polarity, DMA attributes, compiler flags).
4. Check hidden assumptions (e.g., `ADC2` with Wi-Fi enabled, `GPIO34–39` input-only, `PA13/PA14` SWD conflict, 3.3V vs 5V logic threshold).

### Phase 3: Single Hypothesis & Minimal Check
1. State one falsifiable hypothesis explicitly: `"X is the root cause because Y."`
2. Change **one variable at a time** with the smallest diagnostic or change possible (never alter pull-up resistors, baud rate, and DMA configuration simultaneously).
3. Verify the result before stacking any further change.
4. If uncertain, state what is unknown (e.g., missing oscilloscope waveform or rail droop measurement) and ask for targeted evidence rather than guessing.

### Phase 4: Single Root-Cause Fix, Circuit Breaker & Memory Capture
1. Implement **one** targeted fix addressing the verified root cause—no bundled refactoring or `"while I'm here"` edits.
2. Verify deterministically (`sync_pinout.py --check`, `pio check`, `pio run`, or bounded `serial_hil_runner.py` when hardware is connected).
3. **Strict Max-2-Attempt Circuit Breaker**:
   - **Attempt 1 fails**: Re-enter Phase 1 with the new evidence.
   - **Attempt 2 fails**: **STOP IMMEDIATELY.** Revert broken changes, question underlying hardware/architecture assumptions, and report the concise error signature (under 5 lines) to the user. **Never attempt Fix #3 blindly.**
4. **Capture Lesson**: Record confirmed non-obvious silicon, circuit, or firmware root causes and permanent fixes in `memory/lessons_learned.md`.

---

## Red Flags — STOP and Return to Phase 1

- `"Quick fix for now, investigate later"`
- Inserting `delay()` to hide a timing race or bus collision
- Disabling the Watchdog (`TWDT`/`IWDG`) or Brownout Detector to silence resets
- Changing hardware values and firmware timing in the same shot to see what sticks
- Catching/ignoring bus errors (`NACK`, CRC mismatch, timeout) without recovery or telemetry
- Each fix reveals a new symptom elsewhere (signals coupling, power integrity, or memory corruption)
