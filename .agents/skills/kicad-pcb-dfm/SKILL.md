---
name: kicad-pcb-dfm
description: >-
  KiCad 8/9 schematic and PCB layout verification, deterministic ERC/DRC via kicad-cli,
  IPC-2221 trace & clearance rules, EMC ground return-path integrity, crystal layout,
  and JLCPCB/PCBA Design-for-Manufacturing (DFM) readiness.
---

# KiCad Schematic, PCB Layout & DFM Verification (`kicad-pcb-dfm`)

Activate this skill when creating or auditing `.kicad_sch` / `.kicad_pcb` files, planning PCB layer stackups, routing mixed-signal/RF/industrial boards, or preparing Gerber + BOM + CPL packages for PCBA manufacturing.

## 1. Deterministic KiCad CLI Verification Gates

Never rely on visual inspection alone. Run `kicad-cli` to obtain deterministic exit codes:

| Stage | Deterministic Command | Exit Gate |
| :--- | :--- | :--- |
| Schematic ERC | `kicad-cli sch erc --exit-code-violations --format json -o output/erc_report.json hardware/schematics/<proj>.kicad_sch` | `0` Errors, `0` Power Pin Conflicts, `0` Unconnected Pins |
| PCB DRC | `kicad-cli pcb drc --exit-code-violations --format json -o output/drc_report.json hardware/schematics/<proj>.kicad_pcb` | `0` Clearance / Track Width / Unrouted Net Violations |
| BOM Export | `kicad-cli sch export bom -o hardware/bom/BOM_generated.csv hardware/schematics/<proj>.kicad_sch` | Every active part has verified MPN & Footprint |

## 2. PCB Layout & EMC Return-Path Rules

1. **Ground Plane Integrity**:
   - Never route signal traces across a split in the reference `GND` plane beneath high-speed lines (`USB 90Ω diff`, `SPI >10MHz`, `RMII`, `Crystal`, `RS485`). Broken return paths create large loop inductance and radiate EMI.
   - On 2-layer boards, dedicate Bottom Layer (`B.Cu`) to a continuous `GND` pour stitched with vias (`< 5mm` spacing around board edges and RF ground pads) and route 90% of signals on Top Layer (`F.Cu`). Prefer 4-layer (`Sig - GND - PWR - Sig`) for dense mixed-signal or STM32H7/ESP32 industrial boards.
2. **RF Antenna Keep-Out (ESP32-WROOM / ESP32-S3)**:
   - Extend the PCB antenna overhang beyond the board edge OR maintain a strict **15mm Copper/Via/Component Keep-Out Zone** on **ALL layers** around the PCB trace antenna.
3. **Decoupling Loop Minimization**:
   - Route `Power Source -> Bulk Cap -> 100nF Decoupling Cap -> IC VCC Pin` (never put the capacitor on a dead-end T-stub behind the IC pin!).
4. **High-Current & Switching Buck Loops**:
   - Minimize the hot switching loop area (`Cin -> High-Side Switch -> Inductor SW Node -> GND`) on Buck converters (`TPS54302`). Size trace widths via `python scripts/ee_calc.py trace`.
5. **High-Voltage / Industrial Isolation Creepage**:
   - Maintain clear anti-tracking slots or $\ge 6.0\text{ mm}$ creepage/clearance across optocoupler barriers separating `110V/220VAC` from `3.3V` logic, with zero ground pour overlap across the isolation barrier.
