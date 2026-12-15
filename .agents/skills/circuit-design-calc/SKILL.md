---
name: circuit-design-calc
description: >-
  Electronic circuit design, physics-grounded component sizing, power tree & thermal budgeting,
  voltage domain isolation (5V/24V to 3.3V), worst-case tolerance analysis, surge/flyback protection,
  and ngspice analog simulation via scripts/ee_calc.py.
---

# Electronic Circuit Design & Engineering Sizing (`circuit-design-calc`)

Activate this skill whenever designing electronic schematics, calculating passive/active components, sizing power regulators (Buck/LDO), isolating high-voltage industrial I/O, or simulating analog filters and power stages.

## 1. Mandatory Physics-First Calculation Rule

Never guess resistor, capacitor, trace width, or thermal values mentally. Always execute `scripts/ee_calc.py` via `sys.executable` to obtain deterministic JSON figures:

| Calculation Task | CLI Command (`scripts/ee_calc.py`) | Key Governing Equation |
| :--- | :--- | :--- |
| Voltage Divider & Worst-Case Tolerance | `python scripts/ee_calc.py divider --vin 24 --vout 3.0 --r2 10000 --tol 1.0` | $V_{out} = V_{in} \cdot \frac{R_2}{R_1 + R_2}$ |
| PCB Trace Width (`IPC-2221`) | `python scripts/ee_calc.py trace --current 2.0 --dt 10 --oz 1.0 --length-mm 60` | $I = k \cdot \Delta T^{0.44} \cdot A^{0.725}$ |
| LDO Thermal & 40% Current Margin | `python scripts/ee_calc.py power --vin 5.0 --vout 3.3 --iload 0.42 --imax 1.0 --rtheta 65` | $P_d = (V_{in} - V_{out}) I_{load},\; T_j = T_a + P_d R_{\theta JA}$ |
| I2C Pull-Up Sizing (`UM10204`) | `python scripts/ee_calc.py i2c --vcc 3.3 --cbus-pf 150 --speed-khz 400` | $R_{p(\max)} = \frac{t_r}{0.8473 \cdot C_b}$ |
| RC Filter Cutoff & Settling | `python scripts/ee_calc.py rc --r-ohm 1000 --c-uf 0.1` | $f_c = \frac{1}{2\pi R C},\; t_{settle} \approx 5RC$ |
| LED / Optocoupler Drive | `python scripts/ee_calc.py led --vsupply 24.0 --vf 1.25 --if-ma 5.0` | $R = \frac{V_s - V_f}{I_f},\; P_R = I_f^2 R$ |

## 2. Non-Negotiable Hardware Protection Checklist

```mermaid
flowchart LR
    Node_In["<b>Field Power / Signal</b><br/>(5V / 12V / 24V)"] --> Node_Prot["<b>Input Protection</b><br/>(Reverse P-MOSFET + TVS)"]
    Node_Prot --> Node_Iso["<b>Domain Isolation / Buck</b><br/>(Optocoupler / Sync Buck + LDO)"]
    Node_Iso --> Node_Decoup["<b>Local Decoupling</b><br/>(100nF X7R + 22uF Bulk)"]
    Node_Decoup --> Node_MCU["<b>3.3V MCU Silicon</b><br/>(ESP32 / STM32)"]
```

1. **Voltage Domain Isolation**:
   - Never connect `5V`, `12V`, or `24V` signals directly to `3.3V` GPIOs.
   - Use **Optocouplers** (`TLP291` / `PC817`) or **Digital Isolators** (`ISO77xx`) for 12V/24V industrial signals.
   - Use **BSS138 / TXS0108E / 74LVC** level shifters for 5V logic, or a calculated voltage divider + clamping Schottky/Zener for slow unidirectional inputs (verify worst-case $V_{out(\max)} \le 3.3\text{V}$!).
2. **Power Integrity & Decoupling**:
   - Place a `100nF` (`0.1µF`, X7R, $\ge 2\times V_{rail}$ rating) ceramic capacitor within `< 2mm` of every IC `VCC`/`GND` pin pair.
   - Place `10µF–47µF` bulk capacitance per power sub-block (especially on ESP32 `3V3` rail for `500mA` Wi-Fi RF bursts).
   - Enforce **$\ge 40\%$ Regulator Current Margin** and verify $T_j \le T_{j(\max)} - 15^\circ\text{C}$. Switch from LDO to Synchronous Buck whenever $P_d \ge 0.8\text{W}$.
3. **Inductive & Surge Protection**:
   - Every relay coil, solenoid, or DC motor MUST include a **Flyback Diode** (`1N4148W` / `SS14` / `1N4007`) or RC snubber across the inductive load.
   - Every external power connector and differential field bus (`RS485` / `CAN`) MUST include **TVS Diodes** (`SMBJ24CA` for 24V power, `SM712` for RS485 A/B) and bus termination (`120Ω` for RS485/CAN).
4. **Grounding Oracle Compliance**:
   - Never fabricate LCSC codes (`Cxxxxxx`) or IC ratings. Extract verified values via `scripts/datasheet_extractor.py` or mark `TBD_VERIFY_DATASHEET` in `hardware/bom/`.
