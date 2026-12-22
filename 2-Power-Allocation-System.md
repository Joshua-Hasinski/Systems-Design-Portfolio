# 2. Dynamic Power Allocation, BMS Derating & Bus Governance

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 2** (*Battery Management Systems, EPM Zero-Static-Power Latching, Dynamic Load Shedding, HV Boost Stages*).

---

## Engineering Problem: Transient Rail Sag & Cell-Stack Misconfiguration
Multi-actuator wearable and benchtop systems combine quiet microvolt analog front-ends (`ADS1299` `24-bit` AFE) with high-di/dt pulsed loads (`1 ms` `850 nm` LED strobes, `150 V - 160 V` MEMS/electrostatic boost drivers, and BLDC phase currents). Without deterministic rail partitioning and pre-procurement BMS datasheet auditing, transient droop induces MCU brownouts or common-mode ADC noise.

### Key Design-Review & Hardware Decisions
- **Pre-Procurement BMS Cell-Stack Catch (`TI BQ76920` Hold):** Audited a proposed `2S` (`7.4 V`) `21700` pack paired with a `TI BQ76920` monitor; flagged pre-order that the `BQ76920` datasheet enforces a **`3S` (`3` to `5` series cells) minimum** to bias its internal charge-pump gate driver, preventing a board spin failure and migrating sustained packs to **`3S/4S LiFePO4`** (`9.6 V - 12.8 V`) with dedicated `LDO` analog islands.
- **Zero-Static-Power EPM Structural Holding:** Replaced continuous-duty holding solenoids (`6-12 W` continuous waste heat) with **Electro-Permanent Magnets**, shifting steady-state structural holding draw to **`0.0 W`**.
- **Priority Load-Shedding State Machine:** Continuous `INA2xx` bus current + NTC temperature telemetry arbitrates four deterministic power states (`NOMINAL_RUN` -> `THROTTLE_AUX` -> `EPM_ZERO_POWER_HOLD` -> `STO_HARDWARE_TRIP`) with `1.5 C` hysteresis to prevent relay chatter.

~~~mermaid
stateDiagram-v2
    [*] --> NOMINAL_RUN: Bus Voltage >= 9.6V and Temp below 39.0C
    NOMINAL_RUN --> THROTTLE_AUX: Peak Current above 75% Budget OR Temp >= 39.0C
    THROTTLE_AUX --> NOMINAL_RUN: Load below 60% and Temp below 37.5C (1.5C Hysteresis)
    THROTTLE_AUX --> EPM_ZERO_POWER_HOLD: Sustained Sag over 150ms OR Temp >= 40.5C
    EPM_ZERO_POWER_HOLD --> STO_HARDWARE_TRIP: Temp >= 41.5C OR Phase Spike >= 20.0A
    NOMINAL_RUN --> STO_HARDWARE_TRIP: Dual-Ch E-Stop OR LOTO Open
    STO_HARDWARE_TRIP --> [*]: Fault Cleared + Rising-Edge Manual Reset
~~~

---

## Companion Verification Code
- Run [verify_isolation_and_bms_derating.py](./Electrical-DFMEA-and-Isolation-Audit/verify_isolation_and_bms_derating.py) to execute the automated BMS cell-count and single-fault HV current-limit unit tests.
