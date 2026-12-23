# Deterministic Multi-Rate Telemetry Fusion & Anti-Poisoning Edge ETL

**Target Roles:** OT Systems Analyst, Test Automation Technician, Data Engineering / Operations Specialist  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 3** (*PTPv2 `CLOCK_TAI`, ZeroMQ Ring Buffers*) & **Section 10** (*Cloudflare D1 Edge SQL, Parquet Schema Governance, Linux Watchdogs*).

---

## 1. Architecture: Bridging Sub-Millisecond Local Telemetry & Production SQL Pipelines
This module implements two core data-integrity patterns shared across local multi-rate hardware telemetry buses and production B2B SQL pipelines ([summitb2bdata.com](https://summitb2bdata.com)):

1. **Bounded-Memory `O(1)` Bipartite Temporal Matching (`+-25.0 ms`):** Matches high-rate outbound optical/actuator trigger events (`120 Hz - 1000 Hz`) with asynchronous sensor returns using monotonic `CLOCK_TAI` nanosecond timestamps inside fixed-capacity `collections.deque` ring buffers—maintaining bounded RAM usage and microsecond lookup latency.
2. **Cryptographic Schema & Provenance Gate:** Enforces a strict partition between synthetic digital-twin fault-injection streams (`SYNTHETIC_SEED`) and physical hardware/registry captures (`PRODUCTION_GOLD`) so simulated test runs do not contaminate production SQLite, Apache Parquet, or Cloudflare D1 tables.

~~~mermaid
flowchart LR
    A["Hardware Stream (CLOCK_TAI) 1000 Hz Bridge DAQ / 120 Hz Optical"] --> RB["Fixed-Capacity Ring Buffer (+-25.0 ms Bipartite Matcher)"]
    B["PyBullet Digital Twin (SYNTHETIC_SEED)"] --> RB
    RB --> GATE{"Provenance & Staleness Gate"}
    GATE -->|PRODUCTION_GOLD + SHA-256 UID| D1["Production SQLite / Parquet & Cloudflare D1 Edge SQL"]
    GATE -->|SYNTHETIC_SEED or Delay over 25ms| SANDBOX["Isolated V&V Test Log (Zero Production Contamination)"]
~~~

---

## 2. Run the Self-Test & Latency Benchmark
~~~bash
python3 bipartite_ring_buffer_guard.py
~~~
