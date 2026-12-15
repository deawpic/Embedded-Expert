# Hardware & Firmware Lessons Learned Log (`lessons_learned.md`)

Record every confirmed hardware bug, PCB respin cause, or HIL crash root cause here at the completion of Phase 4 so mistakes are never repeated.

| Date | Platform / Subsystem | Symptom Observed | Confirmed Root Cause | Permanent Engineering Fix |
| :--- | :--- | :--- | :--- | :--- |
| `2026-12-15` | `ESP32` / Power Tree | Random `Brownout detector was triggered` when associating to Wi-Fi AP | `AMS1117-3.3` fed from `12V` overheated ($P_d > 1.5\text{W}$) and lacked low-ESR bulk capacitance near `3V3` | Replaced high-drop LDO stage with `TPS54302` Buck (`24V -> 5V`) + `1A` LDO (`5V -> 3.3V`) and placed `22µF` X7R + `100nF` `< 2mm` from module `3V3` |
| `2026-12-15` | `RS485` / `UART1` | Spurious `0x00` framing error byte received after every Modbus TX frame | `RO` pin of transceiver became Hi-Z while `/RE` was HIGH (TX mode), floating MCU `RX` LOW | Added external `10kΩ` pull-up resistor on `RS485_RX` (`RO`) line and waited `200µs` shift-register flush before dropping `DE/RE` |
| `2026-12-15` | `STM32H7` / `DMA` | `UART` DMA transmitted stale zero bytes intermittently under `-O2` | Buffer allocated in `DTCM` RAM (inaccessible to `DMA1`) without 32-byte cache alignment | Moved buffer to `D2 SRAM`, added `alignas(32)`, and cleaned D-Cache prior to DMA trigger |
| `2026-12-15` | `I2C` Sensors | Sensor bus locked permanently (`SDA` stuck `LOW`) after soft watchdog reset mid-read | Slave stayed mid-byte waiting for `SCL` clocks while MCU restarted I2C master peripheral | Added `drivers::recover_i2c_bus()` (9 `SCL` pulses + `STOP`) inside `setup()` before `Wire.begin()` |
