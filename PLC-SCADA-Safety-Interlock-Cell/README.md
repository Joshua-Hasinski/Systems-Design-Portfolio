# Industrial Thermal & LOTO Functional Safety Interlock Cell (`IEC 61131-3` + `Ignition 8.3 OPC-UA`)

**Target Roles:** Controls & Instrumentation Technician, PLC / Automation Maintenance Technician, Switchgear & Electrical QA  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 1** (*IEC 61131-3 Structured Text, OPC-UA SCADA Tag & Alarm Pipelines, ISO 13849 Dual-Channel Interlocks, LOTO Verification*) & **Section 7** (*Dual-Threshold Thermal Interlocks*).

---

## 1. Live SCADA Fault-Injection & `ISA-18.2` Alarm Verification (`56 s` Capture)

![Live OPC-UA SoftPLC + Ignition 8.3 Perspective Fault-Injection Demo](./safety_cell_fault_injection_demo.gif)

> **Capture Architecture:** Live **Inductive Automation Ignition 8.3 Perspective** session (`dark-cool` theme) communicating over **`opc.tcp://127.0.0.1:4840` (`ns=4`)** with a deterministic **`50.0 Hz` (`20 ms` scan)** `IEC 61131-3` SoftPLC digital twin. The bottom telemetry bar tracks each fault injection, non-self-resetting Safe-Torque-Off (`STO`) verification, and `R_TRIG` re-arm event in real time.

### Timestamped Fault-Injection & Alarm-Lifecycle Walkthrough

| Timestamp | Injected Plant Event | SoftPLC Safety Action (`20 ms` Scan) | Ignition 8.3 SCADA & `ISA-18.2` Alarm Behavior |
| :---: | :--- | :--- | :--- |
| **`0:00 – 0:06`** | **Phase 1: Fail-Safe Latched Hold** (`Mode 0` nominal sensors) | Sensors read healthy (`29.8 C`, `4.6 A`, LOTO locked, `CH1/CH2` closed), while `xFaultLatched` holds `xSafetyRelayOut = FALSE` | Master STO banner stays **Red (`DE-ENERGIZED`)**; prior cleared events sit in `Cleared, Unacknowledged` history (`0 ACTIVE`) |
| **`0:06 – 0:15`** | **Phase 2: Thermal Ceiling Breach** (`Mode 1` -> `44.2 C >= 41.5 C`) | Trips `iFaultCode := 204` (`THERMAL_TRIP_41_5C`); enforces `< 40.0 C` (`1.5 C` deadband) before reset eligibility | `COIL TEMP` tile turns crimson; **`1 ACTIVE`** fires red **`Critical` (`Active, Unacknowledged`)** `Thermal_Trip_41_5C` row |
| **`0:15 – 0:24`** | **Phase 3: Actuator Overcurrent Shear** (`Mode 2` -> `24.7 A >= 20.0 A`) | Trips `iFaultCode := 205` (`OVERCURRENT_SHEAR_20A`); enforces `< 18.0 A` (`2.0 A` deadband) before reset eligibility | `MOTOR CURRENT` tile turns crimson; thermal row transitions to slate-blue `Cleared, Unacknowledged` as `Overcurrent_Shear_20A` (`Critical`) fires |
| **`0:24 – 0:35`** | **Phase 4: LOTO Guard Door Opened** (`Mode 3` -> `xLotoGateClosed = FALSE`) | Drops `xSafetyRelayOut` directly in combinational logic and latches `iFaultCode := 203` (`LOTO_GATE_OPEN`) | `LOTO GUARD` tile shifts high-visibility amber (`OPEN 203`); logs **`High`** priority `LOTO_Guard_Open_203` event |
| **`0:35 – 0:43`** | **Phase 5: Single-Wire E-Stop Fault** (`Mode 4` -> `CH1=OK`, `CH2=OPEN`) | `fbDiscrepancyTimer` (`TON`, `PT := T#50MS`) detects `CH1 XOR CH2` sustained past `50 ms` -> latches `iFaultCode := 202` | `E-STOP NC` tile turns crimson; fires **`Critical`** `ISO 13849` single-channel wire-fault alarm (`EStop_Wire_Discrepancy_202`) |
| **`0:43 – 0:47`** | **Phase 6: Field Inputs Restored** (`Mode 0` -> all 4 channels healthy) | **Anti-Auto-Restart Verification:** `xFaultLatched` remains `TRUE`, keeping `xSafetyRelayOut = FALSE` despite healthy inputs | All 4 sensor tiles return slate/navy, while Master STO banner remains **Red (`CODE 202`)** until operator command |
| **`0:47 – 0:56`** | **Phase 7: Manual `R_TRIG` Reset** (`Cycle OFF -> ON -> OFF`) | `fbResetRisingEdge` verifies all interlocks + deadbands healthy on rising clock edge -> clears `iFaultCode := 0` (`RUN_OK`) | Master STO banner arms **Green (`ENERGIZED / 0: RUN_OK`)** and active bell drops to **`0 ACTIVE`**; cleared fault rows stay logged in blue until operator acknowledgment per **`ISA-18.2`** |

---

## 2. Deterministic Scan & OPC-UA SCADA Architecture

~~~mermaid
flowchart LR
    subgraph Field_IO["Dual-Channel Safety and Process Inputs"]
        ES["Dual-Ch NC E-Stop (CH1 + CH2)"]
        LG["LOTO Guard Interlock Switch"]
        PT["Coil Temp (degC) + Phase Current (A)"]
    end

    subgraph SoftPLC["50 Hz IEC 61131-3 Scan Engine (CODESYS / Python OPC-UA Twin)"]
        XOR["50 ms TON Discrepancy Timer (CH1 XOR CH2)"]
        LAT["Priority Fault Latch (Codes 201..205)"]
        RST["Anti-Tie-Down R_TRIG Reset + Hysteresis Gate"]
        STO["Safe-Torque-Off Contactor (xSafetyRelayOut)"]
    end

    subgraph SCADA["Ignition 8.3 Perspective HMI"]
        OPC["OPC-UA Binding (:4840 ns=4 SafetyCell_01)"]
        ALM["ISA-18.2 Alarm Status Journal (6 Configured Alarms)"]
    end

    ES --> XOR --> LAT
    LG & PT --> LAT
    LAT --> STO
    RST --> LAT
    SoftPLC -->|9 Atomic Tags| OPC --> ALM
    OPC -->|Bidirectional Fault Mode + R_TRIG Reset| RST
~~~

---

## 3. Complete Reproducible Artifact Manifest (`5` Files)

| File | Role in Safety Cell Stack |
| :--- | :--- |
| **[PLC_PRG.iecst](./PLC_PRG.iecst)** | `IEC 61131-3` Structured Text program for **CODESYS Control Win V3 x64** implementing the 5-stage deterministic safety scan |
| **[softplc_safety_cell_4840.py](./softplc_safety_cell_4840.py)** | Standalone Python `asyncua` OPC-UA SoftPLC digital twin (`opc.tcp://127.0.0.1:4840`, `ns=4`, `20 ms` scan) + `4` automated `unittest` checks (`--self-test`) for zero-CODESYS reproduction |
| **[ignition_83_safety_cell_tags.json](./ignition_83_safety_cell_tags.json)** | One-click **Ignition 8.3** tag import (`SafetyCell_01` folder, `9` `OPC-UA` tags + `6` `Critical`/`High`/`Medium` process and diagnostic alarms) |
| **[ignition_83_perspective_hmi_view.json](./ignition_83_perspective_hmi_view.json)** | One-paste **Ignition 8.3 Perspective** Flex View (`Shift + Right-Click -> Paste JSON`) with live STO state banner, 4 telemetry cards, fault decoder, mode selector, `R_TRIG` switch & `ia.display.alarmstatustable` |
| **[safety_cell_fault_injection_demo.gif](./safety_cell_fault_injection_demo.gif)** | HUD-captioned `56 s` live fault-injection and `R_TRIG` recovery capture (`1280x685`) |

---

## 4. Fault Priority & Hysteresis Deadband Matrix (`iFaultCode`)

| Priority | Code | Mnemonic | Latch Trigger Condition | Reset Hysteresis & `R_TRIG` Requirement |
| :---: | :---: | :--- | :--- | :--- |
| *Run* | `0` | `RUN_OK` | All interlocks closed, temp & current inside deadbands | Active energized state (`xSafetyRelayOut = TRUE`) |
| *Boot* | `100` | `STARTUP_RESET_REQ` | Safe power-on latched state (`xFaultLatched := TRUE` on boot) | Rising edge (`OFF -> ON`) on `xHmiResetBtn` |
| **1 (Highest)** | `201` | `DUAL_ESTOP` | `NOT xEStopCh1_NC AND NOT xEStopCh2_NC` | Both NC contacts restored + `R_TRIG` edge |
| **2** | `202` | `CH_DISCREPANCY_50MS` | `xEStopCh1_NC XOR xEStopCh2_NC` sustained `>= 50 ms` | Single-channel wire fault repaired + `R_TRIG` edge |
| **3** | `203` | `LOTO_GATE_OPEN` | `NOT xLotoGateClosed` | Guard locked & LOTO padlock cleared + `R_TRIG` edge |
| **4** | `204` | `THERMAL_TRIP_41_5C` | `rCoilTempC >= 41.5 C` | Cooled below **`40.0 C`** (`1.5 C` deadband) + `R_TRIG` edge |
| **5** | `205` | `OVERCURRENT_SHEAR_20A` | `rMotorCurrentA >= 20.0 A` | Phase current below **`18.0 A`** (`2.0 A` deadband) + `R_TRIG` edge |

---

## 5. Run the Functional Safety Unit Tests or Live SoftPLC Locally

~~~bash
# Execute the 4 built-in ISO 13849 / IEC 61131-3 unit tests (no Ignition required):
python3 softplc_safety_cell_4840.py --self-test

# Launch the live 50 Hz OPC-UA SoftPLC server on opc.tcp://127.0.0.1:4840:
python3 softplc_safety_cell_4840.py
~~~
