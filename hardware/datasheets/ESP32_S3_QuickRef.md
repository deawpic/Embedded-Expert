# ESP32-S3-WROOM-1 Electrical & Pinout Quick Reference (Grounded Summary)

| Parameter | Symbol | Min | Typical | Max | Unit | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Operating Supply Voltage | $V_{DD3P3}$ | `3.0` | `3.3` | `3.6` | `V` | Peak Wi-Fi TX current $\ge 350\text{–}500\text{ mA}$; size 3.3V rail $\ge 800\text{ mA}$ |
| High-Level Input Voltage | $V_{IH}$ | $0.75 \times V_{DD}$ | — | $V_{DD} + 0.3$ | `V` | **NOT 5V Tolerant!** Direct 5V damages silicon |
| Low-Level Input Voltage | $V_{IL}$ | `-0.3` | — | $0.25 \times V_{DD}$ | `V` | — |
| Max Source Current per GPIO | $I_{OH}$ | — | `20` | `40` | `mA` | Derate continuous total GPIO sum to $< 200\text{ mA}$ |
| Max Sink Current per GPIO | $I_{OL}$ | — | `20` | `28` | `mA` | Use external MOSFET/BJT for relays, solenoids, high-power LEDs |

## Mandatory Pin Constraints (`ERRATA-ESP32S3-STRAPPING-0-3-45-46`)
- **Strapping Pins**: `GPIO0`, `GPIO3`, `GPIO45`, `GPIO46` — Never attach external pull-ups/pull-downs that alter boot mode or `VDD_SPI` flash voltage at reset.
- **SPI Flash / Octal PSRAM Reserved**: `GPIO26` through `GPIO32` (plus `GPIO33–37` on Octal Flash/PSRAM `N8R8`/`N16R8` variants!).
- **Native USB D- / D+**: `GPIO19` (`USB_D-`), `GPIO20` (`USB_D+`) — Reserve for native USB-CDC/JTAG debugging unless UART0 (`GPIO43`/`GPIO44`) is dedicated.
