# คู่มือการใช้งานฉบับสมบูรณ์ (Embedded-Expert User & Engineering Manual)

เอกสารนี้เป็นคู่มือปฏิบัติการแบบ **Step-by-Step** สำหรับการใช้งาน **Embedded-Expert Agent Harness** เพื่อออกแบบวงจรอิเล็กทรอนิกส์ (KiCad / SPICE / BOM) และเขียนเฟิร์มแวร์ (ESP32 / STM32 / Arduino) ร่วมกับ AI Agent (Antigravity, Claude Code, Cursor) อย่างปลอดภัยและแม่นยำ

---

## สารบัญ (Table of Contents)

| บทที่ | หัวข้อ | เหมาะสำหรับ |
| :--- | :--- | :--- |
| **บทที่ 1** | แนวคิดหลักและเวิร์กโฟลว์ 4 ระยะ (Co-Design Pipeline) | ทุกคนที่เริ่มต้นใช้งาน |
| **บทที่ 2** | วิธีสั่งงาน AI Agent และระบบตอบ 3 ระดับ (3-Tier Persona) | ผู้ใช้ Antigravity / Claude Code / Cursor |
| **บทที่ 3** | คู่มือจัดการขาและไฟเลี้ยง (`hardware/pinout.yaml` & `sync_pinout.py`) | การวางผังขาและป้องกันขาชน/ไฟช็อต |
| **บทที่ 4** | คู่มือเครื่องคำนวณวิศวกรรมไฟฟ้า (`scripts/ee_calc.py`) | การคำนวณ R, C, LDO, ลาย PCB, I2C |
| **บทที่ 5** | คู่มือจำลองวงจร, Datasheet และ KiCad ERC/DRC | ฝั่ง Hardware / PCB Design |
| **บทที่ 6** | คู่มือเขียนเฟิร์มแวร์และดีบักบนบอร์ดจริง (PlatformIO & HIL) | ฝั่ง Firmware / RTOS / Serial Debug |
| **บทที่ 7** | ระบบความปลอดภัย, แคช, Benchmark และคลังความจำ (`memory/`) | การดูแลรักษาระบบและแก้ปัญหา |

---

## บทที่ 1: แนวคิดหลักและเวิร์กโฟลว์ 4 ระยะ (Co-Design Pipeline)

ปัญหาที่พบบ่อยที่สุดในงาน Embedded คือ **ทีมฮาร์ดแวร์กับทีมเฟิร์มแวร์ทำงานไม่ตรงกัน** (เช่น วงจรต่อรีเลย์แบบ Active-LOW แต่โค้ดสั่ง Active-HIGH หรือเผลอใช้ขา Strapping ของ ESP32 จนบอร์ดบูตไม่ขึ้น)

Harness นี้แก้ปัญหาด้วย **4 ระยะการทำงานที่มีเกณฑ์ผ่าน (Exit Gate)** ดังนี้:

```mermaid
flowchart LR
    P1["<b>Phase 1: สถาปัตยกรรมและขา</b><br/>pinout.yaml + sync_pinout.py<br/>Gate: Exit Code 0"] --> P2["<b>Phase 2: วงจรและจำลอง</b><br/>ee_calc.py + KiCad + ngspice<br/>Gate: 0 ERC Errors"]
    P2 --> P3["<b>Phase 3: เฟิร์มแวร์แยกชั้น</b><br/>BSP/Drivers + pio check<br/>Gate: RAM/Flash &lt; 80%"]
    P3 --> P4["<b>Phase 4: ทดสอบบอร์ดจริง (HIL)</b><br/>Wokwi + serial_hil_runner.py<br/>Gate: 0 Panics / 0 Brownout"]
```

---

## บทที่ 2: วิธีสั่งงาน AI Agent และระบบตอบ 3 ระดับ

เมื่อเปิดโปรเจกต์ `C:\Ai_code\embeded-expert` ใน **Antigravity** (อ่าน `GEMINI.md` / `AGENTS.md`) หรือ **Claude Code** (อ่าน `CLAUDE.md` / `AGENTS.md`) ตัว Agent จะโหลดกฎความปลอดภัยและทักษะใน `.agents/skills/` โดยอัตโนมัติ

### ตัวอย่าง Prompt ที่แนะนำให้ใช้สั่งงาน

| เป้าหมายงาน | ตัวอย่างคำสั่ง (Copy-Paste ไปใช้ได้เลย) |
| :--- | :--- |
| **เริ่มโปรเจกต์ใหม่ตั้งแต่ต้น** | *"ช่วยออกแบบระบบควบคุมปั๊มน้ำ 24V 2 ช่องด้วย ESP32-S3 อ่านเซ็นเซอร์ Modbus RS485 และ Flow Sensor 24V เริ่มจากคำนวณ Power Budget และอัปเดต `hardware/pinout.yaml`"* |
| **ขอตารางต่อสายลง Breadboard** | *"ช่วยสร้างตารางต่อสาย Pin-by-Pin สำหรับต้นแบบบน Breadboard จาก `hardware/pinout.yaml` พร้อมระบุค่า R/C ที่ต้องเสียบเพิ่ม"* |
| **แก้ปัญหาเฟิร์มแวร์ / Crash** | *"บอร์ด ESP32 รีเซ็ตขึ้น `Brownout detector was triggered` ตอนต่อ Wi-Fi ช่วยวิเคราะห์สาเหตุทั้งฝั่งวงจรและโค้ด พร้อมแนวทางแก้ไข"* |
| **ออกแบบ State Machine อุตสาหกรรม** | *"ใช้ทักษะ `industrial-state-machine` ออกแบบ Action Matrix และ Non-blocking FSM สำหรับเครื่องคัดแยกชิ้นงาน 24V พร้อมจุดต่อ E-Stop แบบ Hardwired"* |
| **รีวิวโค้ดข้ามฝั่ง HW/FW** | *"ใช้ทักษะ `code-review` ตรวจความสอดคล้องระหว่าง `hardware/pinout.yaml`, `board_config.h`, ISR/DMA และบัส RS485 ด้วย 5-Element Refutation Gate"* |
| **ไล่หาต้นตออาการเสีย** | *"ใช้ทักษะ `systematic-debugging` สืบค้นต้นตอ `HardFault` / `Brownout` ทีละชั้นตั้งแต่ภาคจ่ายไฟไปจนถึง Application FSM โดยเปลี่ยนทีละตัวแปร"* |
| **ตรวจรับงานแบบ QA Gate** | *"ใช้ทักษะ `qa-verification-gate` ตรวจสอบ static checks, ความเข้ากันได้ของสัญญา pinout/protocol และสรุปรายการ Passed / Failed / Did Not Run"* |

### ระบบปรับระดับคำตอบอัตโนมัติ (Adaptive 3-Tier Persona)
- **Tier 1 (วิศวกรอาวุโส):** ใช้ศัพท์เทคนิคระดับ Register, DMA Cache Coherency, Worst-Case Tolerance และสมการความร้อน
- **Tier 2 (นักพัฒนา / นักศึกษา / Maker):** อธิบายเหตุผลทีละขั้น พร้อมตารางไล่สายทีละเส้นสำหรับต่อ Breadboard
- **Tier 3 (ช่างหน้างาน / เจ้าของผลิตภัณฑ์):** สรุปภาพรวม ความเสี่ยง ความปลอดภัยหน้างาน และจุดระวังเรื่องไฟเลี้ยง

---

## บทที่ 3: คู่มือจัดการขาและไฟเลี้ยง (`pinout.yaml` & `sync_pinout.py`)

### 3.1 โครงสร้างไฟล์ `hardware/pinout.yaml`
ก่อนวาดวงจรหรือเขียนโค้ด ให้แก้ไขไฟล์ `hardware/pinout.yaml` เสมอ โดยแบ่งเป็น 3 ส่วน:
1. **`project`**: ระบุชื่อโปรเจกต์, ชิปหลัก (`ESP32`, `ESP32-S3-WROOM-1`, `STM32F411`), Framework และแรงดันระบบ (`3.3` หรือ `5.0`)
2. **`power_rails`**: ระบุรางไฟทุกเส้น เช่น `VIN_24V`, `VDD_5V_BUCK`, `VCC_3V3` พร้อม `max_current_a` และ `estimated_load_a` (สคริปต์จะเตือนทันทีหาก Margin น้อยกว่า **40%**)
3. **`pins`**: ระบุ `net_name`, `mcu_pin`, `direction`, `peripheral`, `voltage_domain`, `active_logic` (`HIGH`/`LOW`), `initial_state` และ **`isolation`** (บังคับใส่เมื่อ `voltage_domain` สูงกว่า `system_voltage`)

### 3.2 คำสั่งตรวจสอบและสร้างไฟล์อัตโนมัติ
```powershell
# 1. ตรวจสอบกฎซิลิคอน + สร้าง firmware/include/board_config.h + แสดงตารางต่อสาย
python scripts/sync_pinout.py --wiring-md

# 2. ตรวจสอบอย่างเดียวโดยไม่เขียนไฟล์ทับ (ใช้เช็กแบบ Static Check)
python scripts/sync_pinout.py --check

# 3. ส่งออกผลตรวจสอบเป็น JSON
python scripts/sync_pinout.py --json
```

### 3.3 สิ่งที่ `sync_pinout.py` ตรวจจับให้อัตโนมัติ
- **ขาชนกัน / ชื่อ Net ซ้ำ:** แจ้ง Error ทันทีหากกำหนดขา GPIO เดียวกันให้ 2 หน้าที่
- **ไฟเกินแรงดัน (Voltage Isolation Violation):** แจ้ง Error ทันทีหากขา `5V`/`12V`/`24V` ไม่ได้ระบุวงจร `isolation` หรือ `level_shifter`
- **ข้อจำกัดเฉพาะชิป:**
  - `ESP32`: ห้ามใช้ขา SPI Flash (`GPIO6–11`), ห้ามตั้งขา Input-Only (`GPIO34–39`) เป็น Output, ห้ามใช้ `ADC2` ร่วมกับ Wi-Fi, และเตือนขา Strapping (`GPIO0, 2, 12, 15`)
  - `ESP32-S3`: ห้ามใช้ขา Flash (`GPIO26–32`) และเตือนขา Strapping (`GPIO0, 3, 45, 46`)
  - `STM32`: ห้ามนำขา `PA13` (`SWDIO`) และ `PA14` (`SWCLK`) ไปใช้เป็น GPIO ทั่วไป เพื่อไม่ให้ ST-Link หลุด

### 3.4 วิธีเรียกใช้ในโค้ด C/C++
ในโค้ด `firmware/src/` ให้ `#include "board_config.h"` แล้วใช้มาโครที่สร้างขึ้นแทนการพิมพ์เลขขาตรงๆ:
```cpp
digitalWrite(PIN_RELAY_K1_DRV, PIN_RELAY_K1_DRV_ACTIVE_LEVEL);
```

---

## บทที่ 4: คู่มือเครื่องคำนวณวิศวกรรมไฟฟ้า (`scripts/ee_calc.py`)

สคริปต์ `scripts/ee_calc.py` ช่วยคำนวณค่าอุปกรณ์จริงตามหลักฟิสิกส์และมาตรฐาน IPC พร้อมเลือกค่ามาตรฐาน **E24** และส่งออกผลเป็น JSON:

| คำสั่งย่อย | ตัวอย่างการใช้งานจริง | ค่าที่ได้จากสคริปต์ |
| :--- | :--- | :--- |
| **`divider`** (แบ่งแรงดัน) | `python scripts/ee_calc.py divider --vin 24 --vout 3.0 --r2 10000 --tol 1.0` | ค่า `R1` E24, แรงดัน `vout_worst_case_max_v` (เผื่อ R คลาดเคลื่อน $\pm 1\%$), กำลังวัตต์ `R1`, และตรวจว่าปลอดภัยต่อขา `3.3V` หรือไม่ |
| **`trace`** (ความกว้างลาย PCB) | `python scripts/ee_calc.py trace --current 2.0 --dt 10 --oz 1.0 --length-mm 50` | ความกว้างลายทองแดงขั้นต่ำและแนะนำ (mm / mils) ตามมาตรฐาน `IPC-2221`, ค่า R ของลาย, แรงดันตกคร่อม (mV) และกำลังสูญเสีย (mW) |
| **`power`** (ความร้อน LDO & Margin) | `python scripts/ee_calc.py power --vin 5.0 --vout 3.3 --iload 0.42 --imax 1.0 --rtheta 65` | เปอร์เซ็นต์ Headroom (เกณฑ์ $\ge 40\%$), กำลังความร้อน $P_d$ (W), อุณหภูมิ $T_j$ และคำแนะนำว่าควรเปลี่ยนเป็น Buck Converter หรือไม่ |
| **`i2c`** (Pull-up บัส I2C) | `python scripts/ee_calc.py i2c --vcc 3.3 --cbus-pf 150 --speed-khz 400` | ค่า $R_{p(\min)}$, $R_{p(\max)}$ และค่า E24 ที่แนะนำตามสเปก `UM10204` |
| **`rc`** (วงจรกรอง RC) | `python scripts/ee_calc.py rc --r-ohm 1000 --c-uf 0.1` | ความถี่ตัด $f_c$ (Hz), ค่า $\tau$ (ms) และเวลาเข้าสู่สภาวะนิ่ง $5\tau$ (ms) |
| **`led`** (R จำกัดกระแส LED/Opto) | `python scripts/ee_calc.py led --vsupply 24.0 --vf 1.25 --if-ma 5.0` | ค่า `R` E24, กระแสจริง (mA), กำลังวัตต์บนตัวต้านทาน และขนาด Package ที่ควรใช้ (เช่น `0805` หรือ `1206` เผื่อ 2 เท่า) |

---

## บทที่ 5: คู่มือจำลองวงจร, Datasheet และ KiCad ERC/DRC

### 5.1 การสกัด Datasheet เข้าสู่คลังอ้างอิงที่เชื่อถือได้ (Grounding Oracle)
หากมีไฟล์ Datasheet ของ IC (PDF หรือ TXT) ให้สกัดตารางค่าทนสูงสุด (`Absolute Maximum Ratings`) และขา Pinout เก็บไว้ใน `hardware/datasheets/` พร้อมลงทะเบียนเบอร์ชิปลง Grounding Oracle:
```powershell
python scripts/datasheet_extractor.py --input path\to\TPS54302.pdf --mpn TPS54302DDCR
```
*(หมายเหตุ: การอ่านไฟล์ PDF ต้องติดตั้ง `pip install pypdf` เพิ่มเติม)*

### 5.2 การรันจำลองวงจรอนาล็อกด้วย `ngspice`
มีไฟล์จำลองวงจรกรองไฟเข้า `24V` (`Pi-Filter + Bulk Cap`) เตรียมไว้ที่ `hardware/sim/power_input_filter.cir`:
```powershell
ngspice -b hardware/sim/power_input_filter.cir
```

### 5.3 การตรวจวงจรและแผ่น PCB ใน KiCad
```powershell
# ตรวจ Schematic Electrical Rules Check (ERC)
kicad-cli sch erc --exit-code-violations --format json -o output/erc_report.json hardware/schematics/<project>.kicad_sch

# ตรวจ PCB Design Rules Check (DRC)
kicad-cli pcb drc --exit-code-violations --format json -o output/drc_report.json hardware/schematics/<project>.kicad_pcb
```

---

## บทที่ 6: คู่มือเขียนเฟิร์มแวร์และดีบักบนบอร์ดจริง (PlatformIO & HIL)

### 6.1 โครงสร้างโค้ดต้นแบบใน `firmware/`
ไฟล์ `firmware/platformio.ini` รองรับ 3 เป้าหมายหลัก ได้แก่ `esp32s3`, `stm32f4` (`blackpill_f411ce`) และ `uno` พร้อมเปิดใช้ Static Analyzer (`cppcheck`) และ `-Wall -Wextra` แล้ว:
```powershell
# คอมไพล์เฟิร์มแวร์ ESP32-S3
pio run -d firmware -e esp32s3

# คอมไพล์เฟิร์มแวร์ STM32F4
pio run -d firmware -e stm32f4

# รันการวิเคราะห์โค้ดแบบ Static Analysis (หาบั๊กหน่วยความจำ / Pointer)
pio check -d firmware --severity=high --fail-on-defect=high
```

### 6.2 กฎเหล็กก่อนเสียบสายดีบัก (Safe Probing)
1. **วัดไฟก่อนเสียบ:** ใช้มัลติมิเตอร์เช็ก `GND` และระดับแรงดันไฟเลี้ยง (`3.3V` / `5V`) ขณะปิดไฟ
2. **ห้ามต่อ `VCC` ของ USB-TTL ชนบอร์ดที่มีไฟเลี้ยงอยู่แล้ว:** ต่อเฉพาะ `GND`, `TX`, `RX` เพื่อป้องกันไฟย้อนเข้าพอร์ต USB ของคอมพิวเตอร์

### 6.3 การแฟลชและวิเคราะห์ Serial Crash Log อัตโนมัติ
ใช้ `scripts/serial_hil_runner.py` ซึ่งจำกัดจำนวนบรรทัดและเวลาจับ Log เพื่อไม่ให้เปลือง Token:
```powershell
# จับ Serial Log จากพอร์ต COM3 นาน 5 วินาที (ไม่เกิน 120 บรรทัด) แล้ววิเคราะห์ Crash
python scripts/serial_hil_runner.py --port COM3 --baud 115200 --duration 5 --max-lines 120

# หรือวิเคราะห์จากไฟล์ Log ที่บันทึกไว้แบบ Offline
python scripts/serial_hil_runner.py --analyze-log path\to\serial_log.txt
```
สคริปต์จะตรวจจับและบอกแนวทางแก้ไขอัตโนมัติเมื่อพบ:
- `ESP32_BROWNOUT` (`Brownout detector was triggered`)
- `ESP32_GURU_MEDITATION` (`Guru Meditation Error`)
- `WATCHDOG_TIMEOUT` (`Task watchdog` / `IWDG_RESET`)
- `STM32_HARDFAULT` (`HardFault_Handler` / `CFSR=`)

---

## บทที่ 7: ระบบความปลอดภัย, แคช, Benchmark และคลังความจำ

### 7.1 กลไกป้องกันใน `harness/`
- **`HardwareRedFlagInterceptor` (`harness/red_flag_interceptor.py`)**: ดักจับอันตรายร้ายแรงทันที เช่น ไฟบ้าน `220VAC` ไม่มีฉนวน, ต่อไฟ `5V/24V` เข้าขา `3.3V` โดยตรง, ทำระบบ E-Stop ด้วยซอฟต์แวร์อย่างเดียว, หรือคำสั่งลบไฟล์อันตราย
- **`EmbeddedGroundingOracle` (`harness/verifier.py`)**: ป้องกัน Agent มั่วรหัสอะไหล่ `LCSC` หรือมาตรฐาน `IPC` และห้ามการันตีผลผ่าน `EMI/EMC 100%` โดยยังไม่ทดสอบจริง
- **`DualLayerCache` (`harness/cache.py`)**: แคช 2 ชั้น (L1 RAM + L2 SQLite WAL บีบอัด `zlib`) ช่วยลด Token และเวลารอผลซ้ำซ้อน
- **`TestControlGuardian` (`harness/test_guardian.py`)**: บังคับใช้ **Zero-Test Default** (ไม่เขียน/รันเทสเองหากไม่ได้รับคำสั่ง) และจำกัด Auto-Fix ไม่เกิน 2 รอบ
- **Cross-Cutting Skills จาก `C:\Ai_code\TeamAgents`**: เสริม 4 ทักษะควบคุมคุณภาพและหลักฐานเชิงประจักษ์ ได้แก่ `anti-hallucination-guardian`, `code-review`, `systematic-debugging` และ `qa-verification-gate` (พร้อมคัดกรองแนวคิด Clarify Ambiguity / Simplicity-First / MADR ADR เข้าสู่ `.agents/workflows/01-concept-to-spec.md`)

### 7.2 การบันทึกบทเรียนระยะยาว (`memory/`)
เมื่อแก้บั๊กฮาร์ดแวร์หรือทดสอบวงจรย่อยผ่านแล้ว ควรอัปเดตลงใน 3 ไฟล์นี้เพื่อให้ Agent จำได้ในโปรเจกต์ถัดไป:
- `memory/silicon_errata.md`: ข้อจำกัดเฉพาะตัวของชิป (เช่น ขา Strapping, ADC2, DMA Alignment)
- `memory/proven_subcircuits.md`: วงจรย่อยที่ทดสอบแล้วว่าเสถียร (เช่น RS485 Surge Protection, Opto 24V, Low-side Relay)
- `memory/lessons_learned.md`: บันทึกอาการเสีย สาเหตุจริง และวิธีแก้ถาวร

### 7.3 คำสั่งตรวจสอบสุขภาพ Harness ทั้งระบบ
```powershell
# รัน Benchmark 10 เคส + ทดสอบตัวตรวจจับข้อบกพร่องจำลอง 6 รูปแบบ
python evals/eval_benchmarks.py

# วัดความเร็ว L1/L2 Cache
python evals/run_performance_bench.py

# ตรวจสอบความถูกต้องของไฟล์ Markdown และ Mermaid ทั้งโปรเจกต์
python -W error scripts/audit_workspace.py
```

---

## คำถามที่พบบ่อยและการแก้ปัญหา (Troubleshooting FAQ)

| ปัญหาที่พบ | สาเหตุที่เป็นไปได้ | วิธีแก้ไข |
| :--- | :--- | :--- |
| `pio: command not found` | ยังไม่ได้ติดตั้ง PlatformIO CLI หรือไม่อยู่ใน `PATH` | รัน `pip install platformio` หรือเปิด Terminal จาก PlatformIO IDE |
| `pyserial not installed` | ยังไม่มีไลบรารี `pyserial` ใน Python environment | รัน `pip install pyserial` |
| `sync_pinout.py` แจ้ง `[VOLTAGE ISOLATION VIOLATION]` | กำหนด `voltage_domain` เป็น `5V` หรือ `24V` โดยไม่ใส่ฟิลด์ `isolation` | เพิ่ม `isolation: "TLP291 Optocoupler..."` หรือ `level_shifter: "BSS138..."` ใน `hardware/pinout.yaml` |
| `sync_pinout.py` เตือน `[POWER MARGIN < 40%]` | กระแสโหลดใกล้เต็มพิกัดของ Regulator | เลือก Regulator ที่จ่ายกระแสได้สูงขึ้น หรือลดโหลดลงให้เหลือ Headroom $\ge 40\%$ |
| `audit_workspace.py` แจ้ง ASCII Violation | มีการใช้เส้นกรอบ ASCII (`+---+` หรือ `├──`) ในไฟล์ `.md` | เปลี่ยนเป็นตาราง Markdown (`\| ... \|`) หรือแผนภาพ `mermaid` (`flowchart TD`/`LR`) |
