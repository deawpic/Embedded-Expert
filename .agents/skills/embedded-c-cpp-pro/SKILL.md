---
name: embedded-c-cpp-pro
description: >-
  Deterministic Embedded C11 and Modern C++17 systems engineering. Merged and adapted from
  C:\ai_skills (c-pro + cpp-pro) for resource-constrained MCUs: zero dynamic heap fragmentation,
  static buffers, constexpr zero-cost abstractions, volatile/ISR concurrency safety, pointer bounds,
  and pio check (cppcheck / clang-tidy) static verification.
metadata:
  adapted_from:
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\c-pro"
    - "C:\\ai_skills\\antigravity-awesome-skills\\skills\\cpp-pro"
---

# Deterministic Embedded C11 / C++17 Engineering (`embedded-c-cpp-pro`)

> **Provenance**: Synthesized and adapted from `C:\ai_skills` (`c-pro` and `cpp-pro`), replacing desktop heap/exception patterns (`std::shared_ptr`, `std::string`, exceptions) with deterministic bare-metal and RTOS invariants.

Activate this skill when writing or reviewing C/C++ drivers, middleware, parsers, ring buffers, and application modules under `firmware/`.

## 1. Layered Firmware Architecture Contract

```mermaid
flowchart TD
    Layer_App["<b>Application Layer (main.cpp / FSM)</b><br/>Business logic, RTOS task orchestration"] --> Layer_Mid["<b>Middleware Layer (src/middleware/)</b><br/>StaticRingBuffer, Modbus/MQTT FSM, CRC16"]
    Layer_Mid --> Layer_Drv["<b>Driver Layer (src/drivers/)</b><br/>Non-blocking RS485, Sensors, I2C Recovery"]
    Layer_Drv --> Layer_BSP["<b>Board Support Package (src/bsp/ + board_config.h)</b><br/>Pin polarity, peripheral clocks, Hardware Watchdog"]
```

## 2. Golden Rules of Production Embedded C/C++

1. **Zero Runtime Heap Allocation**:
   - **FORBIDDEN** in `loop()`, ISRs, or periodic tasks: `malloc()`, `calloc()`, `realloc()`, `new`, `std::vector` dynamic resizing, `std::string`, and Arduino `String` concatenation (causes fatal heap fragmentation after hours/days of uptime!).
   - **REQUIRED**: Fixed-capacity `static` arrays, `std::array<T, N>`, `StaticRingBuffer<T, N>`, or `xTaskCreateStatic` / `xQueueCreateStatic`.
2. **Modern C++17 Zero-Cost Abstractions (Without Bloat)**:
   - Compile with `-fno-exceptions -fno-rtti -Wall -Wextra -Werror=return-type`.
   - Use `constexpr` lookup tables (stored in Flash `.rodata`, saving precious SRAM!), `enum class : uint8_t`, `static_assert` for buffer sizes/alignments, and RAII scoped interrupt/mutex guards.
3. **Explicit Pointer Bounds & Integer Widths**:
   - Always use `<stdint.h>` fixed-width types (`uint8_t`, `int16_t`, `uint32_t`, `size_t`). Never assume `int` width across 8-bit AVR (`16-bit int`) vs 32-bit ARM/Xtensa (`32-bit int`)!
   - Pass explicit `(uint8_t* buf, size_t max_len)` pairs and validate `buf != nullptr` and bounds on every external serial/network frame.
4. **Concurrency & `volatile` Semantics**:
   - `volatile` prevents compiler register caching for MMIO and single-word ISR flags, **but `volatile` is NOT atomic** for multi-byte structs or 32-bit variables on 8-bit AVR! Protect shared multi-word state with critical sections, `std::atomic`, or FreeRTOS Queues/Mutexes.
5. **Memory Footprint & Static Analysis Gate**:
   - Keep **RAM usage `< 80%`** and **Flash usage `< 80%`** (leaving headroom for call stacks and OTA).
   - Verify with `pio check --severity=high` (`cppcheck` / `clang-tidy`) and `pio run` before hardware flashing.
