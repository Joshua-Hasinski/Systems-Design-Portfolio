#!/usr/bin/env python3
"""
bipartite_ring_buffer_guard.py
Zero-dependency reference implementation & latency benchmark for:
  1. CLOCK_TAI +-25.0 ms Bipartite Multi-Rate Telemetry Ring Buffer.
  2. Production vs. Synthetic-Seed Anti-Poisoning SQLite Schema Gate.
"""

from collections import deque
from dataclasses import dataclass
import hashlib
import sqlite3
import time
from typing import Deque, Optional, Tuple


@dataclass(frozen=True)
class TelemetryEvent:
    tai_ns: int
    channel: str
    target_id: str
    value: float
    provenance: str  # "PRODUCTION_GOLD" or "SYNTHETIC_SEED"


class BipartiteTelemetryGuard:
    def __init__(self, window_ms: float = 25.0, ring_capacity: int = 512) -> None:
        self.window_ns = int(window_ms * 1_000_000)
        self.outbound_ring: Deque[TelemetryEvent] = deque(maxlen=ring_capacity)
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(
            "CREATE TABLE production_gold_ledger ("
            "uid TEXT PRIMARY KEY, tai_ns INTEGER NOT NULL, target_id TEXT NOT NULL, "
            "latency_ms REAL NOT NULL, value REAL NOT NULL)"
        )
        self.quarantined_synthetic = 0
        self.rejected_stale = 0
        self.committed_gold = 0

    def push_outbound_event(self, ev: TelemetryEvent) -> None:
        self.outbound_ring.append(ev)

    def match_and_commit_return(self, ret: TelemetryEvent) -> Tuple[str, Optional[float]]:
        best_match: Optional[TelemetryEvent] = None
        best_delta_ns = self.window_ns + 1

        for cand in reversed(self.outbound_ring):
            delta = abs(ret.tai_ns - cand.tai_ns)
            if cand.target_id == ret.target_id and delta <= self.window_ns and delta < best_delta_ns:
                best_match = cand
                best_delta_ns = delta

        if best_match is None:
            self.rejected_stale += 1
            return ("REJECTED_OUTSIDE_25MS_WINDOW", None)

        latency_ms = best_delta_ns / 1_000_000.0
        if ret.provenance != "PRODUCTION_GOLD" or best_match.provenance != "PRODUCTION_GOLD":
            self.quarantined_synthetic += 1
            return ("QUARANTINED_SYNTHETIC_SEED", latency_ms)

        uid = hashlib.sha256(f"{best_match.tai_ns}:{ret.tai_ns}:{ret.target_id}".encode()).hexdigest()[:24]
        self.conn.execute(
            "INSERT OR IGNORE INTO production_gold_ledger VALUES (?, ?, ?, ?, ?)",
            (uid, ret.tai_ns, ret.target_id, latency_ms, ret.value),
        )
        self.committed_gold += 1
        return ("COMMITTED_PRODUCTION_GOLD", latency_ms)


def run_benchmark() -> None:
    guard = BipartiteTelemetryGuard(window_ms=25.0)
    base_ns = time.monotonic_ns()
    latencies_us = []

    for i in range(2000):
        t_fire = base_ns + i * 8_333_333
        prov = "SYNTHETIC_SEED" if (i % 5 == 0) else "PRODUCTION_GOLD"
        guard.push_outbound_event(TelemetryEvent(t_fire, "OPT_5005", f"NODE_{i % 8}", 1.0, prov))

        delay_ns = 31_000_000 if (i % 10 == 9) else 7_400_000
        ret_ev = TelemetryEvent(t_fire + delay_ns, "RET_6504", f"NODE_{i % 8}", 42.0, prov)

        t0 = time.perf_counter_ns()
        guard.match_and_commit_return(ret_ev)
        latencies_us.append((time.perf_counter_ns() - t0) / 1000.0)

    latencies_us.sort()
    p50 = latencies_us[len(latencies_us) // 2]
    p99 = latencies_us[int(len(latencies_us) * 0.99)]
    row_count = guard.conn.execute("SELECT COUNT(*) FROM production_gold_ledger").fetchone()[0]

    print("[BENCHMARK] Processed 2,000 multi-rate bipartite events:")
    print(f"  Committed PRODUCTION_GOLD rows : {row_count:,} (0 synthetic leaks)")
    print(f"  Quarantined SYNTHETIC_SEED     : {guard.quarantined_synthetic:,}")
    print(f"  Rejected Stale (>25.0 ms)      : {guard.rejected_stale:,}")
    print(f"  Matcher Execution Latency      : p50 = {p50:.2f} us | p99 = {p99:.2f} us")
    assert row_count == 1400 and guard.quarantined_synthetic == 400 and guard.rejected_stale == 200


if __name__ == "__main__":
    run_benchmark()
