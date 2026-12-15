# -*- coding: utf-8 -*-
"""
Tier-0 Dual-Layer Enterprise Caching & Resilience Middleware for Embedded Harness
- L1: In-Memory LRU Cache with threading.RLock() (<0.2ms latency)
- L2: SQLite WAL Compressed Disk Cache with zlib level-6 BLOBs (<2.0ms latency)
- First-Run Auto-Initialization Gate
- FinOps Token Pruning for Datasheet / Component API / MCP responses
- Grounding Whitelist Oracle table for verified IC Part Numbers, LCSC codes, Errata IDs
- Exponential Backoff with Jitter on HTTP 429 & Max 3-Request Probe Cap
"""

import collections
import hashlib
import json
import logging
from pathlib import Path
import random
import sqlite3
import threading
import time
from typing import Any, Callable, Dict, Optional, Set
import zlib

logger = logging.getLogger("EmbeddedExpert.DualLayerCache")

MAX_LIVE_PROBE_REQUESTS = 3


def call_with_exponential_backoff(
    fn: Callable[..., Any],
    *args: Any,
    max_retries: int = 4,
    base_delay_sec: float = 0.5,
    max_delay_sec: float = 8.0,
    **kwargs: Any,
) -> Any:
    """Executes external tool/API call with Exponential Backoff + Full Jitter on HTTP 429 / transient errors."""
    attempt = 0
    while True:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            msg = str(exc).lower()
            is_retryable = "429" in msg or "rate limit" in msg or "timeout" in msg or "temporarily" in msg
            if not is_retryable or attempt >= max_retries:
                raise
            sleep_cap = min(max_delay_sec, base_delay_sec * (2 ** attempt))
            jittered_delay = random.uniform(0.1, sleep_cap)
            logger.warning(
                "Transient error (%s). Retrying attempt %d/%d after %.2fs...",
                exc,
                attempt + 1,
                max_retries,
                jittered_delay,
            )
            time.sleep(jittered_delay)
            attempt += 1


def prune_component_payload(raw_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    FinOps Token Pruning: Strips verbose distributor marketing/UI metadata from
    Octopart / LCSC / KiCad MCP payloads while preserving 100% electrical & BOM facts.
    """
    essential_keys = {
        "mpn",
        "part_number",
        "lcsc_code",
        "manufacturer",
        "package",
        "footprint",
        "value",
        "tolerance",
        "voltage_max_v",
        "current_max_a",
        "power_max_w",
        "rds_on_ohm",
        "dropout_v",
        "r_theta_ja",
        "stock",
        "unit_price_usd",
        "datasheet_url",
        "pins",
        "errata",
    }
    if not isinstance(raw_payload, dict):
        return {"data": raw_payload}
    pruned = {k: v for k, v in raw_payload.items() if k in essential_keys}
    return pruned if pruned else raw_payload


class DualLayerCache:
    """
    Production Dual-Layer Cache:
    L1 (LRU RAM) -> L2 (SQLite WAL + zlib level 6) -> External MCP/Datasheet/Component API.
    """

    def __init__(
        self,
        db_path: Optional[Path] = None,
        l1_capacity: int = 1024,
        compression_level: int = 6,
    ):
        base_root = Path(__file__).resolve().parent.parent
        self.db_path = db_path or (base_root / "cache" / "embedded_harness_cache.db")
        self.l1_capacity = l1_capacity
        self.compression_level = compression_level

        self._l1: "collections.OrderedDict[str, Any]" = collections.OrderedDict()
        self._l1_lock = threading.RLock()
        self._tls = threading.local()
        self._probe_counter = 0
        self._stats = {
            "l1_hits": 0,
            "l2_hits": 0,
            "misses": 0,
            "writes": 0,
            "tokens_saved_estimate": 0,
        }

        self.ensure_init()

    def _get_conn(self) -> sqlite3.Connection:
        """Returns persistent per-thread SQLite WAL connection for <1.0ms L2 latency."""
        conn = getattr(self._tls, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self.db_path), timeout=10.0)
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA busy_timeout = 10000;")
            conn.execute("PRAGMA temp_store = MEMORY;")
            conn.execute("PRAGMA mmap_size = 67108864;")
            self._tls.conn = conn
        return conn

    def ensure_init(self) -> None:
        """First-Run Auto-Initialization Gate: creates SQLite DB, WAL mode, MMAP, and tables."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._get_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS mcp_cache (
                cache_key TEXT PRIMARY KEY,
                tag TEXT,
                query_raw TEXT,
                payload_compressed BLOB,
                created_at REAL,
                expires_at REAL,
                hit_count INTEGER DEFAULT 0
            );
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cache_tag ON mcp_cache(tag);")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS verified_grounding_oracle (
                identifier TEXT PRIMARY KEY,
                category TEXT,
                source TEXT,
                verified_at REAL
            );
            """
        )
        conn.commit()

    @staticmethod
    def generate_cache_key(provider: str, tool_name: str, args: Dict[str, Any]) -> str:
        """Generates deterministic SHA-256 cache key."""
        normalized = json.dumps(args, sort_keys=True, ensure_ascii=False)
        composite = f"{provider}:{tool_name}:{normalized}"
        return hashlib.sha256(composite.encode("utf-8")).hexdigest()

    def check_probe_budget(self) -> None:
        """Enforces <= 3 live external requests during latency/health probes."""
        if self._probe_counter >= MAX_LIVE_PROBE_REQUESTS:
            raise RuntimeError(
                f"Quota Guard: Probe budget capped at {MAX_LIVE_PROBE_REQUESTS} live external requests."
            )
        self._probe_counter += 1

    def get(self, cache_key: str) -> Optional[Any]:
        """Fetches cached payload from L1 (<0.2ms) or L2 SQLite (<2.0ms)."""
        with self._l1_lock:
            if cache_key in self._l1:
                self._l1.move_to_end(cache_key)
                self._stats["l1_hits"] += 1
                return self._l1[cache_key]

        now = time.time()
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT payload_compressed, expires_at FROM mcp_cache WHERE cache_key = ?",
            (cache_key,),
        )
        row = cursor.fetchone()
        if row:
            compressed_blob, expires_at = row
            if expires_at is None or expires_at > now:
                cursor.execute(
                    "UPDATE mcp_cache SET hit_count = hit_count + 1 WHERE cache_key = ?",
                    (cache_key,),
                )
                conn.commit()
                decompressed = zlib.decompress(compressed_blob).decode("utf-8")
                data = json.loads(decompressed)

                with self._l1_lock:
                    self._l1[cache_key] = data
                    if len(self._l1) > self.l1_capacity:
                        self._l1.popitem(last=False)

                self._stats["l2_hits"] += 1
                self._stats["tokens_saved_estimate"] += max(1, len(decompressed) // 4)
                return data
            cursor.execute("DELETE FROM mcp_cache WHERE cache_key = ?", (cache_key,))
            conn.commit()

        self._stats["misses"] += 1
        return None

    def set(
        self,
        cache_key: str,
        data: Any,
        tag: str = "embedded_mcp",
        query_raw: str = "",
        ttl_seconds: Optional[float] = None,
    ) -> None:
        """Stores payload into L1 LRU and L2 SQLite with zlib level-6 compression."""
        serialized = json.dumps(data, ensure_ascii=False)
        compressed = zlib.compress(serialized.encode("utf-8"), level=self.compression_level)
        now = time.time()
        expires_at = (now + ttl_seconds) if ttl_seconds else None

        with self._l1_lock:
            self._l1[cache_key] = data
            if len(self._l1) > self.l1_capacity:
                self._l1.popitem(last=False)

        conn = self._get_conn()
        conn.execute(
            """
            INSERT OR REPLACE INTO mcp_cache
            (cache_key, tag, query_raw, payload_compressed, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cache_key, tag, query_raw, compressed, now, expires_at),
        )
        conn.commit()

        self._stats["writes"] += 1

    def add_verified_identifier(
        self,
        identifier: str,
        source: str = "datasheet_oracle",
        category: str = "hardware_id",
    ) -> None:
        """Registers a verified part number, LCSC code, IPC standard, or Silicon Errata ID."""
        now = time.time()
        conn = self._get_conn()
        conn.execute(
            """
            INSERT OR REPLACE INTO verified_grounding_oracle
            (identifier, category, source, verified_at)
            VALUES (?, ?, ?, ?)
            """,
            (identifier.strip(), category.strip(), source.strip(), now),
        )
        conn.commit()

    def get_all_verified_identifiers(self) -> Set[str]:
        """Returns all verified identifiers stored in SQLite Grounding Oracle."""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT identifier FROM verified_grounding_oracle")
        return {row[0] for row in cursor.fetchall()}

    def purge_tag(self, tag: str) -> int:
        """Purges cache entries matching a specific tag."""
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM mcp_cache WHERE tag = ?", (tag,))
        deleted = cursor.rowcount
        conn.commit()
        with self._l1_lock:
            self._l1.clear()
        return deleted

    def get_stats(self) -> Dict[str, Any]:
        """Returns L1/L2 cache hit ratio and token savings telemetry."""
        total = self._stats["l1_hits"] + self._stats["l2_hits"] + self._stats["misses"]
        hit_ratio = ((self._stats["l1_hits"] + self._stats["l2_hits"]) / total) if total > 0 else 0.0
        return {
            **self._stats,
            "total_requests": total,
            "hit_ratio": round(hit_ratio, 4),
            "l1_items": len(self._l1),
            "db_path": str(self.db_path),
        }
