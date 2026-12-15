# Silicon Errata & Pin Constraint Knowledge Base (`silicon_errata.md`)

Always consult this ground-truth database before assigning pins in `hardware/pinout.yaml`.

## 1. Espressif ESP32 Family

| Errata ID | Target Chip | Pin / Subsystem | Constraint & Mandatory Engineering Action |
| :--- | :--- | :--- | :--- |
| `ERRATA-ESP32-ADC2-WIFI` | `ESP32 (Classic)` | `ADC2` (`GPIO0, 2, 4, 12–15, 25–27`) | `ADC2` hardware arbiter conflicts with Wi-Fi driver; `adc2_get_raw()` fails whenever Wi-Fi is active. **Use `ADC1` (`GPIO32–39`) for all analog sensors.** |
| `ERRATA-ESP32-GPIO34-39-INPUT-ONLY` | `ESP32 (Classic)` | `GPIO34, 35, 36, 39` | Input-only pads: **no output driver and NO internal pull-up/pull-down resistors!** Always add external `10kΩ` pull-up/pull-down on the PCB for switches or open-drain signals. |
| `ERRATA-ESP32-STRAPPING-BOOT` | `ESP32 (Classic)` | `GPIO0, 2, 12, 15` | `GPIO12` (`MTDI`) selects flash voltage (`HIGH` = 1.8V `VDD_SDIO`, causing boot-loop on 3.3V flash modules!). Keep `GPIO12` unpulled or pulled LOW at reset. |
| `ERRATA-ESP32S3-STRAPPING-0-3-45-46` | `ESP32-S3` | `GPIO0, 3, 45, 46` & `GPIO26–37` | Never pull `GPIO45` (`VDD_SPI`) or `GPIO46` HIGH externally at power-on. Reserve `GPIO26–32` for SPI Flash and `GPIO33–37` on Octal Flash/PSRAM (`N8R8`/`N16R8`) modules. |

## 2. STMicroelectronics STM32 Family

| Errata ID | Target Chip | Pin / Subsystem | Constraint & Mandatory Engineering Action |
| :--- | :--- | :--- | :--- |
| `ERRATA-STM32-SWD-PA13-PA14` | All `STM32` | `PA13` (`SWDIO`), `PA14` (`SWCLK`) | Reconfiguring `PA13`/`PA14` as GPIO disables ST-Link live debugging and requires `NRST` under-reset recovery. Always dedicate `PA13`, `PA14`, `NRST`, `GND`, `3V3` to a 5-pin SWD header. |
| `ERRATA-STM32-JTAG-PB3-PB4` | `STM32F1/F4` | `PA15`, `PB3`, `PB4` | Default to JTAG (`JTDI`, `JTDO`, `NJTRST`) at reset. Explicitly enable `SWD-Only` (`__HAL_AFIO_REMAP_SWJ_NOJTAG()`) before driving them as GPIOs. |
| `ERRATA-CORTEXM7-DMA-CACHE-32B` | `STM32F7 / H7` | D-Cache + `DMA1/DMA2` + `DTCM` | `DTCM` (`0x20000000` on H7) is **not accessible** by standard `DMA1`/`DMA2`! Place DMA buffers in `D2 SRAM`, align to `32-byte` boundaries, and configure MPU non-cacheable regions or clean/invalidate D-Cache. |
| `STM32-ANALOG-TTA-3V6-MAX` | All `STM32` | `TTa` ADC/DAC Pins (`PA0–PA7`) | Pins connected to analog muxes are **NOT 5V tolerant** (max `3.6V`), even when other digital pins on the same port are `FT` (5V-tolerant). |

## 3. Microchip AVR (`ATmega328P` / Arduino Uno/Nano)

| Rule / Quirk | Pin / Subsystem | Constraint & Mandatory Engineering Action |
| :--- | :--- | :--- |
| Hardware UART Conflict | `D0` (`RX`), `D1` (`TX`) | Shared with USB-UART bridge; external low-impedance loads prevent bootloader flashing. |
| `A6` & `A7` Analog-Only | `A6`, `A7` (TQFP-32 Nano) | Pure analog mux inputs—cannot be used as `digitalRead()` / `digitalWrite()` GPIOs! |
| `2KB` SRAM Exhaustion | Dynamic `String` / RAM literals | Wrap constant strings in `F("...")` / `PROGMEM` and cap total static RAM below `75%` (`1,536 bytes`). |
