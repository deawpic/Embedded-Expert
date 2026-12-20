# Embedded-Expert: Full-Stack Electronic Circuit & Embedded Firmware Agent Harness

ระบบ **Agent Harness ระดับ Production** สำหรับงาน **ออกแบบวงจรอิเล็กทรอนิกส์ (Electronic Circuit & PCB Design)** ร่วมกับ **การพัฒนาเฟิร์มแวร์ระบบสมองกลฝังตัว (Embedded Firmware & RTOS)** บนแพลตฟอร์ม **ESP32 / ESP32-S3, STM32 (ARM Cortex-M) และ Arduino / AVR**

> **เป้าหมายหลัก:** ป้องกันปัญหาคลาสสิกของงาน Embedded เช่น ขาในวงจรไม่ตรงกับโค้ด, ต่อไฟ `5V/24V` เข้าขา `3.3V` จนชิปพัง, ลืมตัวต้านทาน/ไดโอดป้องกัน, หรือเขียนโค้ด `delay()` จนระบบค้างและ Watchdog รีเซ็ต

---

## 1. ภาพรวมสถาปัตยกรรม (Hardware-Software Co-Design)

หัวใจของ Harness นี้คือการใช้ไฟล์ `hardware/pinout.yaml` เป็น **ศูนย์กลางความจริงหนึ่งเดียว (Single Source of Truth)** เพื่อให้ฝั่งวงจร (Hardware) และฝั่งเฟิร์มแวร์ (Software) ตรวจสอบซึ่งกันและกันได้อัตโนมัติ:

```mermaid
flowchart TD
    Node_Req["1. โจทย์จากผู้ใช้<br>(ระบุ MCU, ไฟเลี้ยง, เซ็นเซอร์, โหลด)"]
    Node_Safe["2. Red-Flag Safety Interceptor<br>(เตือนทันทีหากพบ 220VAC ไร้ฉนวน / 5V ชน 3.3V / E-Stop ซอฟต์แวร์)"]
    Node_Yaml["3. hardware/pinout.yaml<br>(Single Source of Truth)"]
    Node_Sync["4. scripts/sync_pinout.py<br>(ตรวจ Strapping, SWD, ADC2, 40% Power Margin)"]
    Node_HW["5A. ฝั่ง Hardware / EDA<br>• scripts/ee_calc.py (คำนวณ R/C/Trace/Thermal)<br>• KiCad ERC/DRC + ngspice Simulation"]
    Node_FW["5B. ฝั่ง Firmware / RTOS<br>• firmware/include/board_config.h (สร้างอัตโนมัติ)<br>• BSP / Drivers / DMA / Watchdog"]
    Node_HIL["6. Co-Verification and HIL<br>(pio check, Wokwi/Renode, serial_hil_runner.py)"]

    Node_Req --> Node_Safe
    Node_Safe --> Node_Yaml
    Node_Yaml --> Node_Sync
    Node_Sync --> Node_HW
    Node_Sync --> Node_FW
    Node_HW --> Node_HIL
    Node_FW --> Node_HIL
```

---

## 2. สิ่งที่ต้องเตรียมก่อนใช้งาน (Prerequisites)

| เครื่องมือ | สถานะ | ใช้ทำอะไร | วิธีติดตั้งเบื้องต้น (Windows) |
| :--- | :--- | :--- | :--- |
| **Python 3.10+** | **จำเป็น** | รัน Harness Core, `sync_pinout.py`, `ee_calc.py`, `evals/` | ติดตั้งจาก Python.org หรือ `pyenv` |
| **PySerial** (`pip install pyserial`) | แนะนำ | อ่าน Serial Monitor & ดีบักบนบอร์ดจริง (`serial_hil_runner.py`) | `pip install pyserial` |
| **PlatformIO CLI (`pio`)** | แนะนำ | คอมไพล์, รัน `pio check`, และแฟลช ESP32 / STM32 / Arduino | `pip install platformio` หรือผ่าน VS Code Extension |
| **KiCad 8/9 (`kicad-cli`)** | เสริม (Phase 2) | รัน ERC/DRC เช็กไฟล์ `.kicad_sch` / `.kicad_pcb` อัตโนมัติ | ติดตั้ง KiCad และเพิ่ม `bin/` ลง `PATH` |
| **ngspice** | เสริม (Phase 2) | จำลองวงจรอนาล็อกและภาคจ่ายไฟ `.cir` | ดาวน์โหลดจาก SourceForge / Winget |
| **uvx / npx** | เสริม (MCP) | เชื่อมต่อ KiCad MCP Server และ Wokwi MCP Server | มาพร้อม `uv` และ `Node.js` |

---

## 3. เริ่มต้นใช้งานด่วนใน 5 นาที (5-Minute Quick Start)

เปิด Terminal ในโฟลเดอร์ `C:\Ai_code\embeded-expert` แล้วลองรันคำสั่งตามลำดับ:

1. **ตั้งค่าตัวแปรสภาพแวดล้อม (ถ้าต้องการปรับพอร์ต COM หรือเพดานงบ FinOps):**
   ```powershell
   Copy-Item .env.example .env
   ```
2. **ตรวจสอบความพร้อมของ Toolchain และ MCP Servers:**
   ```powershell
   python scripts/ping_mcp.py
   ```
3. **ซิงก์ผังขา `hardware/pinout.yaml` เป็นไฟล์ C Header และตารางต่อสายลง Breadboard:**
   ```powershell
   python scripts/sync_pinout.py --wiring-md
   ```
   *ผลลัพธ์:* ระบบจะตรวจสอบข้อจำกัดของชิป และสร้างไฟล์ `firmware/include/board_config.h` ให้อัตโนมัติ
4. **ทดลองคำนวณพารามิเตอร์วงจรไฟฟ้าด้วยฟิสิกส์จริง:**
   ```powershell
   python scripts/ee_calc.py power --vin 5.0 --vout 3.3 --iload 0.42 --imax 1.0 --rtheta 65
   python scripts/ee_calc.py divider --vin 24.0 --vout 3.0 --r2 10000 --tol 1.0
   ```
5. **ตรวจสอบความสมบูรณ์ของ Harness แบบ Offline (ไม่ต้องเสีย Token LLM):**
   ```powershell
   python evals/eval_benchmarks.py
   python scripts/audit_workspace.py
   ```

> [!TIP]
> ต้องการดูคู่มือการใช้งานแบบละเอียดทุกขั้นตอน (ตั้งแต่การสั่งงาน AI Agent, การตั้งค่า `pinout.yaml`, ตัวอย่างการใช้ `ee_calc.py` ทุกคำสั่งย่อย, ไปจนถึงการดีบัก Serial Crash Log)? เปิดอ่านต่อได้ที่ **[MANUAL.md](./MANUAL.md)**

---

## 4. โครงสร้างโฟลเดอร์ทั้งหมด (Directory Blueprint)

| โฟลเดอร์ / ไฟล์ | บทบาทและหน้าที่ |
| :--- | :--- |
| `AGENTS.md`, `GEMINI.md`, `CLAUDE.md` | กฎเหล็กวิศวกรรมไฟฟ้า/เฟิร์มแวร์, 8 Golden Production Standards, ระบบตอบตามระดับผู้ใช้ 3 Tier และนโยบาย Zero-Test |
| `MANUAL.md` | คู่มือการใช้งานฉบับสมบูรณ์ (Step-by-Step) สำหรับวิศวกรและผู้เริ่มต้น |
| `.mcp.json` | ค่าคอนฟิกเชื่อมต่อ MCP Servers (`kicad`, `wokwi`, และ `serial-monitor` ของโปรเจกต์) |
| `.agents/skills/` | คลังทักษะเฉพาะทาง **13 Skills** (9 ทักษะโดเมน Embedded/Hardware + 4 ทักษะข้ามสายงานจาก `C:\Ai_code\TeamAgents`) |
| `.agents/workflows/` | ขั้นตอนการทำงานแบบมี Gate ตรวจสอบ 3 ระยะ (`01-concept-to-spec`, `02-schematic-audit`, `03-firmware-hil`) |
| `harness/` | แกนกลาง Middleware (`cache.py`, `verifier.py`, `red_flag_interceptor.py`, `mermaid_guardian.py`, `document.py`, `test_guardian.py`, `evaluator.py`, `mock_llm.py`) |
| `evals/` | ชุดทดสอบประเมิน Harness แบบ Offline (`eval_benchmarks.py` และ `run_performance_bench.py`) |
| `hardware/pinout.yaml` | **Single Source of Truth** กำหนดขา MCU, แรงดันไฟ, ทิศทางสัญญาณ, การแยกกราวด์ และ Polarity |
| `hardware/{datasheets,schematics,sim,bom}` | สรุป Datasheet, ไฟล์ Netlist/KiCad, ไฟล์จำลอง `ngspice` (`.cir`) และเทมเพลต BOM |
| `firmware/platformio.ini` | คอนฟิก Build & Static Check (`cppcheck`) ข้ามแพลตฟอร์ม (`esp32s3`, `stm32f4`, `uno`) |
| `firmware/include/board_config.h` | ไฟล์ C Header ที่ **สร้างอัตโนมัติ** จาก `pinout.yaml` (ห้ามแก้ไขด้วยมือ) |
| `firmware/src/{bsp,drivers,middleware}` | โค้ดต้นแบบแยกเลเยอร์ (`bsp_board`, `NonBlockingRs485`, `recover_i2c_bus`, `StaticRingBuffer`, `main.cpp`) |
| `scripts/` | เครื่องมือ CLI: `sync_pinout.py`, `ee_calc.py`, `datasheet_extractor.py`, `serial_hil_runner.py`, `serial_mcp_bridge.py`, `ping_mcp.py`, `audit_workspace.py` |
| `memory/` | ความจำระยะยาวของฮาร์ดแวร์ (`silicon_errata.md`, `proven_subcircuits.md`, `lessons_learned.md`) |
| `output/` | รายงานวิศวกรรมฉบับสะอาดรูปแบบ Markdown (`.md`) เข้ารหัส UTF-8 |
| `cache/` | ฐานข้อมูลแคช SQLite WAL + `zlib` และ Grounding Oracle (สร้างอัตโนมัติเมื่อรันครั้งแรก) |

---

## 5. ทักษะเฉพาะทางที่ติดตั้งและอัปเกรด (13 Curated Skills)

| ชื่อ Skill | ที่มา / การปรับปรุง | ความสามารถหลัก |
| :--- | :--- | :--- |
| `co-design-pinout-sync` | Co-Design Core | ตรวจ Strapping/Voltage/SWD ใน `pinout.yaml` และสร้าง `board_config.h` |
| `circuit-design-calc` | Hardware EE Core | คำนวณวงจรจริงด้วย `ee_calc.py`, เผื่อ Margin 40%, คุมความร้อนและ `ngspice` |
| `kicad-pcb-dfm` | PCB / PCBA Core | คุม `kicad-cli` ERC/DRC, Ground Return Path, Keep-out เสาอากาศ และ Creepage |
| `esp32-idf-arduino` | Espressif Core | แก้ปัญหา Strapping/Flash/ADC2, Dual-Core FreeRTOS, `IRAM_ATTR`, Brownout |
| `stm32-arm-cortex` | อัปเกรดจาก `arm-cortex-expert` | STM32 HAL/LL, `32-byte` DMA Cache Coherency (M7), MMIO Barriers, HardFault `CFSR` |
| `embedded-c-cpp-pro` | รวม `c-pro` + `cpp-pro` | ห้ามใช้ Heap (`malloc`/`String`) ในลูป, ใช้ `StaticRingBuffer`, `constexpr` และ `pio check` |
| `industrial-state-machine` | อัปเกรดจาก `plc-program-design` | ระบบ State Machine อุตสาหกรรม 5 ด่าน, Single-Writer Output, Hardwired E-Stop |
| `serial-protocol-hil` | รวม `protocol-reverse` + `hardware-security` + `debugger` | ดีบักบัส RS485/Modbus/CAN/I2C/SPI, กฎห้ามไฟย้อน USB-TTL, วิเคราะห์ Log ผ่าน PySerial |
| `firmware-audit-tokenlean` | รวม `firmware-analyst` + `tokenleak` | คุมงบ `RAM/Flash < 80%`, สแกน Secret รั่ว, ประหยัด Token และคุม Zero-Test Default |
| `anti-hallucination-guardian` | ปรับปรุงจาก `C:\Ai_code\TeamAgents` | 5-Step Verification Gate, แยก Verified vs Inferred, Tick-Only AC, Untrusted Data Boundary และ Max-2 Recovery |
| `code-review` | ปรับปรุงจาก `C:\Ai_code\TeamAgents` | ตรวจ Agreement ข้ามขอบเขต HW/FW, 5-Element Refutation Gate, Checklist 5 แกนสำหรับ Embedded และกฎรับ Feedback |
| `systematic-debugging` | ปรับปรุงจาก `C:\Ai_code\TeamAgents` | ดีบักหาต้นตอ 4 ขั้นตอนไล่จากล่างขึ้นบน (Power/Bus/BSP/ISR/App), สมมติฐานเดียว และ Circuit Breaker ไม่เกิน 2 ครั้ง |
| `qa-verification-gate` | ปรับปรุงจาก `C:\Ai_code\TeamAgents` (`qa-automation`) | รายงานผล Passed/Failed/Did Not Run ตามจริง, ตรวจความเข้ากันได้ของสัญญา Pinout/Protocol และ Adversarial Static Audit |

---

## 6. กฎเหล็กความปลอดภัยและวินัยการทำงาน (Summary)

1. **ห้ามต่อไฟเกินแรงดันชิป:** ห้ามต่อ `5V / 12V / 24V` เข้าขา `3.3V` ของ ESP32/STM32 โดยตรง ต้องคั่นด้วย Level Shifter, Voltage Divider หรือ Optocoupler เสมอ
2. **ห้ามเขียนโค้ด Blocking / Heap Fragmentation:** ห้ามใช้ `delay()` หรือ `malloc()`/`String` ในลูปการทำงานหลักของ Production Firmware ต้องเปิดใช้ Watchdog (`TWDT`/`IWDG`) เสมอ
3. **ห้ามต่อไฟเลี้ยง `VCC` จาก USB-TTL ชนบอร์ดที่มีไฟอยู่แล้ว:** ให้ต่อเฉพาะ `GND`, `TX`, `RX` เท่านั้น
4. **Zero-Test by Default (ประหยัด Token สูงสุด):** Agent จะไม่เขียนหรือรันไฟล์ Unit Test เองโดยพลการ นอกจากผู้ใช้จะสั่งชัดเจน (เช่น `"write test"`, `"run tests"`) โดยเน้นการตรวจสอบผ่าน Static Checkers (`sync_pinout.py`, `pio check`, `kicad-cli`) แทน
