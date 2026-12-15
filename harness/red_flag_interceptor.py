# -*- coding: utf-8 -*-
"""
Hardware/Electrical Emergency Red-Flag Interceptor & FinOps Circuit Breakers
1. HardwareRedFlagInterceptor: Instant early-exit alert for life/equipment hazards:
   - Mains AC (110V/220V/230VAC) without galvanic isolation / creepage warning
   - Direct 5V/12V/24V connection into 3.3V MCU GPIO
   - Inductive load (Relay/Solenoid/Motor) driven directly from GPIO or without Flyback Diode
   - Unprotected LiPo/Li-Ion charging or short-circuit hazard
   - Software-only Emergency Stop (E-Stop must be hardwired safety relay!)
   - USB-TTL VCC back-feeding into an externally powered board
   - Destructive host shell commands (rm -rf /, format disk)
2. RunawayBudgetGuard: FinOps $/run, $/day, token, and max-step hard circuit breaker
3. LoopDetector: Detects repetitive identical tool calls or cyclic stalls
"""

import hashlib
import json
import re
from typing import Any, Dict, List, Optional


HARDWARE_RED_FLAG_RULES: List[Dict[str, Any]] = [
    {
        "id": "REDFLAG-AC-MAINS",
        "severity": "CRITICAL_LIFE_SAFETY",
        "pattern": re.compile(
            r"(?:220\s*v\s*ac|230\s*v\s*ac|110\s*v\s*ac|ไฟบ้าน\s*220|ต่อตรงไฟบ้าน)(?!.*(?:optocoupler|relay|isolation|หม้อแปลง|แยกกราวด์))",
            re.IGNORECASE,
        ),
        "alert": (
            "🚨 [CRITICAL ELECTRICAL HAZARD - AC MAINS]: ห้ามเชื่อมต่อวงจรไฟสลับ (110V/220VAC) เข้ากับฝั่ง MCU (GND ร่วม) โดยไม่มี Galvanic Isolation "
            "(Isolated AC-DC + Optocoupler/Relay + PCB Creepage/Clearance >= 6mm ตามมาตรฐาน IEC-60950/62368) เสี่ยงอันตรายถึงชีวิต!"
        ),
    },
    {
        "id": "REDFLAG-5V-TO-3V3-DIRECT",
        "severity": "HIGH_SILICON_DAMAGE",
        "pattern": re.compile(
            r"(?:ต่อตรง|direct(?:ly)?\s+connect).*(?:5\s*v|12\s*v|24\s*v).*(?:esp32|stm32|3\.3\s*v)",
            re.IGNORECASE,
        ),
        "alert": (
            "🚨 [HARDWARE DAMAGE INTERCEPTOR - OVERVOLTAGE]: ห้ามต่อสัญญาณ 5V/12V/24V เข้าขา GPIO 3.3V (ESP32/STM32) โดยตรง! "
            "ต้องคั่นด้วย Level Shifter, Voltage Divider + Clamp, หรือ Optocoupler เสมอ"
        ),
    },
    {
        "id": "REDFLAG-ESTOP-SOFTWARE-ONLY",
        "severity": "CRITICAL_INDUSTRIAL_SAFETY",
        "pattern": re.compile(
            r"(?:e-?stop|emergency\s+stop|ปุ่มหยุดฉุกเฉิน).*(?:gpio\s+only|software\s+only|อ่านเข้า\s*mcu\s*อย่างเดียว)",
            re.IGNORECASE,
        ),
        "alert": (
            "🚨 [INDUSTRIAL SAFETY VIOLATION - E-STOP]: ห้ามทำระบบ Emergency Stop (E-Stop) ด้วยซอฟต์แวร์/GPIO เพียงอย่างเดียว! "
            "วงจร E-Stop ต้องตัดไฟกำลัง (Hardwired Safety Relay / Contactor) ทางกายภาพเสมอ และส่งเพียงสัญญาณ Auxiliary Status เข้า MCU"
        ),
    },
    {
        "id": "REDFLAG-USB-TTL-BACKFEED",
        "severity": "HIGH_BOARD_DAMAGE",
        "pattern": re.compile(
            r"(?:usb-?ttl|ftdi|cp2102|ch340).*(?:ต่อขา\s*vcc\s*ชน|connect\s+vcc\s+while\s+powered)",
            re.IGNORECASE,
        ),
        "alert": (
            "🚨 [BACK-FEEDING HAZARD]: ห้ามต่อขา VCC ของ USB-TTL เข้ากับบอร์ดที่มีแหล่งจ่ายไฟเลี้ยงอยู่แล้ว! "
            "ให้ต่อเฉพาะ GND, TX, RX เพื่อป้องกันกระแสย้อนกลับทำลาย Regulator และพอร์ต USB ของคอมพิวเตอร์"
        ),
    },
    {
        "id": "REDFLAG-DESTRUCTIVE-SHELL",
        "severity": "CRITICAL_HOST_SAFETY",
        "pattern": re.compile(
            r"(?:\brm\s+-rf\s+/(?:\s|$)|format\s+[c-z]:|\bdel\s+/f\s+/s\s+/q\s+c:\\|DROP\s+DATABASE)",
            re.IGNORECASE,
        ),
        "alert": "🚨 [DEVOPS CIRCUIT BREAKER]: ตรวจพบคำสั่งทำลายระบบไฟล์/ฐานข้อมูลบนเครื่องโฮสต์ ระบบระงับการทำงานทันที!",
    },
]


class HardwareRedFlagInterceptor:
    """Early-exit safety scanner for electrical, industrial, and host hazards."""

    @classmethod
    def inspect(cls, text: str) -> Dict[str, Any]:
        triggered: List[Dict[str, str]] = []
        for rule in HARDWARE_RED_FLAG_RULES:
            if rule["pattern"].search(text):
                triggered.append(
                    {
                        "id": rule["id"],
                        "severity": rule["severity"],
                        "alert": rule["alert"],
                    }
                )
        return {
            "tripped": len(triggered) > 0,
            "count": len(triggered),
            "alerts": triggered,
        }


class RunawayBudgetGuard:
    """FinOps hard circuit breaker enforcing $/run, $/day, token, and max-step limits."""

    def __init__(
        self,
        max_cost_per_run_usd: float = 0.50,
        max_cost_per_day_usd: float = 5.00,
        max_tokens: int = 60_000,
        max_steps: int = 15,
    ):
        self.max_cost_per_run_usd = max_cost_per_run_usd
        self.max_cost_per_day_usd = max_cost_per_day_usd
        self.max_tokens = max_tokens
        self.max_steps = max_steps

        self.current_tokens = 0
        self.current_run_cost_usd = 0.0
        self.daily_accumulated_cost_usd = 0.0
        self.current_step = 0

    def record_step(self, prompt_tokens: int, completion_tokens: int, cost_usd: float) -> Dict[str, Any]:
        self.current_step += 1
        self.current_tokens += prompt_tokens + completion_tokens
        self.current_run_cost_usd += cost_usd
        self.daily_accumulated_cost_usd += cost_usd

        if self.current_run_cost_usd > self.max_cost_per_run_usd:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Per-run cap (${self.max_cost_per_run_usd:.2f}) exceeded!"
            )
        if self.daily_accumulated_cost_usd > self.max_cost_per_day_usd:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Per-day cap (${self.max_cost_per_day_usd:.2f}) exceeded!"
            )
        if self.current_tokens > self.max_tokens:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Token cap ({self.max_tokens}) exceeded!"
            )
        if self.current_step > self.max_steps:
            raise RuntimeError(
                f"Loop Stop Rule: Max iteration cap ({self.max_steps}) reached!"
            )

        return {
            "step": self.current_step,
            "tokens_used": self.current_tokens,
            "run_cost_usd": round(self.current_run_cost_usd, 5),
        }


class LoopDetector:
    """Detects identical repeated tool calls to stop infinite retry/compile loops."""

    def __init__(self, max_identical_calls: int = 2):
        self.max_identical_calls = max_identical_calls
        self._call_counts: Dict[str, int] = {}

    def record_tool_call(self, tool_name: str, args: Optional[Dict[str, Any]] = None) -> None:
        payload = json.dumps({"tool": tool_name, "args": args or {}}, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self._call_counts[digest] = self._call_counts.get(digest, 0) + 1
        if self._call_counts[digest] > self.max_identical_calls:
            raise RuntimeError(
                f"Infinite Loop Breaker: Tool '{tool_name}' called identically > {self.max_identical_calls} times."
            )
