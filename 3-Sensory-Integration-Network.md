# 3. High-Speed Automated Optical Inspection (AOI) & PTPv2 Multi-Rate Telemetry Bus

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 3** (*IEEE 1588 PTPv2, ZeroMQ Pub/Sub, Multi-Rate Ring Buffers, SPI/I2C Multiplexing*), **Section 4** (*Optical Metrology*), and **Section 8** (*DSP & Inertial Fusion*).

---

## Engineering Problem: Asynchronous Jitter & Cross-Modal Staleness in Multi-Sensor Inspection
Synchronizing `120 Hz` global-shutter machine-vision cameras (`OV9281` / `OVM6211`), `1000 Hz` `24-bit` Wheatstone load-cell & bridge strain streams (`AD7124-8`), `8 kHz` `6-axis` stage vibration/kinematics (`ICM-42688-P`), and `40 Hz` modulated optical-fiducial returns fails under naive blocking queues: frame-processing spikes starve `1 kHz` vibration baselines, while OS wall-clock steps (`CLOCK_REALTIME` NTP jumps) corrupt velocity derivatives.

### Deterministic Bus & Timing Architecture
1. **Monotonic `CLOCK_TAI` / `IEEE 1588 PTPv2` Hardware Stamping:** Every sample is timestamped at hardware ingress (`DRDY` interrupt / crystal-synced stereo MIPI strobe trigger) using atomic `CLOCK_TAI` nanosecond integers—unaffected by leap-second or NTP clock adjustments.
2. **Hardware Offload of Carrier Timing (`PCA9685PW` + `TCA9548A`):** Resolved `0x44` `I2C` address collisions across dual `OPT3001` ambient-lux sensors via `ADDR` pin strapping (`0x44` / `0x45`) behind a `TCA9548A` multiplexer and offloaded `40 Hz` `OPV380` VCSEL fiducial strobe modulation from Linux user-space timers to dedicated `PCA9685PW` hardware PWM registers.
3. **Non-Blocking Bipartite Window Matcher (`+-25.0 ms`) & Anti-Poisoning Vault:** Fixed-capacity ring buffers pair outbound optical strobe triggers (`:5005`) with optical-fiducial returns (`:6504`) inside a strict `+-25.0 ms` causal window while tagging simulated digital-twin frames (`SYNTHETIC_SEED`) so fault-injection tests do not contaminate production Parquet/SQLite QA ledgers (`PRODUCTION_GOLD`).

~~~mermaid
sequenceDiagram
    participant CAM as OV9281 Global-Shutter AOI (120 Hz)
    participant DAQ as 24-Bit Bridge Strain DAQ (1000 Hz)
    participant PWM as PCA9685 40Hz VCSEL Strobe (:5005)
    participant ZMQ as ZeroMQ Ring-Buffer Bus (CLOCK_TAI)
    participant VAL as Anti-Poisoning Schema Gate

    DAQ->>ZMQ: DRDY SPI Burst (1.0 ms period, 60 Hz notch + baseline scrub)
    CAM->>ZMQ: Crystal-Synced Global Shutter Frame (8.33 ms period)
    ZMQ->>PWM: Fiducial Target Triangulated -> Fire Class-1 850nm Strobe
    PWM-->>ZMQ: Modulated Backscatter Return on :6504 (5..12 ms latency)
    Note over ZMQ: Bipartite Temporal Matcher verifies abs(t_hit - t_fire) within 25 ms
    ZMQ->>VAL: Emit Validated Inspection Frame + Provenance Enum
    VAL->>VAL: Quarantine SYNTHETIC_SEED / Commit PRODUCTION_GOLD to Parquet
~~~

---

## Companion Executable Benchmark
- Execute [bipartite_ring_buffer_guard.py](./Deterministic-Telemetry-and-Edge-ETL/bipartite_ring_buffer_guard.py) to benchmark sub-millisecond bipartite matching and schema anti-poisoning quarantine in pure Python.
