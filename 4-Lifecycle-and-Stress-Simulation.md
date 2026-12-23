# 4. Pre-Procurement DFMEA, Fluoropolymer Washdown Tribology & Flex-Fatigue Auditing

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 5** (*Tribology, Gasket Compression & Cable Harness Fatigue*), **Section 6** (*Structural Polymers & Fluoropolymers*), and **Section 9** (*DFMEA & HIL Testing*).

---

## Engineering Problem: Catching Silicon & Material Failures Before Cutting Metal
In capital-disciplined test engineering and plant maintenance, discovering a BMS UVLO latch-up, elastomer solvent swell, or dynamic cable-carrier shear failure *after* ordering hardware wastes weeks of lead time. Every assembly undergoes a two-gate **Pre-Procurement DFMEA & Tribological Audit** prior to BOM release:

### 1. Electronic & Electro-Mechanical Datasheet Hold Protocol (`DRH`)
- **Single-Component Short Immunity on `160 V` Test Rails:** Rather than relying on a single current-limiting resistor across a `160 V` piezo/capacitive bias rail, three `5.1 MOhm` HV-rated resistors are placed in series (`15.3 MOhm` total -> **`10.46 uA`** nominal current). Under a single-resistor short fault (`10.2 MOhm` remaining), fault current stays clamped at **`15.69 uA`**—more than `3x` below the **`50.0 uA`** `IEC 61010-1` single-fault DC limit.

### 2. Contact Mechanics, Elastomer Chemical Swell & Cyclic Flex Fatigue
- **Chemical Compatibility Under IPA & Quaternary-Ammonium Washdowns:** Standard nitrile (`NBR`) and silicone (`VMQ`) seals swell or embrittle under recurring isopropyl alcohol and industrial sanitizer washdowns. Quick-disconnect `IP67` cartridge flanges specify **`FKM` (`Viton`)** or **`FFKM` (`Kalrez`)** face seals compressed to **`22.5%` gland squeeze** (`AS568-028`: `1.78 mm` cross-section in a `1.38 mm` machined gland) alongside low-friction **`ePTFE`** guide sleeves.
- **Dynamic Harness Bend-Radius & Kelvin Contact Tracking:** Moving gantry harnesses enforce a `>= 10x` outer-diameter minimum bend radius with braided shield strain relief, while `24-pin` gold pogo bays monitor contact degradation via `4-wire Kelvin` milliohm trend logging prior to preventative cartridge swap.

~~~mermaid
flowchart LR
    BOM["Candidate MPN & Material BOM (170+ Line Items)"] --> G1{"Gate 1: Electrical DFMEA (UVLO, I2C Mux, 5 kVrms Hi-Pot)"}
    G1 -->|Violation Caught| Q["Design-Review Hold Ledger (Pre-Order Quarantine)"]
    G1 -->|Pass| G2{"Gate 2: Washdown & Tribology (FKM 22.5% Squeeze, 10x Bend Radius)"}
    G2 -->|Violation Caught| Q
    Q -->|Root-Cause Redesign| BOM
    G2 -->|Verified| HIL["PyBullet Digital Twin & Benchtop Smoke Test"]
    HIL --> GOLD["Approved Production BOM Release"]
~~~
