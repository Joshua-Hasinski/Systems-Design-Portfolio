# Systems Architecture, Industrial Controls & Precision Metrology Portfolio — Joshua Hasinski

Hands-on **Precision Metrology / Electro-Mechanical Technician** and **Systems & Data Pipeline Architect** based in Northeast Ohio (`Munroe Falls / Akron, OH`). This portfolio connects shop-floor optical/dimensional inspection, industrial LOTO/safety controls, and `0.1 mm` 3D structured-light CAD metrology with executable verification suites and live production ETL infrastructure ([summitb2bdata.com](https://summitb2bdata.com)).

---

## 1. Resume & Verified `135`-Competency Engineering Atlas
- **[Technical Resume (`Resume.pdf`)](./Resume.pdf)** — 1st-shift Siemens Sinumerik 828D precision grinding & Mitutoyo 2-axis optical metrology (Harvey Performance), regulated LOTO/HAZMAT operations (GOJO), Cloudflare D1 SQL APIs, and Kent State DI Hub sensor/CAD prototyping.
- **[Verified Engineering Competency Atlas (`Engineering_Competency_Atlas_2027.md`)](./Engineering_Competency_Atlas_2027.md)** — Automated O*NET / Lightcast static-analysis audit verifying **`135` engineering competencies across 13 disciplines** and **`203` audited technical credentials** (ISO/IEC/IEEE standards, mixed-signal AFEs/ICs, industrial fieldbuses, and engineering polymers/alloys).
- **[Executive Skills Overview (`Skills Matrix.pdf`)](./Skills%20Matrix.pdf)** — Condensed PDF summary.

---

## 2. Flagship Executable & 3D Proof-of-Work Modules (By Discipline)

| Flagship Module | Target Engineering Track | Inspectable / Executable Artifacts Included | Atlas Sections |
| :--- | :--- | :--- | :---: |
| **[PLC-SCADA-Safety-Interlock-Cell/](./PLC-SCADA-Safety-Interlock-Cell/)** | **Industrial Controls, PLC/SCADA & Maintenance** | IEC 61131-3 `PLC_PRG.iecst` (`CODESYS`) + `ignition_83_safety_cell_tags.json` (`Ignition 8.3 OPC-UA`): ISO 13849 dual-channel E-Stop `50 ms` discrepancy, LOTO gate, `41.5 C` / `20.0 A` trips & anti-tie-down `R_TRIG` reset | **Sec. 1, 7** |
| **[Electrical-DFMEA-and-Isolation-Audit/](./Electrical-DFMEA-and-Isolation-Audit/)** | **Electrical Test, Switchgear QA & Lab V&V** | Pre-procurement IC datasheet hold ledger (`BQ76920` `2S` UVLO catch, `OPT3001` `I2C` mux, `ADuM4165` `5 kVrms` `2x MOPP`), `15.69 uA` single-resistor-short HV math & `verify_isolation_and_bms_derating.py` unit-test suite | **Sec. 2, 8, 9** |
| **[Kinematic-LRU-CAD-and-3D-Metrology/](./Kinematic-LRU-CAD-and-3D-Metrology/)** | **Mechanical CAD, Optical Metrology & Packaging** | Interactive 3D **[Maxwell_Kinematic_LRU_Base.stl](./Kinematic-LRU-CAD-and-3D-Metrology/Maxwell_Kinematic_LRU_Base.stl)** (renders in browser), `build123d` STEP generator, `6-DOF` thermal-strain decoupling math, `22.5%` `FKM` seal squeeze & DI Hub `0.1 mm` scan workflow | **Sec. 4, 5, 6** |
| **[Deterministic-Telemetry-and-Edge-ETL/](./Deterministic-Telemetry-and-Edge-ETL/)** | **OT Systems, Test Automation & Data Engineering** | `bipartite_ring_buffer_guard.py` (`CLOCK_TAI` `+-25.0 ms` multi-rate matcher + `PRODUCTION_GOLD` vs. `SYNTHETIC_SEED` SQLite schema validation benchmark) + live Cloudflare D1 SQL ETL architecture | **Sec. 3, 10, 11** |

---

## 3. System Knowledge Graph Snapshot
![Knowledge Graph Snapshot](./knowledge-graph-view.png)

---

## 4. Deep-Dive Architectural Case Studies (Mermaid Schematics & Calculations)
Each case study ties its Mermaid schematics and engineering calculations directly back to [`Engineering_Competency_Atlas_2027.md`](./Engineering_Competency_Atlas_2027.md):

1. **[Cyber-Physical System Overview & Hardware Safety Invariants (`1-System-Overview.md`)](./1-System-Overview.md)** — Frameless BLDC + zero-power EPM holding, `20 kHz` analog current crowbars, `ISO 13849` STO relays, and `IEC 60601-1` `2x MOPP` isolation boundaries.
2. **[Dynamic Power Allocation, BMS Derating & Bus Governance (`2-Power-Allocation-System.md`)](./2-Power-Allocation-System.md)** — `LiFePO4` / BMS cell-stack derating, transient load-shedding state machines, and `1.5 C` thermal hysteresis loops.
3. **[Deterministic Multi-Rate Sensor Fusion & PTPv2 Telemetry (`3-Sensory-Integration-Network.md`)](./3-Sensory-Integration-Network.md)** — Crystal-synced `120 Hz` global-shutter NIR optics, `1000 Hz` `24-bit` `ADS1299` `sEMG`, hardware `PCA9685` PWM offload, and `+-25.0 ms` bipartite ZeroMQ ring buffers.
4. **[Pre-Procurement DFMEA, Tribology & Lifecycle Stress Auditing (`4-Lifecycle-and-Stress-Simulation.md`)](./4-Lifecycle-and-Stress-Simulation.md)** — Single-fault `160 V` series-resistor short analysis, `FKM`/`ePTFE` solvent wipe-down compatibility, and `32 mmHg` contact-pressure ergonomics.
5. **[Toolless LRU Modularity, Maxwell Couplings & 3D Metrology (`5-Modular-Component-Architecture.md`)](./5-Modular-Component-Architecture.md)** — Exact-constraint `120-deg` V-groove couplings, non-magnetic `Ti-6Al-4V` fastening, `24-pin` Hall-gated dry-break pogos, and `0.1 mm` structured-light scan registration.
