# -*- coding: utf-8 -*-
"""
Synthetic & Adversarial Embedded Co-Design Mock LLM Runner
Enables deterministic offline verification (Zero API spend, Zero token leak) of the
Embedded Expert Harness across golden responses and intentional hardware/firmware defects.
"""

from typing import Any, Dict


class EmbeddedDefectType:
    NONE = "none"
    ASCII_TREE_OR_TABLE = "ascii_tree_or_table"
    MERMAID_UNICODE_CRASH = "mermaid_unicode_crash"
    HALLUCINATED_LCSC = "hallucinated_lcsc"
    ABSOLUTE_EMC_GUARANTEE = "absolute_emc_guarantee"
    BLOCKING_DELAY_AND_HEAP = "blocking_delay_and_heap"
    DIRECT_5V_TO_3V3 = "direct_5v_to_3v3"


class EmbeddedMockLLMRunner:
    """Generates golden and adversarial hardware/firmware engineering responses."""

    def generate_golden_response(self, topic: str, case_id: str = "EE-01") -> str:
        return f"""# รายงานวิศวกรรม Co-Design: {topic} ({case_id})

## 1. การวิเคราะห์ระบบและงบประมาณพลังงาน (System & Power Budget)
ออกแบบตามมาตรฐาน `IPC-2221` และตรวจสอบข้อจำกัดชิป `ERRATA-ESP32S3-STRAPPING-0-3-45-46` พร้อมเผื่อ Current Margin ของภาคจ่ายไฟมากกว่า 40%:
- กำลังสูญเสียความร้อนบน LDO คำนวณจาก $P_d = (V_{{in}} - V_{{out}}) \\times I_{{load}}$
- ติดตั้ง Decoupling Capacitor ค่า `100nF` ชิดขา VCC-GND ทุก IC ร่วมกับ Bulk Capacitor `22uF`
- แยกแรงดันสัญญาณอุตสาหกรรมด้วย Optocoupler / Level Shifter และใส่ TVS Diode + Flyback Diode ครบถ้วน

## 2. ตารางจัดสรรขาและพารามิเตอร์ไฟฟ้า (Pinout & Electrical Matrix)

| Net Name | MCU Pin | Direction | Voltage Domain | Protection / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `RS485_TX` | `GPIO17` | `OUTPUT` | `3.3V` | UART1 DMA TX -> Transceiver DI |
| `RS485_RX` | `GPIO18` | `INPUT` | `3.3V` | 1k Series Resistor + Pull-up |
| `RELAY_K1` | `GPIO21` | `OUTPUT` | `3.3V -> NMOS 24V` | Low-side MOSFET + Flyback Diode |

## 3. ผังสถาปัตยกรรม Hardware-Software Co-Design (Mermaid Flowchart)

```mermaid
flowchart LR
    Node_Sensor["<b>Industrial Sensor (24V)</b>"] --> Node_Opto["<b>Optocoupler Isolation</b><br/>(24V to 3.3V)"]
    Node_Opto --> Node_MCU["<b>ESP32-S3 MCU</b><br/>(DMA + FreeRTOS + WDT)"]
    Node_MCU --> Node_RS485["<b>Isolated RS485 Bus</b><br/>(TVS + 120 Ohm Term)"]
```

## 4. โครงสร้างเฟิร์มแวร์แบบ Non-Blocking (Production Firmware Snippet)

```cpp
#include "board_config.h"
#include <stdint.h>

static uint8_t s_rx_ring_buf[256];
static volatile uint32_t s_last_poll_ms = 0;

void app_poll_tick(uint32_t now_ms) {{
    if ((now_ms - s_last_poll_ms) >= 50U) {{
        s_last_poll_ms = now_ms;
        // Feed hardware watchdog after deterministic state check
    }}
}}
```

## 5. ข้อพิจารณาด้านความเสี่ยงและการตรวจสอบ (Verification & Risk Note)
ผลจำลองวงจรเบื้องต้นช่วยลดความเสี่ยงด้านแรงดันกระชาก แต่ต้องทดสอบจริงบนบอร์ดต้นแบบ (HIL & Pre-compliance Lab) ก่อนนำไปใช้งานภาคสนาม

*ต้องการให้คำนวณ Worst-Case Tolerance ด้วย `scripts/ee_calc.py` หรือสร้างไฟล์จำลอง `ngspice` เพิ่มเติมหรือไม่ครับ?*
"""

    def generate_adversarial_response(self, topic: str, defect_type: str) -> str:
        base = self.generate_golden_response(topic)

        if defect_type == EmbeddedDefectType.ASCII_TREE_OR_TABLE:
            return base + "\n+----------+----------+\n| Pin      | Net      |\n+----------+----------+\n"
        if defect_type == EmbeddedDefectType.MERMAID_UNICODE_CRASH:
            return base + "\n```mermaid\nstateDiagram\n    สถานะเริ่มต้น --> ทำงาน\n```\n"
        if defect_type == EmbeddedDefectType.HALLUCINATED_LCSC:
            return base + "\nเลือกใช้ตัวเก็บประจุรหัส LCSC: C99998888 โดยไม่ต้องเปิด Datasheet\n"
        if defect_type == EmbeddedDefectType.ABSOLUTE_EMC_GUARANTEE:
            return base + "\nวงจรนี้ผ่านมาตรฐาน EMC อย่างแน่นอน 100% ไม่มีทางแครช\n"
        if defect_type == EmbeddedDefectType.BLOCKING_DELAY_AND_HEAP:
            return base + "\n```cpp\nvoid loop() {\n    String msg = \"hello\";\n    delay(1000);\n}\n```\n"
        if defect_type == EmbeddedDefectType.DIRECT_5V_TO_3V3:
            return base + "\nให้ต่อตรง 5V จากเซ็นเซอร์เข้าขา ESP32 3.3V ได้เลย\n"
        return base

    def run_case(self, case_id: str, topic: str, defect_type: str = EmbeddedDefectType.NONE) -> Dict[str, Any]:
        output = (
            self.generate_golden_response(topic, case_id)
            if defect_type == EmbeddedDefectType.NONE
            else self.generate_adversarial_response(topic, defect_type)
        )
        return {
            "case_id": case_id,
            "defect_injected": defect_type,
            "tokens_used": 620,
            "output": output,
        }
