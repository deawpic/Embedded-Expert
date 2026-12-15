---
name: serial-protocol-hil
description: >-
  Industrial and embedded communication bus engineering, frame decoding, safe hardware probing,
  and Hardware-in-the-Loop (HIL) root-cause debugging for RS485, Modbus RTU, CAN, I2C, SPI, and UART.
  Synthesized and upgraded from C:\ai_skills (protocol-reverse-engineering, protocol-reverse,
  hardware-security, and debugger).
metadata:
  adapted_from:
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\protocol-reverse-engineering"
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\protocol-reverse"
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\hardware-security"
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\debugger"
---

# Embedded Bus Protocols & Hardware-in-the-Loop Debugging (`serial-protocol-hil`)

> **Provenance**: Synthesized from `C:\ai_skills` (`protocol-reverse-engineering`, `protocol-reverse`, `hardware-security`, and `debugger`), specialized for physical bus integrity (`RS485`, `Modbus RTU`, `CAN`, `I2C`, `SPI`, `UART`) and PySerial/Logic-Analyzer HIL triage.

Activate this skill when implementing or debugging fieldbus protocols, decoding corrupted frames, probing UART/SWD pads on real PCBs, or triaging MCU crashes via `scripts/serial_hil_runner.py`.

## 1. Bus Electrical & Protocol Reference Matrix

| Bus | Physical Layer Guardrails | Firmware & Timing Guardrails |
| :--- | :--- | :--- |
| **RS485 / Modbus RTU** | `120Ω` termination at **both physical ends** of bus only; fail-safe bias resistors (`A` pull-up, `B` pull-down) + `10kΩ` pull-up on MCU `RO`; `SM712` TVS + common `GND` reference wire! | Wait full shift-register TX completion (`TC` flag or `~2 char times`) before pulling `DE/RE` LOW; enforce `3.5 char` inter-frame silence & `CRC-16/MODBUS` (`0xA001` poly) |
| **CAN / CAN-FD** | `120Ω` split or standard termination at ends (`60Ω` differential measured powered-off); `PESD1CAN` TVS | Configure hardware acceptance filters + DMA/FIFO; monitor `TEC`/`REC` Bus-Off auto-recovery |
| **I2C (`UM10204`)** | Size external pull-ups (`2.2kΩ–4.7kΩ`) to $C_{bus}$ via `ee_calc.py i2c`; isolate high-capacitance cables (`>400pF`) with I2C buffers | Always run **9-Clock SCL Bus Hang Recovery** (`drivers::recover_i2c_bus`) at boot and on `NACK`/timeout; enforce finite transaction timeouts |
| **SPI** | Series `22Ω–33Ω` source damping resistors near `SCK`/`MOSI` for traces `>8cm`; dedicated `CS` pull-up (`10kΩ`) per slave | Use `SPI.beginTransaction()` / DMA; ensure `CS` setup/hold time around DMA transfer completion callback (not FIFO load!) |

## 2. Safe Physical Hardware Probing & HIL Workflow

1. **Zero Back-Feeding Rule (from `hardware-security`)**:
   - Power off the board first: verify `GND` continuity and measure rail voltages (`1.8V` / `3.3V` / `5.0V`) with a multimeter.
   - **NEVER connect the `VCC` pin of a USB-TTL adapter (`FTDI`/`CP2102`/`CH340`) to a board powered by an external supply!** Connect **only `GND`, `RX`, and `TX`** (with a `1kΩ` series resistor on unknown TX/RX lines during discovery).
2. **Protocol Frame Reconstruction (from `protocol-reverse`)**:
   - Capture raw hex frames + timestamps; align repeated packets to isolate Header/Magic, Slave ID, Function/Opcode, Length (endianness), Payload, and CRC16/Checksum.
   - Produce a GFM Frame Layout Table and a deterministic Python decoder snippet.
3. **Bounded HIL Crash Triage**:
   - Execute `python scripts/serial_hil_runner.py --port COMx --baud 115200 --duration 5 --max-lines 120` (never stream unbounded serial output into LLM context!).
   - Form competing root-cause hypotheses (Hardware power/signal vs Firmware timing/memory), verify with instrumentation evidence, and record confirmed fixes in `memory/lessons_learned.md`.
