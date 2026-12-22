# Industrial Thermal & LOTO Functional Safety Interlock Cell (CODESYS IEC 61131-3 + Ignition 8.3 OPC-UA)

Deterministic SoftPLC + SCADA safety interlock digital twin implementing **ISO 13849 dual-channel E-Stop discrepancy detection**, **LOTO guard monitoring**, **thermal/overcurrent hardware trip thresholds (`41.5 °C` / `20.0 A`)**, and **anti-tie-down rising-edge (`R_TRIG`) manual reset** with thermal and current hysteresis.

## Included Artifacts
- **`PLC_PRG.iecst`** — IEC 61131-3 Structured Text safety scan program for **CODESYS Control Win V3 x64** (`opc.tcp://127.0.0.1:4840`), including built-in fault-injection modes (`iSimInjectMode = 0..4`) for live HMI alarm testing.
- **`ignition_83_safety_cell_tags.json`** — One-click **Inductive Automation Ignition 8.3** OPC-UA tag & critical alarm import (`SafetyCell_01` folder, 9 bound OPC-UA tags).

## Fault Priority & Diagnostic Codes (`iFaultCode`)
| Code | Mnemonic | Trigger Condition | Reset Hysteresis Requirement |
| :---: | :--- | :--- | :--- |
| `0` | `RUN_OK` | All dual-channel NC contacts closed, LOTO gate locked, temp/current nominal | Active running state |
| `100` | `STARTUP_RESET_REQ` | Safe power-on latched state (`xFaultLatched := TRUE` on boot) | Rising edge on `xHmiResetBtn` |
| `201` | `DUAL_ESTOP` | `NOT xEStopCh1_NC AND NOT xEStopCh2_NC` | Both NC channels restored + `R_TRIG` |
| `202` | `CH_DISCREPANCY_50MS` | `xEStopCh1_NC XOR xEStopCh2_NC` sustained `> 50 ms` (broken/shorted wire) | Wiring fault cleared + `R_TRIG` |
| `203` | `LOTO_GATE_OPEN` | `NOT xLotoGateClosed` | Guard locked + LOTO key cleared + `R_TRIG` |
| `204` | `THERMAL_TRIP_41_5C` | `rCoilTempC >= 41.5 °C` | Cooled below `< 40.0 °C` (`1.5 °C` deadband) + `R_TRIG` |
| `205` | `OVERCURRENT_SHEAR_20A` | `rMotorCurrentA >= 20.0 A` | Phase current `< 18.0 A` + `R_TRIG` |
