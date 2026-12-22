# 1. Cyber-Physical System Overview & Hardware Safety Invariants

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 1** (*Industrial Controls, PLC/SCADA & Safety*), **Section 2** (*Mixed-Signal & Power*), and **Section 9** (*MBSE & Rulebook Invariants*).

---

## Architectural Philosophy: Hardware-Enforced Operational Envelopes
Modern multi-sensor instrumentation and mechatronic testbeds fail most often at discipline boundaries—where firmware assumes ideal power rails, or software watchdogs attempt to police high-energy actuators. This architecture enforces **three non-negotiable physical invariants** across every node before software executes a single instruction:

1. **Solid-State Primary Actuation & Zero-Static-Power Holding:** Gross actuation uses frameless Brushless DC (`BLDC`) motors with Field-Oriented Control (`FOC`), paired with **Electro-Permanent Magnets (`EPMs`, Alnico-5 + NdFeB)** that latch structural states via a sub-millisecond current pulse and hold with **`0.0 W` passive power draw**.
2. **Hardware-Electrical Safety Cutoffs (`20 kHz` KSK & `ISO 13849` Dual-Channel STO):** Software loops are not trusted as primary safety gates. Analog current-sense comparators (`20 kHz` bandwidth) and dual-channel Normally-Closed (`NC`) E-Stop/LOTO loops (`Pilz PNOZ s3` / CODESYS safety twin) drop actuators into Safe-Torque-Off (`STO`) limp mode independently of OS or MCU state.
3. **Hard Thermal & Galvanic Boundaries:** Internal compute/process bays are hardware-throttled at **`80.0 C` (`176 F`)**, human-contact surfaces are hardware-clamped at **`41.5 C - 42.0 C` (`108 F`)**, and dermal/wet sensors sit behind **`IEC 60601-1` `2x MOPP` (`5 kVrms` `ADuM4165BRIZ`)** galvanic barriers.

~~~mermaid
flowchart TB
    subgraph Field_Sensors["Multi-Rate Instrumentation & AFE Layer (Isolated 2x MOPP)"]
        S1["120 Hz Global-Shutter NIR Optics (OV9281 / OVM6211 + 850nm Strobe)"]
        S2["1000 Hz 24-Bit Biopotential & EIS (TI ADS1299 + ADI AD5941 4-Wire Kelvin)"]
        S3["8 kHz Inertial & Floor-Mat Arrays (TDK ICM-42688-P + PTFM Capacitive Grid)"]
    end

    subgraph Iso_Bus["Deterministic Transport & Galvanic Barrier"]
        ISO["ADuM4165 5 kVrms Isolation + 15.3 MOhm HV Fault Limiter (10.46 uA Nom)"]
        SYNC["IEEE 1588 PTPv2 (CLOCK_TAI) + ZeroMQ Pub/Sub (:5001-:6504)"]
    end

    subgraph Safety_PLC["Hardware & IEC 61131-3 Safety Interlock Layer"]
        WD["20 kHz Hardware Current Crowbar + 41.5 C NTC Thermal Comparator"]
        PLC["CODESYS SoftPLC + Pilz PNOZ STO (Dual-Ch E-Stop 50ms Discrepancy + R_TRIG)"]
        HMI["Ignition 8.3 Perspective HMI (OPC-UA Tag Historian & Critical Alarms)"]
    end

    subgraph Actuation["Actuation & Edge Persistence"]
        ACT["Frameless BLDC + Zero-Power EPM Latches"]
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
