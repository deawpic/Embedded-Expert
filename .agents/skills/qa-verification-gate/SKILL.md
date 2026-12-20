---
name: qa-verification-gate
description: >-
  Embedded Hardware-Software Co-Verification and QA Gatekeeper skill enforcing the 5-step
  verification gate, honest Passed/Failed/Did-Not-Run reporting, pinout/protocol contract
  compatibility auditing, adversarial static checks, and token-optimized opt-in test controls.
metadata:
  adapted_from:
    - "C:\\Ai_code\\TeamAgents\\.agents\\skills\\qa-automation"
---

# Embedded QA Verification Gate Skill (`qa-verification-gate`)

> **Provenance**: Adapted from `C:\Ai_code\TeamAgents\.agents\skills\qa-automation`, aligned with Hardware-Software Co-Design gates (`sync_pinout.py`, `ee_calc.py`, `kicad-cli`, `ngspice`, `pio check`, `pio run`, `serial_hil_runner.py`) and clean UTF-8 report export.

Provides token-optimized verification gates, honest evidence reporting, and hardware-software contract compatibility auditing.

---

## Strict Token Optimization & Zero-Test Core Invariant

This skill strictly enforces **Zero-Test Policy by Default** to prevent context bloat and excessive token consumption.

### 1. Default Behavior: Strict Zero-Test Policy (Implementation-Only Mode)
- **DO NOT WRITE TESTS**: Do not create, edit, mock, or touch test files (`*.test.*`, `*.spec.*`, `tests/`, `firmware/test/`).
- **DO NOT EXECUTE TESTS**: Do not run test runners (`pytest`, `pio test`, `ctest`, `vitest`, etc.) autonomously.
- **DO NOT READ TEST CONTEXT**: Do not load existing test files unless a broken production import breaks compilation.
- **ONLY CODE & CONTRACT**: Focus 100% on production firmware, hardware contracts, calculations, and static gates.

### 2. Exception Trigger (Explicit Opt-In Only)
Transition into **Testing Mode** ONLY when the user prompt explicitly includes trigger words:
`"write test"`, `"unit test"`, `"test this"`, `"run tests"`, or `"generate test suite"`.

### 3. Guardrails When Testing Mode Is Activated
- **Minimal Scope**: Test ONLY the requested function/module using minimal stubs; never run full suites.
- **Log Suppression Flags**:
  - **PlatformIO**: `pio test -e <env> -f <test_filter> --without-uploading`
  - **Python**: `pytest <path> -q --tb=short --maxfail=1`
  - **C/C++ (CMake)**: `ctest -R <test_name> --output-on-failure --stop-on-failure`
- **Strict Auto-Fix Loop Limit (Max 2 Attempts)**:
  - **Iteration 1**: Read concise failure, then apply one targeted fix.
  - **Iteration 2**: Re-run once. If it still fails, **STOP IMMEDIATELY**. Revert broken test changes, report error signature (under 5 lines), and ask the user. **Never loop beyond 2 attempts.**

### 4. Lightweight Static Verification Baseline (Default Truth)
Run applicable installed static gates and stop once exit code is `0`:
- Pinout & Power Margin: `python scripts/sync_pinout.py --check`
- Firmware Static Check & Build: `pio check -d firmware --severity=high --fail-on-defect=high` and `pio run -d firmware`
- Schematic ERC / PCB DRC (when KiCad files exist): `kicad-cli sch erc --exit-code-violations` / `kicad-cli pcb drc --exit-code-violations`
- Analog/Power Sim (when `.cir` exists): `ngspice -b hardware/sim/<circuit>.cir`
- Workspace & Harness Gates: `python evals/eval_benchmarks.py` and `python -W error scripts/audit_workspace.py`

---

## 1. Core Workflows & Procedures

### Workflow 1: The 5-Step Verification Gate & Honest Reporting
Before declaring any check passed:
1. **IDENTIFY** the proving command (check installed tools and `firmware/platformio.ini` first; never silently install/download missing tools or auto-run `--fix`).
2. **RUN** the command on unchanged current inputs.
3. **READ** full output, warnings, RAM/Flash footprint, and exit code.
4. **VERIFY** output strictly matches current code/hardware state.
5. **CLAIM** only with exact citations.

Never weaken compiler flags (`-Wall -Wextra`), ERC/DRC severities, or WDT thresholds just to pass. Always distinguish:
- **Passed**: Executed in this session, exit code `0`, zero blocking violations.
- **Failed**: Executed in this session, non-zero exit code or blocking violation observed.
- **Did Not Run**: Not executed (state explicit reason, e.g., `pio` / `kicad-cli` / `ngspice` not installed, or no physical PCB attached for HIL). Never label an unrun check as passing.

### Workflow 2: Hardware-Software & Protocol Contract Compatibility
Keep distinct: documented spec, `hardware/pinout.yaml`, auto-generated `firmware/include/board_config.h`, KiCad netlist, and wire protocol (`RS485/Modbus RTU`, `CAN`, `I2C`, `SPI`, `UART`).
- Audit pin conflicts, active-level polarity flips (`ACTIVE_HIGH` vs `ACTIVE_LOW`), voltage-domain isolation, power headroom (`>= 40%`), baud/timing/endianness/CRC, and frame length bounds.
- Classify every contract change as **Backward-Compatible** or **Breaking**, flagging affected firmware modules, PCB revisions, or field devices requiring updates.

### Workflow 3: Adversarial Static Audit & Failure Triage
- Perform static adversarial checks without generating test files: zero/min/max/oversized ADC & buffer lengths, truncated/malformed serial frames, `NULL` pointers, unguarded ISR/DMA sharing, strapping hazards, and missing flyback/TVS/decoupling protection.
- Route any failure or crash to `.agents/skills/systematic-debugging/SKILL.md` for 4-phase root-cause triage before proposing a fix.

---

## 2. Standard Clean Verification Report Spec (`./output/qa_verification_report.md`)

Export formal reports as clean UTF-8 Markdown (no ASCII art/tables, no PDF export advice inside the saved file):

```markdown
# QA Verification & Co-Design Gate Report: [Project / Feature Name]

## 1. Verification Mode & Checks Executed
- **Mode**: `Lightweight Static Check (Token-Optimized)` | `Explicit Unit Test Execution`
- **Passed**:
  - `<command>` -> Exit `0` (scope: `<paths>`, notes: `<RAM/Flash % or 0 violations>`)
- **Failed**:
  - `(None / <command> -> Exit <code>, concise summary)`
- **Did Not Run / Limitations**:
  - `<tool or physical HIL/EMC check>` — not run because `<reason>`

## 2. Contract & Compatibility Matrix
| Boundary / Contract | Change / Check | Compatibility | Method | Status | Exit Code |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `pinout.yaml` vs `board_config.h` | Net & polarity sync | Compatible | `sync_pinout.py --check` | PASS | 0 |

## 3. Discovered Defects & Open Items
- (None in examined scope / `[Must fix | Should fix] file:line — concrete issue -> minimal fix`)
```
