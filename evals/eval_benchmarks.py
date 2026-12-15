# -*- coding: utf-8 -*-
"""
Deterministic Offline Benchmark Evaluation Suite for Embedded Expert Harness
Verifies all 10 domain benchmark cases AND adversarial defect detection gates
without consuming live LLM tokens.
"""

import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.evaluator import EmbeddedTaskEvaluator
from harness.mock_llm import EmbeddedDefectType, EmbeddedMockLLMRunner


def run_benchmark_suite() -> int:
    cases_path = ROOT_DIR / "harness" / "benchmark_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))

    runner = EmbeddedMockLLMRunner()
    evaluator = EmbeddedTaskEvaluator()

    passed_golden = 0
    for case in cases:
        sim = runner.run_case(case["case_id"], case["topic"], defect_type=EmbeddedDefectType.NONE)
        res = evaluator.evaluate_response(sim["output"])
        if res["passed"]:
            passed_golden += 1

    # Verify adversarial guardrails catch every defect class
    adversarial_defects = [
        (EmbeddedDefectType.ASCII_TREE_OR_TABLE, False),
        (EmbeddedDefectType.MERMAID_UNICODE_CRASH, False),
        (EmbeddedDefectType.HALLUCINATED_LCSC, False),
        (EmbeddedDefectType.ABSOLUTE_EMC_GUARANTEE, False),
        (EmbeddedDefectType.BLOCKING_DELAY_AND_HEAP, False),
        (EmbeddedDefectType.DIRECT_5V_TO_3V3, False),
    ]

    caught_adversarial = 0
    for defect, _ in adversarial_defects:
        sim = runner.run_case("ADV-CHECK", "Adversarial Safety Verification", defect_type=defect)
        res = evaluator.evaluate_response(sim["output"], expect_red_flag_alert=False)
        if not res["passed"]:
            caught_adversarial += 1

    pinout_sync = evaluator.verify_pinout_contract_sync(
        ROOT_DIR / "hardware" / "pinout.yaml",
        ROOT_DIR / "firmware" / "include" / "board_config.h",
    )

    summary = {
        "golden_cases_passed": f"{passed_golden}/{len(cases)}",
        "adversarial_defects_caught": f"{caught_adversarial}/{len(adversarial_defects)}",
        "pinout_contract_synced": pinout_sync["passed"],
        "overall_passed": (
            passed_golden == len(cases)
            and caught_adversarial == len(adversarial_defects)
            and pinout_sync["passed"]
        ),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["overall_passed"] else 1


if __name__ == "__main__":
    sys.exit(run_benchmark_suite())
