# Multi-Zone Facility HVAC / Dew-Point Controller & State-Contradiction QA Case Study

**Target Roles:** Building Automation / HVAC Controls Technician, Facility Maintenance Technician, Quality Assurance & V&V Analyst  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 1** (*Building / Environmental Telemetry, Multi-Zone HVAC Sensing & Closed-Loop Hysteresis*), **Section 7** (*Pneumatic & Hydronic Valve Manifolds*), and **Section 12** (*State-Machine Verification*).

---

## 1. QA Case Study: Resolving a Concurrent State Contradiction via Hierarchical Parent Guards
In multi-zone industrial cleanrooms and packaging bays, independent control rules often evaluate overlapping environmental sensors (`VOC_ppm`, `Relative_Humidity_%`, `Cabinet_Temp_C`, and `Differential_Pressure_Pa`).

### Root-Cause Defect Identified in Flat Rule Evaluation
In an initial flat rule-table architecture, two independent rules evaluated concurrently without a parent-state priority hierarchy:
- **Economy Rule (`ECO_RECIRC`):** Commanded make-up air dampers **CLOSED (`0%`)** whenever ambient bay occupancy dropped to idle to conserve hydronic loop energy.
- **Safety Purge Rule (`HAZMAT_VOC_PURGE`):** Commanded exhaust blowers **HIGH (`100%`)** whenever volatile solvent vapor (`VOC >= 50.0 ppm`) or condensation risk (`Temp - DewPoint <= 2.0 C`) was detected.

When a post-shift IPA solvent wipe-down occurred in an unoccupied bay, **both states fired simultaneously**—driving exhaust blowers to `100%` against `0%` closed intake dampers, starving make-up air and collapsing room differential pressure negative (`< -35 Pa`).

### Verified Remediation: Hierarchical State Arbitration & `1.5 C` Deadband Hysteresis
Refactoring the controller into a **strict 4-tier hierarchical parent-child state machine** (`EMERGENCY_LOTO_SHUTDOWN` > `SAFETY_SOLVENT_OR_DEWPOINT_PURGE` > `ACTIVE_PRODUCTION_PID` > `IDLE_ECONOMY_RECIRC`) enforces mutual exclusion at the parent-guard boundary so lower-tier energy-saving modes cannot override active purge intake damper requirements.

~~~mermaid
stateDiagram-v2
    [*] --> IDLE_ECONOMY_RECIRC: Bay Unoccupied and VOC below 35 ppm
    IDLE_ECONOMY_RECIRC --> SAFETY_PURGE_INTERLOCK: VOC >= 50 ppm OR Dew-Point Margin <= 2.0 C
    ACTIVE_PRODUCTION_PID --> SAFETY_PURGE_INTERLOCK: VOC >= 50 ppm OR Dew-Point Margin <= 2.0 C
    SAFETY_PURGE_INTERLOCK --> ACTIVE_PRODUCTION_PID: VOC below 35 ppm and Dew-Point Margin >= 3.5 C (Hysteresis)
    SAFETY_PURGE_INTERLOCK --> EMERGENCY_LOTO_SHUTDOWN: Fire / LOTO Loop Open
    note right of SAFETY_PURGE_INTERLOCK
        Parent Guard forces Make-Up Damper = 100% OPEN
        before Exhaust Blower ramps, preventing negative-pressure collapse.
    end note
~~~

---

## 2. Run the Magnus Dew-Point & Hierarchical State-Contradiction QA Suite
~~~bash
python3 facility_hvac_state_contradiction_qa.py
~~~
