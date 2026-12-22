# 3. Deterministic Multi-Rate Sensor Fusion & PTPv2 Telemetry Bus

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 3** (*IEEE 1588 PTPv2, ZeroMQ Pub/Sub, Multi-Rate Ring Buffers, SPI/I2C Multiplexing*), **Section 4** (*850nm Global-Shutter Optics*), and **Section 8** (*DSP & Inertial Fusion*).

---

## Engineering Problem: Asynchronous Jitter & Cross-Modal Staleness
Fusing `120 Hz` global-shutter ocular frames (`OV9281`), `1000 Hz` `24-bit` dry-electrode myoelectric streams (`ADS1299` / `ADS1294`), `8 kHz` cranial `6-axis` IMU kinematics (`ICM-42688-P`), and `40 Hz` optical-transponder backscatter hits fails if processed via naive blocking queues: slow camera frames starve `1 kHz` `sEMG` artifact cancellation, while OS wall-clock jitter (`CLOCK_REALTIME` NTP jumps) corrupts velocity derivatives.

### Deterministic Bus & Timing Architecture
1. **Monotonic `CLOCK_TAI` / `IEEE 1588 PTPv2` Stamping:** Every packet is stamped at hardware ingress (`DRDY` interrupt / crystal-synced stereo MIPI trigger) using atomic `CLOCK_TAI` nanosecond integers—immune to leap-second or NTP step adjustments.
2. **Hardware Offload of Carrier Timing (`PCA9685PW` + `TCA9548A`):** Resolved `0x44` `I2C` address collisions across dual `OPT3001` photopic lux sensors via `ADDR` pin strapping (`0x44` / `0x45`) and offloaded `40 Hz` lateral `OPV380` VCSEL modulation from Linux user-space timers to dedicated `PCA9685PW` hardware PWM registers.
3. **Non-Blocking Bipartite Window Matcher (`+-25.0 ms`) & Anti-Poisoning Vault:** Fixed-capacity ring buffers pair outbound optical events (`:5005`) with transponder hash returns (`:6504`) inside a strict `+-25.0 ms` causal window while tagging synthetic digital-twin frames (`SYNTHETIC_SEED`) so simulation data does not contaminate production Parquet/SQLite baselines (`PRODUCTION_GOLD`).

~~~mermaid
sequenceDiagram
    participant CAM as OV9281 Stereo IR (120 Hz)
    participant EMG as ADS1299 24-Bit sEMG (1000 Hz)
    participant PWM as PCA9685 40Hz VCSEL / MEMS (:5005)
    participant ZMQ as ZeroMQ Ring-Buffer Bus (CLOCK_TAI)
    participant VAL as Anti-Poisoning Schema Gate

    EMG->>ZMQ: DRDY SPI Burst (1.0 ms period, -400 uV dipole scrub)
    CAM->>ZMQ: Crystal-Synced Global Shutter Frame (8.33 ms period)
    ZMQ->>PWM: Vergence Ray Triangulated -> Fire Class-1 850nm Pulse
    PWM-->>ZMQ: Backscatter Return on :6504 (5..12 ms latency)
    Note over ZMQ: Bipartite Temporal Matcher verifies abs(t_hit - t_fire) within 25 ms
    ZMQ->>VAL: Emit Validated Telemetry Frame + Provenance Enum
    VAL->>VAL: Quarantine SYNTHETIC_SEED / Commit PRODUCTION_GOLD to Parquet
~~~

---

## Companion Executable Benchmark
- Execute [bipartite_ring_buffer_guard.py](./Deterministic-Telemetry-and-Edge-ETL/bipartite_ring_buffer_guard.py) to benchmark sub-millisecond bipartite matching and schema anti-poisoning quarantine in pure Python.
