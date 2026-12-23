# 2. Industrial DC Bus Governance, LiFePO4 BMS Derating & Priority Load Shedding

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 2** (*Battery Management Systems, EPM Zero-Static-Power Latching, Dynamic Load Shedding, HV Boost Stages*).

---

## Engineering Problem: Transient Rail Sag & BMS Cell-Stack Misconfiguration on Portable/Backup Test Stands
Industrial metrology carts and uninterruptible DC instrument enclosures combine quiet microvolt analog front-ends (`24-bit` `AD7124-8` / `ADS1256` bridge DAQ) with high-`di/dt` pulsed loads (`1 ms` `850 nm` machine-vision LED strobes, `150 V - 160 V` piezo/capacitive test drivers, and `BLDC` actuator bursts). Without deterministic rail partitioning and pre-procurement BMS datasheet verification, transient droop induces controller brownouts or common-mode ADC noise.

### Key Design-Review & Hardware Decisions
- **Pre-Procurement BMS Cell-Stack Catch (`TI BQ76920` Hold `DRH-01`):** Audited a candidate `2S` (`7.4 V`) `21700` backup pack paired with a `TI BQ76920` battery monitor; caught pre-order that the `BQ76920` datasheet requires a **`3S` (`3` to `5` series cells, `6.0 V - 25.0 V`) minimum** to bias its internal high-side charge-pump gate driver, preventing a dead-on-arrival PCB spin and standardizing backup buses on **`4S LiFePO4`** (`12.8 V` nominal) with isolated ultra-low-noise `LDO` analog islands.
- **Zero-Static-Power EPM Fixture Holding:** Replaced continuous-duty holding solenoids (`6-12 W` continuous heat load inside sealed `IP67` enclosures) with **Electro-Permanent Magnets**, dropping steady-state clamping draw to **`0.0 W`**.
- **Deterministic Load-Shedding State Machine:** Continuous `INA226` bus-current and NTC enclosure-temperature telemetry arbitrates four deterministic power states (`NOMINAL_RUN` -> `THROTTLE_AUX` -> `EPM_ZERO_POWER_HOLD` -> `STO_HARDWARE_TRIP`) with `1.5 C` hysteresis to prevent contactor chatter.

~~~mermaid
stateDiagram-v2
    [*] --> NOMINAL_RUN: Bus Voltage >= 11.2V and Temp below 39.0C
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
