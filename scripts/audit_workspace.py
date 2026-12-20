#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Full Workspace Markdown Auditor & Clean Engineering Specification Report Generator
Audits all `.md` files in `C:\Ai_code\embeded-expert` for:
1. Strict ASCII Art / Table / Tree Prohibition (0 violations)
2. Mermaid Unicode Guardian Compliance (100% pass)
3. Clean File Gate (0 PDF instructions inside saved files)
4. Strict Token Optimization & Zero-Test Policy Compliance in AGENTS.md / GEMINI.md / CLAUDE.md
And exports `output/harness_architecture_report.md`.
"""

import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.document import audit_document_formatting, export_markdown_document
from harness.test_guardian import audit_test_policy_compliance


REPORT_CONTENT = r"""## 1. ภาพรวมสถาปัตยกรรมระบบ (Hardware-Software Co-Design Architecture)

ระบบ **Embedded-Expert Agent Harness** ถูกออกแบบตามมาตรฐาน **Enterprise Production Harness** เพื่อเชื่อมโยงงานวิศวกรรมออกแบบวงจรอิเล็กทรอนิกส์ (**Hardware / EDA Layer**) และงานพัฒนาเฟิร์มแวร์ระดับโปรดักชัน (**Firmware / RTOS / Bare-metal Layer**) เข้าด้วยกันแบบไร้รอยต่อ โดยมีไฟล์ `hardware/pinout.yaml` เป็นศูนย์กลางความจริงหนึ่งเดียว (**Single Source of Truth**)

```mermaid
flowchart TD
    Node_User["<b>โจทย์ความต้องการระบบ</b><br/>(ESP32 / STM32 / Arduino + วงจรไฟฟ้า)"] --> Node_Safety["<b>Hardware Red-Flag Interceptor</b><br/>(ตรวจจับไฟบ้าน 220VAC, 5V ชน 3.3V, E-Stop)"]
    Node_Safety --> Node_SSOT["<b>hardware/pinout.yaml</b><br/>(Single Source of Truth Contract)"]
    Node_SSOT --> Node_Compiler["<b>scripts/sync_pinout.py</b><br/>(ตรวจ Strapping, ADC2, SWD, 40% Power Margin)"]
    Node_Compiler --> Node_EDA["<b>ฝั่งวิศวกรรมวงจร (Hardware Track)</b><br/>- scripts/ee_calc.py (IPC-2221, Thermal, Divider)<br/>- KiCad Schematic & PCB (ERC/DRC)<br/>- ngspice Transient Simulation"]
    Node_Compiler --> Node_FW["<b>ฝั่งวิศวกรรมเฟิร์มแวร์ (Firmware Track)</b><br/>- firmware/include/board_config.h<br/>- BSP / Drivers / StaticRingBuffer<br/>- FreeRTOS + DMA + Watchdog Timer"]
    Node_EDA --> Node_Verify["<b>Co-Verification & HIL Layer</b><br/>(pio check, Wokwi/Renode, serial_hil_runner.py)"]
    Node_FW --> Node_Verify
    Node_Verify --> Node_Mem["<b>Hardware Memory & Clean Report</b><br/>(memory/lessons_learned.md + output/*.md)"]
```

---

## 2. สรุปการคัดเลือกและยกระดับ Skills จาก `C:\\ai_skills` และ `C:\\Ai_code\\TeamAgents`

จากการสแกนคลังทักษะใน `C:\\ai_skills` และ `C:\\Ai_code\\TeamAgents` ระบบได้คัดเลือกทักษะที่เหมาะสมกับวิศวกรรมระบบสมองกลฝังตัวและระบบควบคุม มาปรับปรุงผสานเข้ากับกฎความปลอดภัยทางไฟฟ้าและ Co-Design Contract รวมเป็น **13 ทักษะหลัก** ใน `.agents/skills/` (9 ทักษะโดเมน Embedded/Hardware + 4 ทักษะข้ามสายงานจาก `TeamAgents`):

| ชื่อ Skill ใน Harness | ต้นทางจาก `C:\\ai_skills` / `TeamAgents` / มาตรฐานโดเมน | รายละเอียดการปรับปรุงให้เหมาะกับ Embedded & Circuit Design |
| :--- | :--- | :--- |
| `stm32-arm-cortex` | `C:\\ai_skills` (`arm-cortex-expert`) | ยกระดับการเขียนไดรเวอร์ STM32 HAL/LL, กฎ `32-byte` DMA Cache Coherency บน Cortex-M7 (`DTCM` vs `D2 SRAM`), MMIO Barriers, W1C Registers, การสงวนขา `PA13/PA14` (SWD) และการอ่าน `CFSR`/`BFAR` เมื่อเกิด HardFault |
| `embedded-c-cpp-pro` | `C:\\ai_skills` (`c-pro` + `cpp-pro`) | ตัดรูปแบบใช้ Heap บน Desktop (`std::shared_ptr`, Exceptions, `String`) เปลี่ยนเป็นกฎ Zero Runtime Heap Fragmentation, `StaticRingBuffer`, `constexpr` ลง Flash, `-fno-exceptions -fno-rtti` และ `pio check` |
| `industrial-state-machine` | `C:\\ai_skills` (`plc-program-design`) | นำระบบ 5-Stage Gated Industrial Design (Action Matrix, IO Spare $\ge 20\%$, Single-Writer Output, State Machine พร้อมรหัส Fault Timeout) มาใช้กับบอร์ดควบคุมอุตสาหกรรม ESP32/STM32 พร้อมกฎเหล็ก Hardwired E-Stop |
| `serial-protocol-hil` | `C:\\ai_skills` (`protocol-reverse-engineering` + `protocol-reverse` + `hardware-security` + `debugger`) | รวมเทคนิคถอดรหัสเฟรมไบนารีเข้ากับเลเยอร์ไฟฟ้าของบัส `RS485/Modbus RTU`, `CAN`, `I2C` (9-Clock Bus Recovery), `SPI DMA`, กฎห้ามจ่ายไฟย้อนจาก `USB-TTL VCC` และการดักจับ Crash Log แบบจำกัดบรรทัด |
| `firmware-audit-tokenlean` | `C:\\ai_skills` (`firmware-analyst` + `tokenleak`) | ผสานการตรวจขนาดหน่วยความจำ (`RAM/Flash < 80%`), การสแกนหา Hardcoded Wi-Fi/MQTT Keys และ Secure Boot เข้ากับวินัยประหยัด Token (จำกัดขนาด Log และ Zero-Test Default) |
| `circuit-design-calc` | ออกแบบใหม่ตามสเปก EE (`kicad-happy` / `skidl`) | บังคับคำนวณพารามิเตอร์ไฟฟ้าจริงผ่าน `scripts/ee_calc.py` ทั้ง Worst-Case Divider, ความร้อน LDO $P_d = (V_{in} - V_{out}) I_{load}$, ความกว้างลายทองแดง `IPC-2221`, ค่า R Pull-up `UM10204` และ `ngspice` |
| `kicad-pcb-dfm` | ออกแบบใหม่ตามสเปก EDA (`kicad-happy` / `pcba-design-skills`) | คุมมาตรฐาน `kicad-cli` ERC/DRC, Ground Return Path, พื้นที่ห้ามวางทองแดงรอบเสาอากาศ ESP32 (`15mm` Keep-out) และระยะ Creepage `>= 6mm` สำหรับไฟสลับ |
| `co-design-pinout-sync` | ออกแบบใหม่ตามสเปก Co-Design (`embedded-agent-skills`) | บังคับใช้ `hardware/pinout.yaml` ร่วมกับ `scripts/sync_pinout.py` เพื่อสร้าง `board_config.h` และตารางไล่สายลง Breadboard แบบอัตโนมัติ |
| `esp32-idf-arduino` | ออกแบบใหม่ตามสเปก Espressif | ครอบคลุม `ESP32`, `ESP32-S3`, `ESP32-C3` ทั้งข้อห้ามขา Strapping/Flash/PSRAM, ข้อจำกัด `ADC2` ชน Wi-Fi, การปักหมุด FreeRTOS แยกคอร์ (`Core 1`), `IRAM_ATTR` และการแก้ปัญหา Brownout |
| `anti-hallucination-guardian` | `TeamAgents` (`anti-hallucination-guardian`) | เพิ่ม 5-Step Verification Gate, แยกข้ออ้าง Verified vs Inferred, กฎ Tick-Only Acceptance Criteria, Untrusted Data Boundary สำหรับ Datasheet/SDK/Serial Log และ Recovery ไม่เกิน 2 รอบ |
| `code-review` | `TeamAgents` (`code-review`) | ตรวจ Agreement ข้ามขอบเขต (`pinout.yaml` / `board_config.h` / ISR / DMA / บัส / Power Margin), 5-Element Refutation Gate, Checklist 5 แกนสำหรับ Embedded และกฎการรับ Feedback แบบไร้ Fluff |
| `systematic-debugging` | `TeamAgents` (`systematic-debugging`) | บังคับสืบค้นต้นตอ 4 ขั้นตอนไล่จากล่างขึ้นบน (Power/Clock -> Bus/Isolation -> BSP/HAL -> ISR/DMA/RTOS -> App FSM), สมมติฐานเดียวต่อครั้ง และ Circuit Breaker ไม่เกิน 2 รอบ |
| `qa-verification-gate` | `TeamAgents` (`qa-automation`) | ปรับให้เข้ากับงาน Co-Design: รายงาน Passed/Failed/Did Not Run ตามจริง, ตรวจความเข้ากันได้ของสัญญา Pinout/Protocol, Adversarial Static Audit และรักษา Zero-Test Default |

> **หมายเหตุการคัดกรองจาก `TeamAgents`:** นำแนวคิดบางส่วนจาก `product-management` (ถามคำถามกระชับ 1–5 ข้อพร้อม Recommended Default และแยก Evidence vs Assumptions / In-Scope vs Out-of-Scope) และ `software-architecture` (Simplicity-First และ MADR ADR) มารวมไว้ใน `.agents/workflows/01-concept-to-spec.md` โดยตัด `backend-development` และ `frontend-development` ออกเพราะอยู่นอกโดเมนวงจรและเฟิร์มแวร์

---

## 3. สมการวิศวกรรมและผลการตรวจสอบระบบต้นแบบ (`Industrial_RS485_Controller`)

จากการรันตรวจสอบสเปกเริ่มต้น (`ESP32-S3-WROOM-1`, ระบบไฟ `24V -> 5V Buck -> 3.3V LDO`, โหลดรวม `0.42A`):

1. **การสูญเสียพลังงานความร้อนและอุณหภูมิจุดต่อของ LDO (`3.3V`)**:
   $$P_d = (V_{in} - V_{out}) \times I_{load} = (5.0 - 3.3) \times 0.42 = 0.714\text{ W}$$
   $$T_j = T_a + (P_d \times R_{\theta JA}) = 40^\circ\text{C} + (0.714 \times 65^\circ\text{C/W}) = 86.4^\circ\text{C} \le 110^\circ\text{C}\quad (\text{ผ่านเกณฑ์ปลอดภัย})$$
2. **Current Headroom Margin**:
   $$\text{Margin} = \frac{I_{\max} - I_{load}}{I_{load}} \times 100\% = \frac{1.0 - 0.42}{0.42} \times 100\% = 138.1\% \ge 40.0\%\quad (\text{ผ่านเกณฑ์ } \ge 40\%)$$
3. **การคำนวณค่าตัวต้านทาน Pull-Up บัส I2C (`400 kHz`, $C_b = 150\text{ pF}$, มาตรฐาน `UM10204`)**:
   $$R_{p(\min)} = \frac{3.3 - 0.4}{0.003} = 966.7\text{ }\Omega,\quad R_{p(\max)} = \frac{300\text{ ns}}{0.8473 \times 150\text{ pF}} = 2360.4\text{ }\Omega \implies R_{p(\text{E24})} = 1.6\text{ k}\Omega$$
"""


def main() -> int:
    report_path = export_markdown_document(
        title="รายงานสถาปัตยกรรมและการตรวจสอบระบบ Embedded & Circuit Design Agent Harness",
        markdown_content=REPORT_CONTENT,
        filename="harness_architecture_report.md",
    )

    md_files = sorted(ROOT_DIR.rglob("*.md"))
    doc_failures = []
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        res = audit_document_formatting(text, check_clean_file_gate=(md.parent.name == "output"))
        if not res["passed"]:
            doc_failures.append({"file": str(md.relative_to(ROOT_DIR)), "details": res})

    policy_checks = {}
    for rule_file in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"):
        content = (ROOT_DIR / rule_file).read_text(encoding="utf-8")
        policy_checks[rule_file] = audit_test_policy_compliance(content)

    all_policies_ok = all(v["passed"] for v in policy_checks.values())
    summary = {
        "exported_report": str(report_path),
        "audited_markdown_files": len(md_files),
        "formatting_failures": doc_failures,
        "test_policy_compliance": policy_checks,
        "all_passed": (len(doc_failures) == 0) and all_policies_ok,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
