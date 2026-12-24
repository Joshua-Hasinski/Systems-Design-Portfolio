# Systems Architecture, Industrial Controls & Precision Metrology Portfolio — Joshua Hasinski

Hands-on **Precision Metrology / Electro-Mechanical Technician** and **Systems & Data Pipeline Architect** based in Northeast Ohio (`Munroe Falls / Akron, OH`). This repository organizes **15 engineering artifacts across three 5-item tracks** (`10` executable verification/PLC/CAD packages and `5` hardware & tribology design case studies)—connecting shop-floor optical/dimensional inspection, `ISO 13849` safety controls, and `0.1 mm` 3D structured-light CAD metrology with automated Python V&V suites and production SQL/network ETL infrastructure ([summitb2bdata.com](https://summitb2bdata.com)).

---

## 1. Executive Credentials & Verified `118`-Competency Engineering Atlas
- **[Technical Resume (`Resume.pdf`)](./Resume.pdf)** — 1st-shift Siemens Sinumerik 828D operation & Mitutoyo 2-axis optical metrology (Harvey Performance), regulated LOTO/HAZMAT execution (GOJO), Cloudflare D1 SQL APIs, and Kent State DI Hub 3D scan/sensor prototyping.
- **[Verified Engineering Competency Atlas (`Engineering_Competency_Atlas_2027.md`)](./Engineering_Competency_Atlas_2027.md)** — Static-analysis audit verifying **`118` O*NET / Lightcast engineering competencies across 13 disciplines** and **`208` audited technical credentials** (ISO/IEC/IEEE/RFC standards, mixed-signal ICs, industrial fieldbuses, and engineering polymers/alloys).
- **[Systems & Operations Capabilities Briefing (`Capabilities-Briefing.pdf`)](./Capabilities-Briefing.pdf)** — 1-page technical systems and operations briefing.
- **[Executive Skills Overview (`Skills Matrix.pdf`)](./Skills%20Matrix.pdf)** — Condensed 1-page cross-disciplinary competency summary.

---

## 2. Track A (`5` Suites) — Hardware Safety Controls, 3D CAD, Galvanic Isolation & Wire-Protocol Proofs

| # | Module Directory | Target Engineering Track | Executable / Inspectable Artifacts | Atlas Sections |
| :-: | :--- | :--- | :--- | :---: |
| **A1** | **[PLC-SCADA-Safety-Interlock-Cell/](./PLC-SCADA-Safety-Interlock-Cell/)** | **Industrial Controls, PLC/SCADA & Maintenance** | **[Live Ignition 8.3 Fault-Injection GIF](./PLC-SCADA-Safety-Interlock-Cell/safety_cell_fault_injection_demo.gif)** + IEC 61131-3 `PLC_PRG.iecst` (`CODESYS`) + `ignition_83_safety_cell_tags.json` (`Ignition 8.3 OPC-UA`): ISO 13849 dual-channel E-Stop `50 ms` discrepancy, LOTO gate, `41.5 C` / `20.0 A` trips & anti-tie-down `R_TRIG` reset | **Sec. 1, 7** |
| **A2** | **[Electrical-DFMEA-and-Isolation-Audit/](./Electrical-DFMEA-and-Isolation-Audit/)** | **Electrical Test, Switchgear QA & Lab V&V** | Pre-procurement IC datasheet hold ledger (`BQ76920` `2S` UVLO, `OPT3001` `I2C` mux, `ADuM4165` `5 kVrms` `IEC 61010-1` barrier), `15.69 uA` single-resistor-short HV math & `verify_isolation_and_bms_derating.py` | **Sec. 2, 9** |
| **A3** | **[Kinematic-LRU-CAD-and-3D-Metrology/](./Kinematic-LRU-CAD-and-3D-Metrology/)** | **Mechanical Code-CAD, Optical Metrology & Sealing** | Browser-rotatable 3D **[Maxwell_Kinematic_LRU_Base.stl](./Kinematic-LRU-CAD-and-3D-Metrology/Maxwell_Kinematic_LRU_Base.stl)** (`V - E + F = 2` manifold), `build123d` STEP generator, `28.70 um` thermal-slide math & `22.5%` `FKM` O-ring squeeze | **Sec. 4, 5, 6** |
| **A4** | **[Deterministic-Telemetry-and-Edge-ETL/](./Deterministic-Telemetry-and-Edge-ETL/)** | **OT Timing Buses & Anti-Poisoning Data Pipelines** | `bipartite_ring_buffer_guard.py` (`CLOCK_TAI` `+-25.0 ms` multi-rate ring-buffer matcher + `PRODUCTION_GOLD` vs. `SYNTHETIC_SEED` SQLite anti-poisoning benchmark) | **Sec. 3, 10** |
| **A5** | **[RFC1035-DNS-MX-and-SQLite-Validator/](./RFC1035-DNS-MX-and-SQLite-Validator/)** | **Network Protocols, Packet Security & SQLite WAL** | Zero-dependency `rfc1035_mx_sqlite_validator.py`: binary `RFC 1035` UDP DNS-MX packet builder/parser, `0xC0` pointer-bomb loop guard, `RFC 7505` Null-MX quarantine & localhost UDP `unittest` suite | **Sec. 10, 11** |

---

## 3. Track B (`5` Case Studies) — Mechatronic Systems, Power Buses & Washdown Tribology Architecture

1. **[Distributed Mechatronic Test-Cell Overview & Hardware Safety Invariants (`1-System-Overview.md`)](./1-System-Overview.md)** — Frameless BLDC + zero-power EPM fixture holding, `20 kHz` analog current crowbars, `ISO 13849` STO relays, and `IEC 61010-1` `5 kVrms` isolation boundaries.
2. **[Industrial DC Bus Governance, LiFePO4 BMS Derating & Priority Load Shedding (`2-Power-Allocation-System.md`)](./2-Power-Allocation-System.md)** — `4S LiFePO4` backup bus architecture, `TI BQ76920` charge-pump UVLO auditing, isolated `24-bit` Kelvin bridge LDO islands, and `1.5 C` hysteresis load shedding.
3. **[High-Speed Automated Optical Inspection (AOI) & PTPv2 Multi-Rate Telemetry (`3-Sensory-Integration-Network.md`)](./3-Sensory-Integration-Network.md)** — Crystal-synced `120 Hz` global-shutter `OV9281` vision, `1000 Hz` `24-bit` bridge strain DAQ, `PCA9685PW` hardware `40 Hz` VCSEL PWM offload, and `TCA9548A` `I2C` muxing.
4. **[Pre-Procurement DFMEA, Fluoropolymer Washdown Tribology & Flex-Fatigue Auditing (`4-Lifecycle-and-Stress-Simulation.md`)](./4-Lifecycle-and-Stress-Simulation.md)** — Single-fault `160 V` series-resistor short analysis, `FKM`/`FFKM` washdown compatibility, `10x`-OD harness bend-radius derating, and 4-wire Kelvin contact tracking.
5. **[Toolless LRU Modularity, Maxwell Kinematic Couplings & 0.1 mm 3D Metrology (`5-Modular-Component-Architecture.md`)](./5-Modular-Component-Architecture.md)** — Exact-constraint `120-deg` `Ti-6Al-4V` V-groove couplings (`DOF = 0`), `24-pin` Hall-gated dry-break pogos, and Kent State DI Hub `0.1 mm` structured-light scan registration.

---

## 4. Track C (`5` Suites) — Software Static Analysis, 3D Scan Clearance, ECAD/DXF Automation & Facility QA

| # | Module Directory | Target Engineering Track | Executable Python Verification Suite | Atlas Sections |
| :-: | :--- | :--- | :--- | :---: |
| **C1** | **[ZeroMQ-AST-Port-Topology-Auditor/](./ZeroMQ-AST-Port-Topology-Auditor/)** | **Distributed IPC, Static Analysis & CI Tooling** | `ast_zmq_topology_auditor.py`: parses `.py` ASTs & Markdown ICD code fences to catch duplicate `tcp://` `bind()` port collisions, orphan `SUB` sockets & `>63-char` C99 symbols | **Sec. 3, 9, 12** |
| **C2** | **[Point-Cloud-Metrology-and-CAD-Clearance/](./Point-Cloud-Metrology-and-CAD-Clearance/)** | **3D Scan Metrology & MCAD Assembly QA** | `pointcloud_datum_and_clearance_solver.py`: BFS connected-component scan "confetti" stripping, `m -> mm` scale locking, Z-datum leveling, `overlap_vol_mm3` clash & M3 boss wall checks | **Sec. 4, 5** |
| **C3** | **[Programmatic-ECAD-DXF-and-KiCad-Generator/](./Programmatic-ECAD-DXF-and-KiCad-Generator/)** | **ECAD / MCAD Co-Design & CAD Drafting** | `ecad_dxf_kicad_board_generator.py`: compiles one Python dimensional table into AutoCAD `R12` ASCII `.dxf` + KiCad `.kicad_pcb` (`Edge.Cuts`, `M2.5` NPTH & `18 mm` HV creepage slot) | **Sec. 2, 5** |
| **C4** | **[Serverless-Edge-SQL-and-Hopper-ETL/](./Serverless-Edge-SQL-and-Hopper-ETL/)** | **Cloud Edge SQL, ETL & Data Operations** | `edge_d1_hopper_etl_engine.py`: corporate-suffix-invariant `SHA-256` UID locking, idempotent SQLite/D1 delta `UPSERT`, `25-row` preview + `JSON-LD` export & rolling-hopper backoff | **Sec. 10** |
| **C5** | **[Facility-Environmental-PID-and-State-QA/](./Facility-Environmental-PID-and-State-QA/)** | **Building Controls, HVAC/Purge & QA State V&V** | `facility_hvac_state_contradiction_qa.py`: Magnus-Tetens dew-point controller & hierarchical 4-tier parent-state guard resolving an unoccupied solvent-purge damper/blower contradiction | **Sec. 1, 7, 12** |

---

## 5. System Knowledge Graph Snapshot

![System Knowledge Graph Snapshot](./knowledge-graph-view.png)
