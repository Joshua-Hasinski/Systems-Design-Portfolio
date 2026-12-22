# Pre-Procurement Electrical DFMEA & IEC 60601-1 Galvanic Isolation Audit

**Target Roles:** Electrical Test Technician, Switchgear / Controls Quality Inspector, Lab Metrology & V&V Technician  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 2** (*Galvanic Isolation, 24-Bit AFEs, BMS Derating*) & **Section 9** (*Pre-Procurement IC Datasheet Auditing*).

---

## 1. Pre-Procurement Datasheet Design-Review Hold Ledger (`DEP` Catches)
Before ordering PCBs or benchtop test assemblies, every IC and power stage is audited against manufacturer datasheets for cell-stack UVLO traps, bus address collisions, single-fault leakage hazards, and fail-deadly GPIO assumptions:

| Hold ID | Subsystem & Candidate MPN | Failure Mode Caught Pre-Procurement | Datasheet / Standard Constraint | Verified Hardware Remediation |
| :---: | :--- | :--- | :--- | :--- |
| **`DEP-01`** | `2S` (`7.4 V`) Pack + **`TI BQ76920`** BMS | Internal charge-pump gate driver fails to bias under `2S` voltage | `BQ76920` datasheet enforces **`3S-5S` (`6.0-25 V`)** minimum stack | Migrated sustained packs to **`3S/4S LiFePO4`** (`9.6-12.8 V`) / dedicated `2S` protector |
| **`DEP-02`** | Dual **`TI OPT3001`** Lux + Software `40 Hz` IR | Hard `I2C` bus lockup at `0x44` + `+-4 ms` OS scheduling jitter on `40 Hz` carrier | `OPT3001` defaults to `0x44` (`ADDR=GND`); carrier demod requires sub-`0.2 ms` jitter | Strapped `0x44` (`GND`) / `0x45` (`VDD`) behind **`TCA9548A`** + **`PCA9685PW`** hardware PWM |
| **`DEP-03`** | **`TI ADS1299`** `24-Bit` AFE on Raw USB `5 V` | `60 Hz` mains ground loop saturates microvolt PGA & fails dielectric Hi-Pot | **`IEC 60601-1` `2x MOPP`** (`50 uA` max single-fault DC leakage, `>=4 kV` barrier) | Inserted **`ADI ADuM4165BRIZ`** (`5 kVrms` USB isolator) + `<2 pF` isolated DC-DC + driven shield |
| **`DEP-04`** | `0 V = Safe` GPIO E-Stop on **`160 V` / `BLDC`** | Severed control wire or MCU brownout leaves actuator armed (**Fail-Deadly**) | **`ISO 13849`** fail-safe de-energize-to-trip & single-component short immunity | `24 V` active-high dual-channel NC loop (**`Pilz PNOZ s3`**) + `3x 5.1 MOhm` series HV limiter |

---

## 2. Single-Fault High-Voltage Leakage Verification (`160 V` Boost Rail)
For electrostatic/MEMS boost stages (`160.0 V DC`), touch-current limiting uses **three series-redundant `5.1 MOhm` high-voltage resistors** (`15.3 MOhm` total) rather than a single resistor:
- **Nominal Barrier Current:** `160.0 V / 15.3 MOhm = 10.46 uA` (below `12.0 uA` internal design guard).
- **Single-Resistor Short-Circuit Fault (`2 x 5.1 MOhm = 10.2 MOhm` remaining):** `160.0 V / 10.2 MOhm = 15.69 uA` (more than `3x` below the `50.0 uA` `IEC 60601-1` Type BF single-fault DC ceiling).

~~~mermaid
flowchart LR
    USB["Host PC USB 5V (Mains Reference)"] ===|5 kVrms Reinforced Barrier| ADUM["ADI ADuM4165BRIZ + Isolated DC-DC"]
    ADUM --> AFE["TI ADS1299 24-Bit AFE + Driven-Shield Guard"]
    HV["160V DC Boost Stage"] --> R1["R1: 5.1 MOhm HV"] --> R2["R2: 5.1 MOhm HV"] --> R3["R3: 5.1 MOhm HV"]
    R3 -->|10.46 uA Nom / 15.69 uA 1-Short Fault| LOAD["Isolated Capacitive Load (50 uA IEC 60601-1 Ceiling)"]
~~~

---

## 3. Run the Automated Electrical V&V Test Suite
~~~bash
python3 verify_isolation_and_bms_derating.py
~~~
