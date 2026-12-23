# 1. Distributed Mechatronic Test-Cell Overview & Hardware Safety Invariants

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 1** (*Industrial Controls, PLC/SCADA & Functional Safety*), **Section 2** (*5 kVrms Galvanic Isolation & Mixed-Signal DAQ*), and **Section 9** (*MBSE & Interface Control*).

---

## Architectural Philosophy: Hardware-Enforced Operational Envelopes
Multi-sensor industrial inspection cells and electro-mechanical test stands fail most frequently at discipline boundaries—where firmware assumes ideal DC rails, or software polling loops attempt to police high-energy actuators. This test-cell architecture enforces **three physical invariants** in hardware before software executes an instruction:

1. **Solid-State Primary Actuation & Zero-Static-Power Fixture Holding:** Rotary/linear motion stages use frameless Brushless DC (`BLDC`) motors under Field-Oriented Control (`FOC`), paired with **Electro-Permanent Magnets (`EPMs`, Alnico-5 + NdFeB)** that latch workholding states via a sub-millisecond current pulse and hold indefinitely with **`0.0 W` passive power draw**.
2. **Hardware-Electrical Safety Cutoffs (`20 kHz` Analog Crowbar & `ISO 13849` Dual-Channel STO):** Software watchdogs are not relied upon as primary safety gates. Analog phase-current sense comparators (`20 kHz` bandwidth) and dual-channel Normally-Closed (`NC`) E-Stop / LOTO guard loops (`Pilz PNOZ s3` + CODESYS safety twin) drop motor drives into Safe-Torque-Off (`STO`) independently of OS or MCU state.
3. **Hard Thermal & Galvanic Boundaries:** Enclosed compute/drive cabinets are hardware-throttled at **`80.0 C` (`176 F`)**, operator-accessible fixture surfaces are hardware-clamped below **`41.5 C` (`106.7 F`)** via NTC comparator interlocks, and microvolt Kelvin/Wheatstone DAQ cards sit behind **`IEC 61010-1` reinforced `5 kVrms` (`ADuM4165BRIZ`)** galvanic barriers.

~~~mermaid
flowchart TB
    subgraph Field_DAQ["Multi-Rate Metrology & AFE Layer (IEC 61010-1 5 kVrms Isolated)"]
        S1["120 Hz Global-Shutter Machine Vision (OV9281 + 850nm Strobe)"]
        S2["1000 Hz 24-Bit Kelvin & Bridge DAQ (AD7124-8 + AD5941 4-Wire)"]
        S3["8 kHz Stage IMU & Piezoresistive Load Matrix (ICM-42688-P)"]
    end

    subgraph Iso_Bus["Deterministic Transport & Galvanic Barrier"]
        ISO["ADuM4165BRIZ 5 kVrms Isolation + 15.3 MOhm HV Limiter (10.46 uA Nom)"]
        SYNC["IEEE 1588 PTPv2 (CLOCK_TAI) + ZeroMQ Pub/Sub (:5001-:6504)"]
    end

    subgraph Safety_PLC["Hardware & IEC 61131-3 Safety Interlock Layer"]
        WD["20 kHz Analog Current Crowbar + 41.5 C NTC Thermal Comparator"]
        PLC["CODESYS SoftPLC + Pilz PNOZ STO (Dual-Ch E-Stop 50ms Discrepancy + R_TRIG)"]
        HMI["Ignition 8.3 Perspective HMI (OPC-UA Tag Historian & Critical Alarms)"]
    end

    subgraph Actuation["Actuation & Edge Persistence"]
        ACT["Frameless BLDC Stages + Zero-Power EPM Workholding Latches"]
        DB["Parquet / SQLite Anti-Poisoning Vault (PRODUCTION_GOLD vs SYNTHETIC_SEED)"]
    end

    S1 & S2 & S3 --> ISO --> SYNC
    SYNC --> DB
    SYNC --> PLC
    WD -->|Direct Hardware Cut-Off| ACT
    PLC -->|OPC-UA :4840 Tags & Alarms| HMI
    HMI -->|Manual R_TRIG Reset| PLC
    PLC -->|Safe-Torque-Off Enable| ACT
~~~

---

## Companion Executable Proofs in This Repository
- **Industrial Safety PLC & SCADA Twin:** [PLC-SCADA-Safety-Interlock-Cell/](./PLC-SCADA-Safety-Interlock-Cell/)
- **Galvanic Isolation & Datasheet DFMEA Suite:** [Electrical-DFMEA-and-Isolation-Audit/](./Electrical-DFMEA-and-Isolation-Audit/)
