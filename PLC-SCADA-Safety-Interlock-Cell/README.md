# Industrial Thermal & LOTO Functional Safety Interlock Cell (CODESYS IEC 61131-3 + Ignition 8.3 OPC-UA)

**Target Roles:** Controls & Instrumentation Technician, PLC / Automation Maintenance Technician, Switchgear & Electrical QA  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 1** (*IEC 61131-3 Structured Text, OPC-UA SCADA Binding, ISO 13849 Dual-Channel Interlocks, LOTO Verification*).

---

## 1. Safety Scan & SCADA Architecture
Deterministic SoftPLC + SCADA safety interlock digital twin implementing **ISO 13849 dual-channel E-Stop discrepancy detection (`50 ms` XOR timer)**, **LOTO guard monitoring**, **thermal/overcurrent hardware trip thresholds (`41.5 C` / `20.0 A`)**, and **anti-tie-down rising-edge (`R_TRIG`) manual reset** with `1.5 C` thermal and `2.0 A` current hysteresis.

~~~mermaid
flowchart LR
    subgraph Field_IO["Dual-Channel Safety and Process Inputs"]
        ES["Dual-Ch NC E-Stop (CH1 + CH2)"]
        LG["LOTO Guard Interlock Switch"]
        PT["Coil Temp (degC) + Phase Current (A)"]
    end

    subgraph SoftPLC["CODESYS Control Win V3 x64 (IEC 61131-3)"]
        XOR["50 ms TON Discrepancy Timer (CH1 XOR CH2)"]
        LAT["Priority Fault Latch (Codes 201..205)"]
        RST["Anti-Tie-Down R_TRIG Reset + Deadband Check"]
        STO["Safe-Torque-Off Contactor (xSafetyRelayOut)"]
    end

    subgraph SCADA["Ignition 8.3 Perspective HMI"]
        OPC["OPC-UA Tag Binding (:4840 SafetyCell_01)"]
    end

    ES --> XOR --> LAT
    LG & PT --> LAT
    LAT --> STO
    RST --> LAT
    SoftPLC -->|9 Bound Atomic Tags and Critical Alarms| OPC
    OPC -->|Momentary HMI Reset PB| RST
~~~

---

## 2. Included Artifacts
- **[PLC_PRG.iecst](./PLC_PRG.iecst)** — IEC 61131-3 Structured Text safety scan program for **CODESYS Control Win V3 x64** (`opc.tcp://127.0.0.1:4840`), including built-in fault-injection modes (`iSimInjectMode = 0..4`) for live HMI alarm testing.
- **[ignition_83_safety_cell_tags.json](./ignition_83_safety_cell_tags.json)** — One-click **Inductive Automation Ignition 8.3** OPC-UA tag & critical alarm import (`SafetyCell_01` folder, 9 bound OPC-UA tags).

---

## 3. Fault Priority & Diagnostic Codes (`iFaultCode`)
| Code | Mnemonic | Trigger Condition | Reset Hysteresis Requirement |
| :---: | :--- | :--- | :--- |
| `0` | `RUN_OK` | Both NC channels closed, LOTO gate locked, temp/current nominal | Active running state |
| `100` | `STARTUP_RESET_REQ` | Safe power-on latched state (`xFaultLatched := TRUE` on boot) | Rising edge on `xHmiResetBtn` |
| `201` | `DUAL_ESTOP` | `NOT xEStopCh1_NC AND NOT xEStopCh2_NC` | Both NC channels restored + `R_TRIG` |
| `202` | `CH_DISCREPANCY_50MS` | `xEStopCh1_NC XOR xEStopCh2_NC` sustained over `50 ms` (wire fault) | Channel mismatch cleared + `R_TRIG` |
| `203` | `LOTO_GATE_OPEN` | `NOT xLotoGateClosed` | Guard locked + LOTO key clear + `R_TRIG` |
| `204` | `THERMAL_TRIP_41_5C` | `rCoilTempC >= 41.5 C` | Cooled below `40.0 C` (`1.5 C` deadband) + `R_TRIG` |
| `205` | `OVERCURRENT_SHEAR_20A` | `rMotorCurrentA >= 20.0 A` | Phase current below `18.0 A` + `R_TRIG` |
