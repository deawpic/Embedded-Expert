---
name: firmware-audit-tokenlean
description: >-
  Firmware binary/ELF footprint auditing (<80% RAM/Flash gate, credential/secret leak scan,
  OTA & Secure Boot readiness) combined with strict token-lean execution rules.
  Adapted from C:\ai_skills (firmware-analyst + tokenleak).
metadata:
  adapted_from:
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\firmware-analyst"
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\tokenleak"
---

# Firmware Footprint, Security Audit & Token-Lean Execution (`firmware-audit-tokenlean`)

> **Provenance**: Adapted from `C:\ai_skills` (`firmware-analyst` defensive binary hygiene + `tokenleak` context-efficiency discipline), integrated with HarnessMaster's Strict Zero-Test & Log Suppression Gate.

Activate this skill during Phase 3/4 build audits, pre-release firmware reviews, or whenever build/compiler/serial logs threaten to bloat the context window.

## 1. Pre-Release Firmware Footprint & Security Gate

1. **RAM & Flash `< 80%` Budget Gate**:
   - Inspect PlatformIO linker summary (`RAM: [==== ] xx.x%`, `Flash: [====== ] xx.x%`).
   - If RAM or Flash exceeds **80.0%**, halt release and optimize: move constant tables/strings to `constexpr` / `PROGMEM`, inspect largest symbols with `arm-none-eabi-nm --size-sort -S -r firmware.elf | head -n 20`, and prune heavy `printf` float formatters if unused.
2. **Zero Hardcoded Credentials & Defensive Hardening (from `firmware-analyst`)**:
   - Scan source and build artifacts to ensure zero hardcoded Wi-Fi SSIDs/passwords, MQTT tokens, AWS/TLS private keys (`BEGIN RSA PRIVATE KEY`), or backdoor serial commands exist in tracked files; load provisioning secrets from encrypted NVS / Secure Element (`ATECC608B`) or git-ignored `.env` headers.
   - Replace unsafe C string functions (`strcpy`, `sprintf`, `gets`) with bounded `snprintf(buf, sizeof(buf), ...)` and length-checked `memcpy`.
   - Recommend **Flash Encryption + Secure Boot v2** and disabling exposed JTAG/UART bootloaders via eFuse/Option-Bytes (`RDP Level 1`) before commercial field deployment.

## 2. Token-Lean Command & Context Rules (from `tokenleak`)

1. **Locate, Then Read**: Search symbol/pin locations first; read only targeted line ranges instead of dumping 2,000-line HAL headers into context.
2. **Compute, Don't Dump**: Parse large `.map` files, CSV BOMs, or logic analyzer CSV exports via a concise Python script (`scripts/`) that prints only the summary JSON/table.
3. **Bound Every Build & Test Command**:
   - Redirect verbose compiler logs to a temp file and inspect only the last 25 lines or `error:` lines.
   - Follow **Strict Zero-Test by Default**: never write or execute unit tests unless explicitly requested (`"write test"`, `"unit test"`, `"run tests"`), cap auto-fix retries at **2 attempts**, and suppress tracebacks (`pytest <path> -q --tb=short --maxfail=1`).
