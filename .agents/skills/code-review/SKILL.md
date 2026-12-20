---
name: code-review
description: >-
  Evidence-backed cross-boundary Hardware-Software and Embedded Firmware code review using
  agreement auditing, a 5-element refutation gate, a 5-axis embedded priority checklist,
  actionable findings, and technical review-reception rules.
metadata:
  adapted_from:
    - "C:\\Ai_code\\TeamAgents\\.agents\\skills\\code-review"
---

# Cross-Boundary Embedded Code Review Skill (`code-review`)

> **Provenance**: Adapted from `C:\Ai_code\TeamAgents\.agents\skills\code-review`, specialized for Hardware-Software Co-Design boundaries (`pinout.yaml` vs `board_config.h`, ISR vs RTOS tasks, DMA vs CPU cache, fieldbus framing, and power/thermal safety).

Reviews diffs, drivers, and hardware-software contracts for concrete, high-impact defects—not style nitpicks. Most critical embedded failures live in **disagreements across boundaries**, not inside a single line.

---

## 1. Core Discipline: Review Agreements Across Boundaries

Map the flow across semantic and physical boundaries before judging individual lines:
- `hardware/pinout.yaml` vs `firmware/include/board_config.h` vs KiCad schematic/netlist
- ISR producer vs FreeRTOS task / `main()` consumer
- DMA peripheral writer/reader vs CPU cache and buffer alignment/lifetime
- Bus TX / `DE/RE` direction control vs RX shift-register timing & framing
- Power rail capability (`power_rails` margin & thermal dissipation) vs worst-case firmware peak load

Force two explicit probes on every non-trivial review:
1. **Authority Reconciliation**: Follow a configuration, pin, or payload value through validation, normalization, or contract generation. Check whether downstream code still reads hardcoded GPIOs, raw polarity assumptions, or unvalidated wire bytes instead of `board_config.h` macros and parsed/clamped structs.
2. **Identity & Correlation**: Trace how an async DMA buffer, ISR flag, FreeRTOS queue message, or Modbus/CAN transaction maps back to its originating channel/frame. Check whether indices, sequence IDs, and buffer ownership stay unique, valid, and race-free under overlap, wrap-around, reordering, timeout, and bus reset.

---

## 2. The 5-Element Refutation Gate

Before reporting any candidate as a finding, verify all 5 elements:
1. **Supported obligation**: What must hold, backed by `hardware/pinout.yaml`, datasheet/errata, C/C++ semantics, RTOS rules, or producer/consumer contract.
2. **Feasible execution**: Reachable inputs, hardware state, ISR timing, or voltage/load conditions permitted by the real system.
3. **Concrete contradiction**: Exact place where the obligation breaks.
4. **Observable consequence**: Pin damage, brownout/reset, bus hang, memory corruption, wrong actuator output, security leak, or silent data loss.
5. **Examined counterargument**: Strongest mechanism that would prevent it. *Note:* `"Usually works"`, `"timing usually fits"`, or a retry that usually recovers is **absorption**, not prevention; it describes a race, not a refutation.

Outcome rules: **Keep** (all 5 pass) · **Drop** (defeated by evidence) · **Unresolved** (missing datasheet or hardware contract; list separately). Zero supported findings is a valid result—there is no findings quota.

---

## 3. Five-Axis Embedded Priority Checklist

Walk axes in priority order (skip style policing—leave formatting to linters/clang-format):
1. **Correctness & Electrical/RTOS Safety** *(blocker)*: Voltage-domain isolation (`5V/12V/24V` vs `3.3V`), flyback/TVS/decoupling assumptions, blocking `delay()`, runtime heap (`malloc`/`new`/Arduino `String`) in loops, missing `IRAM_ATTR` on ESP32 ISRs, Cortex-M7 `32-byte` DMA cache coherency / `DTCM` placement, unguarded multi-byte `volatile` shared state, missing WDT/I2C 9-clock recovery, signed/unsigned or integer-width assumptions (`AVR` 16-bit `int` vs `ARM/ESP32` 32-bit `int`).
2. **Security & Hardening** *(blocker)*: Hardcoded Wi-Fi/MQTT/TLS credentials or private keys, unbounded C string/buffer calls (`strcpy`, `sprintf`, `gets`, unchecked `memcpy`), missing frame-length/CRC validation on RS485/CAN/UART inputs, unauthenticated OTA/debug commands, secrets printed in serial logs.
3. **Contract & Readability**: `pinout.yaml` and `board_config.h` synchronization, `ACTIVE_LOW`/`ACTIVE_HIGH` macro consistency, clean BSP / Driver / Middleware / App layering, named register/timing constants (flag only what obscures intent or breaks a contract).
4. **Performance & Footprint**: RAM and Flash `< 80%` headroom, `constexpr`/`.rodata` vs SRAM bloat, DMA/interrupt I/O vs busy-wait polling, unnecessary heavy `printf` float formatters or repeated work in tight ISRs (no data-free `"might be slow"` speculation).
5. **Verification & Coverage** *(respects Zero-Test by Default)*:
   - Default Mode: verify `sync_pinout.py --check`, `pio check`, `pio run`, and `kicad-cli` (when applicable) pass with exit code `0`. Do **not** demand or generate unit tests unless Testing Mode is opted in.
   - Testing Mode (Opt-In): verify critical boundary paths have focused test coverage.

---

## 4. Actionable Finding Format & Honest Scope Reporting

Emit every finding in fixed, scannable format (cite **both** participants for cross-boundary defects):

```text
[Must fix | Should fix][Axis] file:line (and peer file:line) — concrete problem -> minimal fix
```

- Triage: `Must fix` (Correctness / Electrical Safety / Security defects) vs `Should fix` (Contract / Readability / Performance / Coverage).
- Report `"No supported findings in examined scope"`—never claim code or hardware is `"bug-free"` or `"100% EMC/hardware safe"`.
- Explicitly list unexamined areas, missing datasheets, and physical-lab verification limits (static code review cannot prove analog stability, thermal soak, or EMC compliance).

---

## 5. Code Review Reception Rules (for Implementers)

When receiving review feedback:
1. **No performative agreement**: Never reply `"You're absolutely right!"` or filler thanks.
2. **Verify before implementing**: Check each item against actual code, `hardware/pinout.yaml`, datasheets, and YAGNI.
3. **Clarify unclear items first**: Stop and ask before implementing ambiguous or conflicting batches.
4. **Push back with evidence**: If a suggestion conflicts with silicon errata, electrical physics, or project scope, state the technical reason with citations.
5. **Fix cleanly**: Apply blocking issues first, one targeted change at a time, and re-verify deterministically (exit code `0`).
