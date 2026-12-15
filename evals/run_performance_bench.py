# -*- coding: utf-8 -*-
"""
Tier-0 Dual-Layer Cache Latency & Hit-Ratio Performance Benchmark
Respects Quota Guard (0 external live requests; pure local L1 RAM & L2 SQLite WAL probe).
"""

import json
from pathlib import Path
import sys
import time

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.cache import DualLayerCache, prune_component_payload


def main() -> int:
    cache = DualLayerCache()
    sample_payload = prune_component_payload(
        {
            "mpn": "TPS54302DDCR",
            "manufacturer": "Texas Instruments",
            "package": "SOT-23-6",
            "voltage_max_v": 28.0,
            "current_max_a": 3.0,
            "r_theta_ja": 115.0,
            "marketing_html_bloat": "x" * 4000,
        }
    )

    key = cache.generate_cache_key("component_db", "lookup_mpn", {"mpn": "TPS54302DDCR"})
    cache.set(key, sample_payload, tag="bom_bench", query_raw="TPS54302DDCR")

    # Measure L1 hit latency
    t0 = time.perf_counter()
    for _ in range(100):
        _ = cache.get(key)
    l1_avg_ms = ((time.perf_counter() - t0) / 100.0) * 1000.0

    # Clear L1 only to measure L2 SQLite WAL + zlib decompression latency
    cache._l1.clear()
    t1 = time.perf_counter()
    _ = cache.get(key)
    l2_ms = (time.perf_counter() - t1) * 1000.0

    report = {
        "l1_avg_latency_ms": round(l1_avg_ms, 4),
        "l2_sqlite_zlib_latency_ms": round(l2_ms, 4),
        "l1_target_under_0_2ms": l1_avg_ms < 0.2,
        "l2_target_under_5_0ms": l2_ms < 5.0,
        "stats": cache.get_stats(),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
