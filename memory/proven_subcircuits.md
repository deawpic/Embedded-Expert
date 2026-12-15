# Proven Hardware Sub-Circuits Library (`proven_subcircuits.md`)

Verified, reusable building blocks ready for schematic capture and BOM inclusion.

## 1. Industrial Half-Duplex RS485 Node (3.3V Native + Surge Protection)
- **Transceiver**: `SN65HVD72DR` or `MAX3485ESA+` (`3.3V` supply) with `100nF` X7R ceramic capacitor `< 2mm` from Pin 8 (`VCC`) to `GND`.
- **MCU Interface**:
  - `RO` $\rightarrow$ `1kΩ` series protection resistor $\rightarrow$ MCU `UART_RX` (plus `10kΩ` pull-up to `3V3` so `RX` never floats to `0x00` break condition while `RE` is disabled!).
  - `DE` tied to `/RE` $\rightarrow$ MCU `RS485_DE_RE` GPIO with `10kΩ` external pull-down to `GND` (forces Listen/RX mode during MCU boot/reset).
- **Bus Protection**: `10Ω` pulse-proof series resistors (or Bourns TBU) on `A`/`B`, `SM712` asymmetric (`-7V` / `+12V`) RS485 TVS diode to Earth/Chassis or `GND`, and jumper-selectable `120Ω` (`0.25W`) differential termination resistor at physical bus ends.

## 2. 24V Industrial PNP Sensor to 3.3V Isolated Input
- **Optocoupler**: `TLP291(SE` or `PC817C` (`CTR` 100%–300%).
- **24V Field Side**: `24V_SIG` $\rightarrow$ `4.7kΩ` (`0805` `125mW` or `1206` `250mW`; $I_F \approx \frac{24 - 1.2}{4700} \approx 4.85\text{ mA}$, $P_R \approx 110\text{ mW} \rightarrow$ **use `1206` (`250mW`) for $>2\times$ thermal derating!**) $\rightarrow$ Anode (Pin 1); anti-parallel `1N4148W` diode across Pins 1–2 to protect LED against reverse wiring; Cathode (Pin 2) $\rightarrow$ `FIELD_GND`.
- **3.3V Logic Side**: Emitter (Pin 3) $\rightarrow$ `MCU_GND`; Collector (Pin 4) $\rightarrow$ `10kΩ` pull-up to `3V3` + `10nF` hardware debounce capacitor to `MCU_GND` $\rightarrow$ MCU GPIO (`Active-LOW`).

## 3. Low-Side NMOS 24V Relay / Solenoid Driver
- **MOSFET**: `AO3400A` ($V_{DS} = 30\text{V}$, $R_{DS(on)} < 35\text{ m}\Omega$ at $V_{GS} = 3.3\text{V}$).
- **Gate Network**: MCU GPIO $\rightarrow$ `100Ω` series gate damping resistor $\rightarrow$ Gate; `10kΩ` pull-down from MCU side of gate to `GND` (prevents relay chatter while GPIO is Hi-Z at reset).
- **Flyback Clamp**: `1N4148W` (small signal relay $<100\text{ mA}$) or `SS14` / `1N4007` (power solenoid) placed **cathode to `+24V`, anode to MOSFET Drain** right across the coil terminals.

## 4. High-Side P-MOSFET Reverse-Polarity + Surge Input Stage (`24V` Rail)
- **TVS Clamp**: `SMBJ24CA` bidirectional `600W` TVS across input terminal block after resettable PPTC polyfuse / slow-blow fuse.
- **Zero-Drop Reverse Protection**: P-Channel MOSFET (`AO3401A` for `<2A` low-voltage, or `SI2343CDSS` / `IRF9540N` with `12V` Zener `BZT52C12` clamping Source-to-Gate + `47kΩ` Gate resistor to `GND` for `24V` systems so $V_{GS}$ never exceeds $\pm 20\text{V}$!).
