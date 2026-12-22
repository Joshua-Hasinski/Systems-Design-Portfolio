# 4. Pre-Procurement DFMEA, Tribology & Lifecycle Stress Auditing

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 5** (*Tribology, Friction Damping & BWUC Fatigue*), **Section 6** (*Polymers & Fluoropolymers*), and **Section 9** (*DFMEA, Datasheet Auditing & HIL Testing*).

---

## Engineering Problem: Catching Silicon & Material Failures Before Cutting Metal
In capital-constrained hardware R&D and industrial equipment maintenance, discovering an IC voltage mismatch, elastomer seal swell, or cyclic cable-fatigue failure *after* ordering parts wastes weeks of lead time. Every subsystem undergoes a two-gate **Pre-Procurement DFMEA & Tribological Audit** prior to BOM release:

### 1. Electronic & Electro-Mechanical Datasheet Verification (`DEP` Hold Ledger)
Every IC, connector, and power stage is cross-checked against manufacturer absolute-maximum ratings, UVLO thresholds, pin-mux tables, and single-fault failure modes:
- **Single-Component Short Immunity on `160 V` Boost Rails:** Rather than relying on a single current-limiting resistor across a `160.0 V DC` piezo/electrostatic rail, three HV-rated `5.1 MOhm` resistors are placed in series (`15.3 MOhm` total -> **`10.46 uA`** nominal barrier current, below our `12.0 uA` internal design guard). Under a worst-case single-resistor short-circuit fault (`2 x 5.1 MOhm = 10.2 MOhm` remaining), fault current stays clamped at **`15.69 uA`**—more than `3x` below the **`50.0 uA`** `IEC 60601-1` Type BF single-fault DC ceiling.

### 2. Contact Mechanics, Elastomer Compatibility & Cyclic Wear (`BWUC`)
- **Solvent & Washdown Seal Selection:** Standard nitrile (`NBR`) and general-purpose silicone (`VMQ`) O-rings swell or lose durometer under recurring isopropyl alcohol (`IPA`) wipe-downs and industrial lubricants. High-service dry-break interfaces specify **`FKM` (`Viton`)** or **`FFKM` (`Kalrez`)** face seals compressed to **`22.5%` gland squeeze** (`AS568-028`: `1.78 mm` cross-section in a `1.38 mm` machined gland) paired with low-friction **`ePTFE`** slip liners.
- **Ergonomic Contact-Pressure Distribution:** Continuous wearable support pads distribute mechanical loads below **`32 mmHg` (`4.27 kPa`)**, preventing localized capillary pinch during multi-hour operating shifts.

~~~mermaid
flowchart LR
    BOM["Candidate MPN & Material BOM (170+ Line Items)"] --> G1{"Gate 1: Electrical DFMEA (UVLO, I2C Mux, 2x MOPP)"}
    G1 -->|Mismatch Caught| HOLD["DEP Design-Review Hold Log (47 Legacy Modes Blocked)"]
    G1 -->|Pass| G2{"Gate 2: Tribology & Seals (FKM Squeeze, 32 mmHg Limit, Creep)"}
    G2 -->|Mismatch Caught| HOLD
    HOLD -->|Root-Cause Redesign| BOM
    G2 -->|Verified| HIL["PyBullet / MuJoCo Digital Twin & DI Hub Benchtop Test"]
    HIL --> GOLD["Cohort 1 Approved Procurement"]
~~~

---

## Companion Verification Suite
- Inspect and run [verify_isolation_and_bms_derating.py](./Electrical-DFMEA-and-Isolation-Audit/verify_isolation_and_bms_derating.py) for the automated series-resistor short-fault, BMS cell-stack, and `I2C` address-collision unit tests.
