---
name: esp32-idf-arduino
description: >-
  Production firmware engineering for ESP32, ESP32-S3, and ESP32-C3/C6 using ESP-IDF or
  Arduino on PlatformIO. Covers FreeRTOS dual-core task pinning, strapping/flash/ADC2 errata,
  IRAM_ATTR ISRs, Task Watchdog (TWDT), Deep Sleep ULP, Wi-Fi/BLE non-blocking FSMs, and
  Guru Meditation crash decoding.
---

# ESP32 / ESP32-S3 / ESP32-C3 Production Firmware (`esp32-idf-arduino`)

Activate this skill when writing, optimizing, or debugging firmware for Espressif SoCs (`ESP32`, `ESP32-S2`, `ESP32-S3`, `ESP32-C3`, `ESP32-C6`).

## 1. Critical Silicon Constraints (`memory/silicon_errata.md`)

| Chip Family | Forbidden Flash/PSRAM Pins | Strapping Pins (Boot Sensitive) | Special Gotchas |
| :--- | :--- | :--- | :--- |
| **ESP32 (Classic)** | `GPIO6–GPIO11` (`GPIO16/17` on WROVER PSRAM) | `GPIO0`, `GPIO2`, `GPIO12` (`VDD_SDIO`!), `GPIO15` | `GPIO34–39` are **Input-Only** (no internal pull-up!); **ADC2 fails when Wi-Fi is enabled** |
| **ESP32-S3** | `GPIO26–GPIO32` (`GPIO33–37` on Octal `N8R8`/`N16R8`) | `GPIO0`, `GPIO3`, `GPIO45`, `GPIO46` | `GPIO19`/`20` = Native USB D-/D+; USB-CDC console disconnects during Deep Sleep |
| **ESP32-C3 (RISC-V)** | `GPIO12–GPIO17` | `GPIO2`, `GPIO8`, `GPIO9` | Single-core RISC-V; `GPIO8` must be HIGH during download boot (`GPIO9` LOW) |

## 2. Production FreeRTOS & ISR Architecture

1. **Zero `delay()` & Dual-Core Affinity**:
   - On dual-core `ESP32` / `ESP32-S3`, Core 0 (`PRO_CPU`) runs Wi-Fi/BLE/LWIP radio stacks. Pin deterministic industrial I/O, PID control, and RS485/CAN tasks to **Core 1 (`APP_CPU`)** via `xTaskCreatePinnedToCore(..., 1)`.
   - Use `vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(period_ms))` for jitter-free periodic control loops.
2. **ISR Safety (`IRAM_ATTR`)**:
   - Mark every GPIO/Timer ISR and functions called from it with `IRAM_ATTR` so SPI Flash cache misses during NVS/OTA writes never trigger `Guru Meditation Error: Cache disabled but cached memory region accessed`.
   - Never call `Serial.print`, `malloc`, or blocking mutexes inside an ISR; use `xQueueSendFromISR(..., &higher_prio_woken)` or `StaticRingBuffer`.
3. **Watchdog & Stack Watermark**:
   - Subscribe critical worker tasks to the Task Watchdog (`esp_task_wdt_add`) and monitor `uxTaskGetStackHighWaterMark(NULL)` during bring-up to guarantee $\ge 512\text{ bytes}$ stack headroom.
4. **Brownout & Wi-Fi Peak Current**:
   - If `Brownout detector was triggered` appears on boot, DO NOT disable brownout detection in production—fix the hardware 3.3V rail current margin ($\ge 800\text{ mA}$) and place `22µF–47µF` low-ESR bulk capacitance near `3V3`/`GND`.
