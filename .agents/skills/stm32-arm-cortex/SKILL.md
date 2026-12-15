---
name: stm32-arm-cortex
description: >-
  Senior ARM Cortex-M0+/M3/M4/M7 and STM32 (F1/F4/G0/G4/F7/H7) firmware and driver skill.
  Upgraded from C:\ai_skills (arm-cortex-expert) with Hardware-Software Co-Design rules:
  CubeMX/HAL/LL, DMA 32-byte cache coherency, MMIO memory barriers, W1C registers, NVIC
  BASEPRI masking, SWD (PA13/PA14) preservation, IWDG/WWDG, and HardFault CFSR/BFAR triage.
metadata:
  adapted_from: "C:\\ai_skills\\antigravity-awesome-skills\\skills\\arm-cortex-expert"
---

# STM32 & ARM Cortex-M Production Firmware (`stm32-arm-cortex`)

> **Provenance**: Adapted and upgraded from `C:\ai_skills` (`arm-cortex-expert`) and integrated with the Embedded Expert Hardware-Software Co-Design Contract (`hardware/pinout.yaml` $\rightarrow$ `board_config.h`).

Activate this skill for **STM32** (`F1`, `F4`, `G0`, `G4`, `L4`, `F7`, `H7`), Teensy 4.x, nRF52, or SAMD ARM Cortex-M bare-metal, HAL/LL, and FreeRTOS firmware development.

## 1. Cortex-M Architecture Matrix

| Feature | Cortex-M0 / M0+ (`STM32G0`) | Cortex-M4F (`STM32F4/G4`) | Cortex-M7F (`STM32F7/H7`) |
| :--- | :--- | :--- | :--- |
| **Typical Max Clock** | `48–64 MHz` | `84–180 MHz` | `216–550 MHz` |
| **FPU** | None | Single-Precision (`float`) | Single + Double Precision |
| **Cache / TCM** | None | ART Accelerator | **I-Cache + D-Cache + ITCM/DTCM** |
| **Unaligned Access** | **Triggers HardFault!** | Supported (except `LDMIA`/`STMIA`) | Supported (watch DMA alignment!) |
| **Fault Registers** | `HardFault` only | Full (`CFSR`, `HFSR`, `MMFAR`, `BFAR`) | Full + Cache/AXI Bus Faults |

## 2. Safety-Critical STM32 & Cortex-M Rules

1. **Preserve SWD Debug Pins (`PA13` / `PA14`)**:
   - Never allocate `PA13` (`SWDIO`) or `PA14` (`SWCLK`) as general GPIOs (`ERRATA-STM32-SWD-PA13-PA14`), and keep `NRST` accessible with a `100nF` filter cap so ST-Link can always halt and recover the MCU.
   - `PB3`, `PB4`, `PA15` default to JTAG after reset; configure `SWD Only` (`__HAL_AFIO_REMAP_SWJ_NOJTAG()`) before using them as GPIOs.
2. **5V Tolerance Trap (`FT` vs `TTa`)**:
   - While many digital STM32 GPIOs are `FT` (5V-tolerant in digital input mode), **ADC / DAC / Comparator analog pins (`TTa`, e.g., `PA0–PA7`, `PB0–PB1`) are strictly 3.6V MAX!** Applying 5V destroys the analog mux.
3. **DMA + Cortex-M7 Cache Coherency (`ERRATA-CORTEXM7-DMA-CACHE-32B`)**:
   - On `STM32F7`/`H7`, `DTCM` RAM is often **inaccessible** to standard DMA1/DMA2 controllers (check the AHB/AXI Bus Matrix; place buffers in `D2 SRAM` / AXI SRAM).
   - Align all DMA buffers to **32-byte cache lines** (`alignas(32) uint8_t dma_buf[256];` with size a multiple of `32` bytes), configure an MPU non-cacheable DMA region, or call `SCB_CleanDCache_by_Addr()` before TX DMA and `SCB_InvalidateDCache_by_Addr()` after RX DMA.
4. **MMIO Memory Barriers & Write-1-to-Clear (W1C)**:
   - Use `__DMB()` / `__DSB()` when ordering descriptor memory writes before enabling peripheral DMA registers.
   - Never use `reg &= ~FLAG` on W1C status registers; write back only the specific flag mask to clear.
5. **NVIC Priority Grouping & FreeRTOS**:
   - Use `NVIC_PRIORITYGROUP_4` (4 bits preemption, 0 subpriority) whenever FreeRTOS is enabled. Any ISR calling `...FromISR()` APIs MUST have a numeric priority $\ge$ `configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY`.
   - Keep critical sections microsecond-short using `__get_PRIMASK()` / `__set_PRIMASK()` or `BASEPRI`.
6. **Hardware Watchdog & HardFault Capture**:
   - Enable `IWDG` (clocked by independent `LSI`) in production, and implement a minimal `HardFault_Handler` that latches `SCB->CFSR`, `SCB->HFSR`, `SCB->BFAR`, and stacked `PC`/`LR` into `.noinit` RAM for post-reset diagnostics.
