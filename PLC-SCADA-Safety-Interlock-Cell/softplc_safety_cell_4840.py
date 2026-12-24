#!/usr/bin/env python3
"""
softplc_safety_cell_4840.py
Standalone Python OPC-UA SoftPLC Digital Twin (Port 4840) for Ignition 8.3 Safety Cell Demo.
Replaces CODESYS Control Win V3 x64 1-for-1 with zero certificate or login friction.

Features:
  1. Auto-installs `asyncua` via pip on first launch if not already installed.
  2. Auto-generates `ignition_83_safety_cell_tags.json` and `ignition_83_perspective_hmi_view.json`
     in the same folder AND copies the Perspective HMI View JSON straight to the Windows clipboard.
  3. Exposes all 9 OPC-UA nodes on `opc.tcp://127.0.0.1:4840` under exact namespace `ns=4` and
     exact CODESYS symbol paths (`ns=4;s=|var|CODESYS Control Win V3 x64.Application.PLC_PRG.<var>`)
     with strict IEEE-754 Float4, Boolean, and Int16 types (compatible with asyncua 1.x & 2.x `_with_id` API).
  4. Executes the deterministic 20 ms (50 Hz) ISO 13849 / IEC 61131-3 scan cycle:
       - Safe power-on latch (`iFaultCode = 100`, `xSafetyRelayOut = FALSE`)
       - 50 ms dual-channel E-Stop XOR discrepancy timer (`TON` -> `Code 202`)
       - Priority fault latch (`201..205`: Dual E-Stop, 50ms Discrepancy, LOTO Open, 41.5 C, 20.0 A)
       - Anti-tie-down rising-edge manual reset (`R_TRIG`) with 1.5 C & 2.0 A hysteresis deadbands
  5. Renders a live left-screen SoftPLC Online Scan Monitor for side-by-side screen recording
     with Ignition 8.3 Perspective, plus optional local hotkeys (`0`-`4`, `R`, `C`, `Q`).

Usage (PowerShell or CMD on HP Omen 35L):
  python softplc_safety_cell_4840.py
"""

import asyncio
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Dict, Tuple
import unittest

HERE = Path(__file__).resolve().parent
ENDPOINT_URL = "opc.tcp://127.0.0.1:4840"
NODE_PREFIX = "|var|CODESYS Control Win V3 x64.Application.PLC_PRG."

FAULT_MNEMONICS: Dict[int, str] = {
    0: "RUN_OK (STO Contactor Energized)",
    100: "STARTUP_RESET_REQ (Safe Power-On Latch)",
    201: "DUAL_ESTOP (Both NC Channels Open)",
    202: "CH_DISCREPANCY_50MS (ISO 13849 Single-Wire XOR Fault)",
    203: "LOTO_GATE_OPEN (Guard Unlocked / LOTO Key Active)",
    204: "THERMAL_TRIP_41_5C (Coil >= 41.5 C; Cool < 40.0 C)",
    205: "OVERCURRENT_SHEAR_20A (Phase >= 20.0 A; Drop < 18.0 A)",
}

MODE_DESCRIPTIONS: Dict[int, str] = {
    0: "Mode 0: NOMINAL RUN (~29.8 C, ~4.6 A, All Healthy)",
    1: "Mode 1: THERMAL TRIP (~44.2 C >= 41.5 C -> Code 204)",
    2: "Mode 2: OVERCURRENT SHEAR (~24.7 A >= 20.0 A -> Code 205)",
    3: "Mode 3: LOTO GUARD OPEN (xLotoGateClosed=FALSE -> Code 203)",
    4: "Mode 4: E-STOP WIRE DISCREPANCY (CH1!=CH2 > 50ms -> Code 202)",
}

# ============================================================================
# EMBEDDED IGNITION 8.3 TAGS & ONE-PASTE PERSPECTIVE DASHBOARD JSON
# ============================================================================
IGNITION_TAGS_DICT = {
    "name": "SafetyCell_01",
    "tagType": "Folder",
    "tags": [
        {
            "name": "Coil_Temp_C",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Float4",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}rCoilTempC",
            "engUnit": "degC",
            "alarms": [
                {
                    "name": "Thermal_Trip_41_5C",
                    "mode": "AboveValue",
                    "setpointA": 41.5,
                    "priority": "Critical",
                    "label": "Thermal Ceiling Breached (>=41.5 C)",
                }
            ],
        },
        {
            "name": "Actuator_Current_A",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Float4",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}rMotorCurrentA",
            "engUnit": "A",
            "alarms": [
                {
                    "name": "Overcurrent_Shear_20A",
                    "mode": "AboveValue",
                    "setpointA": 20.0,
                    "priority": "Critical",
                    "label": "Actuator Overcurrent Shear (>=20.0 A)",
                }
            ],
        },
        {
            "name": "LOTO_Gate_Closed",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Boolean",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}xLotoGateClosed",
        },
        {
            "name": "EStop_CH1_NC",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Boolean",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}xEStopCh1_NC",
        },
        {
            "name": "EStop_CH2_NC",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Boolean",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}xEStopCh2_NC",
        },
        {
            "name": "Safety_Relay_Energized",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Boolean",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}xSafetyRelayOut",
        },
        {
            "name": "Fault_Code_ID",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Int2",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}iFaultCode",
            "alarms": [
                {
                    "name": "Startup_STO_Latch_100",
                    "mode": "Equal",
                    "setpointA": 100.0,
                    "priority": "Medium",
                    "label": "CODE 100: Safe Power-On STO Latch (R_TRIG Reset Req)",
                },
                {
                    "name": "Dual_EStop_201",
                    "mode": "Equal",
                    "setpointA": 201.0,
                    "priority": "Critical",
                    "label": "CODE 201: Dual-Channel E-Stop Depressed",
                },
                {
                    "name": "EStop_Wire_Discrepancy_202",
                    "mode": "Equal",
                    "setpointA": 202.0,
                    "priority": "Critical",
                    "label": "CODE 202: ISO 13849 Single-Ch E-Stop Wire Fault (50 ms)",
                },
                {
                    "name": "LOTO_Guard_Open_203",
                    "mode": "Equal",
                    "setpointA": 203.0,
                    "priority": "High",
                    "label": "CODE 203: LOTO Guard Open — STO Active",
                },
            ],
        },
        {
            "name": "HMI_Reset_PB",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Boolean",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}xHmiResetBtn",
        },
        {
            "name": "Sim_Inject_Fault_Mode",
            "tagType": "AtomicTag",
            "valueSource": "opc",
            "dataType": "Int2",
            "opcServer": "CODESYS_SoftPLC",
            "opcItemPath": f"ns=4;s={NODE_PREFIX}iSimInjectMode",
        },
    ],
}

PERSPECTIVE_VIEW_DICT = {
    "custom": {},
    "params": {},
    "propConfig": {},
    "props": {"defaultSize": {"height": 860, "width": 940}},
    "root": {
        "meta": {"name": "root"},
        "props": {
            "direction": "column",
            "style": {
                "backgroundColor": "#0F172A",
                "color": "#F8FAFC",
                "fontFamily": "Segoe UI, Roboto, Arial, sans-serif",
                "overflow": "auto",
                "padding": "16px",
            },
        },
        "type": "ia.container.flex",
        "children": [
            {
                "meta": {"name": "HeaderTitle"},
                "position": {"basis": "38px", "shrink": 0},
                "props": {
                    "style": {"color": "#E2E8F0", "fontSize": "18px", "fontWeight": "700", "marginBottom": "10px"},
                    "text": "SAFETY CELL 01 — ISO 13849 DUAL-CHANNEL STO & THERMAL INTERLOCK HMI",
                },
                "type": "ia.display.label",
            },
            {
                "meta": {"name": "StoMasterBanner"},
                "position": {"basis": "56px", "shrink": 0},
                "propConfig": {
                    "props.style.backgroundColor": {
                        "binding": {
                            "config": {"expression": "if({[default]SafetyCell_01/Safety_Relay_Energized}, '#15803D', '#B91C1C')"},
                            "type": "expr",
                        }
                    },
                    "props.text": {
                        "binding": {
                            "config": {
                                "expression": "if({[default]SafetyCell_01/Safety_Relay_Energized}, 'MASTER STO CONTACTOR: ENERGIZED — DRIVE ARMED (0: RUN_OK)', 'MASTER STO CONTACTOR: DE-ENERGIZED / SAFE-TORQUE-OFF LATCHED (CODE ' + toStr({[default]SafetyCell_01/Fault_Code_ID}) + ')')"
                            },
                            "type": "expr",
                        }
                    },
                },
                "props": {
                    "style": {
                        "border": "1px solid #475569",
                        "borderRadius": "6px",
                        "color": "#FFFFFF",
                        "fontSize": "16px",
                        "fontWeight": "700",
                        "marginBottom": "10px",
                        "padding": "10px 14px",
                        "textAlign": "center",
                    }
                },
                "type": "ia.display.label",
            },
            {
                "meta": {"name": "TelemetryGridRow"},
                "position": {"basis": "84px", "shrink": 0},
                "props": {"direction": "row", "style": {"marginBottom": "10px"}, "wrap": "nowrap"},
                "type": "ia.container.flex",
                "children": [
                    {
                        "meta": {"name": "TempCard"},
                        "position": {"basis": "25%", "grow": 1},
                        "propConfig": {
                            "props.style.backgroundColor": {
                                "binding": {"config": {"expression": "if({[default]SafetyCell_01/Coil_Temp_C} >= 41.5, '#991B1B', '#1E293B')"}, "type": "expr"}
                            },
                            "props.text": {
                                "binding": {"config": {"expression": "'COIL TEMP: ' + numberFormat({[default]SafetyCell_01/Coil_Temp_C}, '0.0') + ' C (Trip 41.5 C)'"}, "type": "expr"}
                            },
                        },
                        "props": {
                            "style": {"border": "1px solid #334155", "borderRadius": "6px", "color": "#F8FAFC", "fontSize": "13px", "fontWeight": "600", "marginRight": "8px", "padding": "10px", "textAlign": "center"}
                        },
                        "type": "ia.display.label",
                    },
                    {
                        "meta": {"name": "CurrentCard"},
                        "position": {"basis": "25%", "grow": 1},
                        "propConfig": {
                            "props.style.backgroundColor": {
                                "binding": {"config": {"expression": "if({[default]SafetyCell_01/Actuator_Current_A} >= 20.0, '#991B1B', '#1E293B')"}, "type": "expr"}
                            },
                            "props.text": {
                                "binding": {"config": {"expression": "'MOTOR CURRENT: ' + numberFormat({[default]SafetyCell_01/Actuator_Current_A}, '0.0') + ' A (Trip 20.0 A)'"}, "type": "expr"}
                            },
                        },
                        "props": {
                            "style": {"border": "1px solid #334155", "borderRadius": "6px", "color": "#F8FAFC", "fontSize": "13px", "fontWeight": "600", "marginRight": "8px", "padding": "10px", "textAlign": "center"}
                        },
                        "type": "ia.display.label",
                    },
                    {
                        "meta": {"name": "LotoCard"},
                        "position": {"basis": "25%", "grow": 1},
                        "propConfig": {
                            "props.style.backgroundColor": {
                                "binding": {"config": {"expression": "if({[default]SafetyCell_01/LOTO_Gate_Closed}, '#1E3A8A', '#B45309')"}, "type": "expr"}
                            },
                            "props.text": {
                                "binding": {"config": {"expression": "if({[default]SafetyCell_01/LOTO_Gate_Closed}, 'LOTO GUARD: LOCKED (OK)', 'LOTO GUARD: OPEN (203)')"}, "type": "expr"}
                            },
                        },
                        "props": {
                            "style": {"border": "1px solid #334155", "borderRadius": "6px", "color": "#F8FAFC", "fontSize": "13px", "fontWeight": "600", "marginRight": "8px", "padding": "10px", "textAlign": "center"}
                        },
                        "type": "ia.display.label",
                    },
                    {
                        "meta": {"name": "EStopCard"},
                        "position": {"basis": "25%", "grow": 1},
                        "propConfig": {
                            "props.style.backgroundColor": {
                                "binding": {"config": {"expression": "if({[default]SafetyCell_01/EStop_CH1_NC} && {[default]SafetyCell_01/EStop_CH2_NC}, '#1E3A8A', '#991B1B')"}, "type": "expr"}
                            },
                            "props.text": {
                                "binding": {"config": {"expression": "'E-STOP NC: CH1=' + if({[default]SafetyCell_01/EStop_CH1_NC}, 'OK', 'OPEN') + ' | CH2=' + if({[default]SafetyCell_01/EStop_CH2_NC}, 'OK', 'OPEN')"}, "type": "expr"}
                            },
                        },
                        "props": {
                            "style": {"border": "1px solid #334155", "borderRadius": "6px", "color": "#F8FAFC", "fontSize": "13px", "fontWeight": "600", "padding": "10px", "textAlign": "center"}
                        },
                        "type": "ia.display.label",
                    },
                ],
            },
            {
                "meta": {"name": "FaultDecoderBanner"},
                "position": {"basis": "46px", "shrink": 0},
                "propConfig": {
                    "props.text": {
                        "binding": {
                            "config": {
                                "expression": "case({[default]SafetyCell_01/Fault_Code_ID}, 0, 'DIAGNOSTIC 0 [RUN_OK]: Dual-Channel Loop Closed, LOTO Locked, Temp & Current Nominal', 100, 'DIAGNOSTIC 100 [STARTUP_RESET_REQ]: Safe Power-On Latch Active — Cycle R_TRIG Reset Switch OFF -> ON', 201, 'DIAGNOSTIC 201 [DUAL_ESTOP]: Both NC E-Stop Channels Open', 202, 'DIAGNOSTIC 202 [CH_DISCREPANCY_50MS]: Single-Channel E-Stop Wire Fault > 50 ms (ISO 13849 XOR Trip)', 203, 'DIAGNOSTIC 203 [LOTO_GATE_OPEN]: Guard Door Open / Lockout Key Active', 204, 'DIAGNOSTIC 204 [THERMAL_TRIP_41_5C]: Coil >= 41.5 C Ceiling — Cool Below 40.0 C Before R_TRIG Reset', 205, 'DIAGNOSTIC 205 [OVERCURRENT_SHEAR_20A]: Motor >= 20.0 A Limit — Drop Below 18.0 A Before R_TRIG Reset', 'DIAGNOSTIC CODE: ' + toStr({[default]SafetyCell_01/Fault_Code_ID}))"
                            },
                            "type": "expr",
                        }
                    }
                },
                "props": {
                    "style": {"backgroundColor": "#1E293B", "borderLeft": "4px solid #38BDF8", "borderRadius": "4px", "color": "#E2E8F0", "fontSize": "13px", "fontWeight": "600", "marginBottom": "10px", "padding": "10px 14px"}
                },
                "type": "ia.display.label",
            },
            {
                "meta": {"name": "ControlsBar"},
                "position": {"basis": "92px", "shrink": 0},
                "props": {
                    "direction": "row",
                    "style": {"alignItems": "center", "backgroundColor": "#1E293B", "border": "1px solid #334155", "borderRadius": "6px", "marginBottom": "10px", "padding": "12px 16px"},
                },
                "type": "ia.container.flex",
                "children": [
                    {
                        "meta": {"name": "FaultModeSelector"},
                        "position": {"basis": "58%", "grow": 1},
                        "propConfig": {
                            "props.value": {
                                "binding": {
                                    "config": {"bidirectional": True, "fallbackDelay": 2.5, "mode": "direct", "tagPath": "[default]SafetyCell_01/Sim_Inject_Fault_Mode"},
                                    "type": "tag",
                                }
                            }
                        },
                        "props": {
                            "options": [
                                {"label": "Mode 0: NOMINAL RUN (29.8 C | 4.6 A | All Interlocks Healthy)", "value": 0},
                                {"label": "Mode 1: INJECT THERMAL TRIP (44.2 C >= 41.5 C Limit -> Code 204)", "value": 1},
                                {"label": "Mode 2: INJECT OVERCURRENT SHEAR (24.7 A >= 20.0 A Limit -> Code 205)", "value": 2},
                                {"label": "Mode 3: INJECT LOTO GUARD OPEN (xLotoGateClosed := FALSE -> Code 203)", "value": 3},
                                {"label": "Mode 4: INJECT SINGLE-CH E-STOP WIRE FAULT (CH1 XOR CH2 > 50 ms -> Code 202)", "value": 4},
                            ],
                            "style": {"fontSize": "13px", "fontWeight": "600", "marginRight": "16px"},
                        },
                        "type": "ia.input.dropdown",
                    },
                    {
                        "meta": {"name": "AntiTieDownResetToggle"},
                        "position": {"basis": "38%", "grow": 0},
                        "propConfig": {
                            "props.selected": {
                                "binding": {
                                    "config": {"bidirectional": True, "fallbackDelay": 2.5, "mode": "direct", "tagPath": "[default]SafetyCell_01/HMI_Reset_PB"},
                                    "type": "tag",
                                }
                            }
                        },
                        "props": {
                            "label": {"position": "right", "text": "MANUAL R_TRIG RESET (Cycle OFF -> ON -> OFF)"},
                            "style": {"color": "#F8FAFC", "fontSize": "13px", "fontWeight": "700"},
                        },
                        "type": "ia.input.toggle-switch",
                    },
                ],
            },
            {
                "meta": {"name": "LiveAlarmTable"},
                "position": {"basis": "380px", "grow": 1},
                "props": {},
                "type": "ia.display.alarmstatustable",
            },
        ],
    },
}


# ============================================================================
# DETERMINISTIC IEC 61131-3 SAFETY CELL SCAN ENGINE (PURE PYTHON, UNIT-TESTED)
# ============================================================================
@dataclass
class SafetyCellPlcState:
    rCoilTempC: float = 28.4
    rMotorCurrentA: float = 4.2
    xLotoGateClosed: bool = True
    xEStopCh1_NC: bool = True
    xEStopCh2_NC: bool = True
    xHmiResetBtn: bool = False
    iSimInjectMode: int = 0

    xSafetyRelayOut: bool = False
    xFaultLatched: bool = True
    iFaultCode: int = 100

    # Internal IEC 61131-3 FB state (`R_TRIG` & `TON` PT=T#50MS)
    _prev_reset_clk: bool = False
    _discrepancy_elapsed_ms: float = 0.0
    _discrepancy_q: bool = False
    scan_count: int = 0

    def execute_scan(self, dt_ms: float = 20.0, enable_sensor_ripple: bool = False) -> None:
        """Executes one deterministic PLC_PRG scan cycle (mirrors PLC_PRG.iecst 1-for-1)."""
        self.scan_count += 1
        ripple_t = 0.08 * math.sin(self.scan_count * 0.12) if enable_sensor_ripple else 0.0
        ripple_i = 0.03 * math.cos(self.scan_count * 0.15) if enable_sensor_ripple else 0.0

        # 1. Digital-Twin Fault Injector
        if self.iSimInjectMode == 0:
            self.rCoilTempC = round(29.8 + ripple_t, 2)
            self.rMotorCurrentA = round(4.6 + ripple_i, 2)
            self.xLotoGateClosed = True
            self.xEStopCh1_NC = True
            self.xEStopCh2_NC = True
        elif self.iSimInjectMode == 1:
            self.rCoilTempC = round(44.2 + ripple_t, 2)
            self.rMotorCurrentA = round(4.6 + ripple_i, 2)
            self.xLotoGateClosed = True
            self.xEStopCh1_NC = True
            self.xEStopCh2_NC = True
        elif self.iSimInjectMode == 2:
            self.rCoilTempC = round(29.8 + ripple_t, 2)
            self.rMotorCurrentA = round(24.7 + ripple_i, 2)
            self.xLotoGateClosed = True
            self.xEStopCh1_NC = True
            self.xEStopCh2_NC = True
        elif self.iSimInjectMode == 3:
            self.rCoilTempC = round(29.8 + ripple_t, 2)
            self.rMotorCurrentA = round(4.6 + ripple_i, 2)
            self.xLotoGateClosed = False
            self.xEStopCh1_NC = True
            self.xEStopCh2_NC = True
        elif self.iSimInjectMode == 4:
            self.rCoilTempC = round(29.8 + ripple_t, 2)
            self.rMotorCurrentA = round(4.6 + ripple_i, 2)
            self.xLotoGateClosed = True
            self.xEStopCh1_NC = True
            self.xEStopCh2_NC = False

        # 2. Dual-Channel E-Stop Cross-Monitoring (`TON` PT := T#50MS)
        if bool(self.xEStopCh1_NC) ^ bool(self.xEStopCh2_NC):
            self._discrepancy_elapsed_ms += dt_ms
            if self._discrepancy_elapsed_ms >= 50.0:
                self._discrepancy_q = True
        else:
            self._discrepancy_elapsed_ms = 0.0
            self._discrepancy_q = False

        # 3. Priority-Ordered Fail-Safe Fault Latch
        if (not self.xEStopCh1_NC) and (not self.xEStopCh2_NC):
            self.xFaultLatched = True
            self.iFaultCode = 201
        elif self._discrepancy_q:
            self.xFaultLatched = True
            self.iFaultCode = 202
        elif not self.xLotoGateClosed:
            self.xFaultLatched = True
            self.iFaultCode = 203
        elif self.rCoilTempC >= 41.5:
            self.xFaultLatched = True
            self.iFaultCode = 204
        elif self.rMotorCurrentA >= 20.0:
            self.xFaultLatched = True
            self.iFaultCode = 205

        # 4. Anti-Tie-Down Rising-Edge Manual Reset (`R_TRIG` + 1.5 C & 2.0 A Hysteresis)
        rising_edge = bool(self.xHmiResetBtn) and (not self._prev_reset_clk)
        self._prev_reset_clk = bool(self.xHmiResetBtn)

        if rising_edge:
            if (
                self.xEStopCh1_NC
                and self.xEStopCh2_NC
                and (not self._discrepancy_q)
                and self.xLotoGateClosed
                and (self.rCoilTempC < 40.0)
                and (self.rMotorCurrentA < 18.0)
            ):
                self.xFaultLatched = False
                self.iFaultCode = 0

        # 5. Final Safe-Torque-Off (STO) Contactor Output
        self.xSafetyRelayOut = (
            (not self.xFaultLatched)
            and self.xEStopCh1_NC
            and self.xEStopCh2_NC
            and self.xLotoGateClosed
        )


def enable_windows_ansi_console() -> None:
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass


def copy_to_windows_clipboard(text: str) -> bool:
    if os.name != "nt":
        return False
    try:
        subprocess.run(["clip"], input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False


def stage_ignition_json_files() -> Tuple[Path, Path, bool]:
    tags_path = HERE / "ignition_83_safety_cell_tags.json"
    view_path = HERE / "ignition_83_perspective_hmi_view.json"
    tags_str = json.dumps(IGNITION_TAGS_DICT, indent=2) + "\n"
    view_str = json.dumps(PERSPECTIVE_VIEW_DICT, indent=2) + "\n"
    tags_path.write_text(tags_str, encoding="utf-8")
    view_path.write_text(view_str, encoding="utf-8")
    copied = copy_to_windows_clipboard(view_str)
    return tags_path, view_path, copied


def ensure_asyncua_installed() -> None:
    try:
        import asyncua  # noqa: F401
    except ImportError:
        print("[SETUP] Installing `asyncua` pure-Python OPC-UA library (one-time setup)...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "asyncua"])
        print("[SETUP] `asyncua` installed successfully.")


def render_plc_console(plc: SafetyCellPlcState, tags_path: Path, clip_msg: str) -> str:
    grn = "\033[92m"
    red = "\033[91m"
    yel = "\033[93m"
    cyn = "\033[96m"
    rst = "\033[0m"
    bld = "\033[1m"

    sto_banner = (
        f"{grn}{bld}TRUE   [ENERGIZED — DRIVE ARMED / RUN_OK]{rst}"
        if plc.xSafetyRelayOut
        else f"{red}{bld}FALSE  [DE-ENERGIZED — SAFE-TORQUE-OFF LATCHED]{rst}"
    )
    fault_color = grn if plc.iFaultCode == 0 else (yel if plc.iFaultCode == 100 else red)
    fault_desc = FAULT_MNEMONICS.get(plc.iFaultCode, f"CODE_{plc.iFaultCode}")
    mode_desc = MODE_DESCRIPTIONS.get(plc.iSimInjectMode, f"Mode {plc.iSimInjectMode}")

    lines = [
        "\033[H",
        f"{cyn}{bld}=========================================================================={rst}",
        f"{cyn}{bld} IEC 61131-3 OPC-UA SOFTPLC — SAFETY CELL 01 (ISO 13849 DIGITAL TWIN)     {rst}",
        f"{cyn}{bld}=========================================================================={rst}",
        f"  OPC-UA Endpoint : {bld}{ENDPOINT_URL}{rst}  (Security: None | Anonymous: OK)",
        f"  Scan Cycle      : {bld}20 ms (50.0 Hz){rst}        | Total Scans : {plc.scan_count:<10,d}",
        f"  Tag Import File : {tags_path.name}",
        "--------------------------------------------------------------------------",
        f"  xSafetyRelayOut : {sto_banner}               ",
        f"  xFaultLatched   : {str(plc.xFaultLatched):<6s}                 | iFaultCode  : {fault_color}{bld}{plc.iFaultCode} — {fault_desc}{rst}      ",
        "--------------------------------------------------------------------------",
        f"  iSimInjectMode  : {bld}{mode_desc:<52s}{rst}",
        f"  rCoilTempC      : {plc.rCoilTempC:>6.2f} degC (Trip >= 41.5 C | Reset < 40.0 C)         ",
        f"  rMotorCurrentA  : {plc.rMotorCurrentA:>6.2f} A    (Trip >= 20.0 A | Reset < 18.0 A)         ",
        f"  xLotoGateClosed : {str(plc.xLotoGateClosed):<6s}      (TRUE = Guard Locked & LOTO Clear)        ",
        f"  xEStopCh1_NC    : {str(plc.xEStopCh1_NC):<6s}      | xEStopCh2_NC : {str(plc.xEStopCh2_NC):<6s}  (TON: {plc._discrepancy_elapsed_ms:>4.0f}/50 ms)",
        f"  xHmiResetBtn    : {str(plc.xHmiResetBtn):<6s}      (Anti-Tie-Down R_TRIG Rising-Edge Detector)",
        "--------------------------------------------------------------------------",
        "  Local Hotkeys   : [0..4] Inject Mode | [R] Pulse R_TRIG Reset | [C] Copy HMI JSON | [Q] Quit",
        f"  Status          : {clip_msg:<54s}",
        f"{cyn}=========================================================================={rst}",
    ]
    return "\n".join(lines)


async def register_plc_variable(plc_folder, ua, name: str, init_val, vtype, ns_idx: int = 4):
    """Registers a custom string-NodeId variable across both asyncua 1.x and asyncua 1.2+/2.x APIs."""
    nid = ua.NodeId(f"{NODE_PREFIX}{name}", ns_idx)
    variant_val = ua.Variant(init_val, vtype)
    if hasattr(plc_folder, "add_variable_with_id"):
        bname = ua.QualifiedName(Name=name, NamespaceIndex=ns_idx)
        return await plc_folder.add_variable_with_id(nid, bname, variant_val)
    return await plc_folder.add_variable(nid, name, variant_val, vtype)


async def run_opcua_softplc() -> None:
    from asyncua import Server, ua

    enable_windows_ansi_console()
    tags_path, _view_path, copied = stage_ignition_json_files()
    clip_msg = (
        "Perspective HMI View JSON pre-loaded into Windows Clipboard!"
        if copied
        else "Saved ignition_83_safety_cell_tags.json & perspective_hmi_view.json"
    )

    server = Server()
    await server.init()
    server.set_endpoint(ENDPOINT_URL)
    server.set_server_name("CODESYS Control Win V3 x64 — SafetyCell_01 SoftPLC")
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])

    # Register namespaces up to exact index ns=4 so Ignition tag paths bind with zero edits
    ns_uris = [
        "http://opcfoundation.org/UA/DI/",
        "http://www.3s-software.com/CoDeSys/OPCUA/Server",
        "urn:CODESYS:ControlWinV3x64:SafetyCell_01",
    ]
    ns_idx = 0
    for uri in ns_uris:
        ns_idx = await server.register_namespace(uri)
        if ns_idx == 4:
            break
    while ns_idx < 4:
        ns_idx = await server.register_namespace(f"urn:SafetyCell:NS:{ns_idx + 1}")
    assert ns_idx == 4, f"Expected OPC-UA namespace index 4, got {ns_idx}"

    plc_folder = await server.nodes.objects.add_object(ns_idx, "PLC_PRG")
    plc = SafetyCellPlcState()

    node_specs = [
        ("rCoilTempC", plc.rCoilTempC, ua.VariantType.Float, False),
        ("rMotorCurrentA", plc.rMotorCurrentA, ua.VariantType.Float, False),
        ("xLotoGateClosed", plc.xLotoGateClosed, ua.VariantType.Boolean, True),
        ("xEStopCh1_NC", plc.xEStopCh1_NC, ua.VariantType.Boolean, True),
        ("xEStopCh2_NC", plc.xEStopCh2_NC, ua.VariantType.Boolean, True),
        ("xHmiResetBtn", plc.xHmiResetBtn, ua.VariantType.Boolean, True),
        ("iSimInjectMode", plc.iSimInjectMode, ua.VariantType.Int16, True),
        ("xSafetyRelayOut", plc.xSafetyRelayOut, ua.VariantType.Boolean, False),
        ("xFaultLatched", plc.xFaultLatched, ua.VariantType.Boolean, False),
        ("iFaultCode", plc.iFaultCode, ua.VariantType.Int16, False),
    ]

    nodes = {}
    vtypes = {}
    last_pushed = {}

    for name, init_val, vtype, writable in node_specs:
        node = await register_plc_variable(plc_folder, ua, name, init_val, vtype, ns_idx=4)
        if writable:
            await node.set_writable(True)
        nodes[name] = node
        vtypes[name] = vtype
        last_pushed[name] = init_val

    os.system("cls" if os.name == "nt" else "clear")
    local_reset_pulse_frames = 0

    async with server:
        while True:
            t_start = time.perf_counter()

            # 1. Poll Windows keyboard hotkeys non-blockingly if running in Windows console
            if os.name == "nt":
                import msvcrt
                while msvcrt.kbhit():
                    ch = msvcrt.getch().decode("utf-8", errors="ignore").lower()
                    if ch in ("0", "1", "2", "3", "4"):
                        new_m = int(ch)
                        await server.write_attribute_value(
                            nodes["iSimInjectMode"].nodeid,
                            ua.DataValue(ua.Variant(new_m, ua.VariantType.Int16)),
                        )
                        clip_msg = f"Local hotkey injected Mode {new_m}"
                    elif ch == "r":
                        local_reset_pulse_frames = 4
                        await server.write_attribute_value(
                            nodes["xHmiResetBtn"].nodeid,
                            ua.DataValue(ua.Variant(True, ua.VariantType.Boolean)),
                        )
                        clip_msg = "Local hotkey pulsed R_TRIG Manual Reset (OFF -> ON -> OFF)"
                    elif ch == "c":
                        view_str = json.dumps(PERSPECTIVE_VIEW_DICT, indent=2) + "\n"
                        if copy_to_windows_clipboard(view_str):
                            clip_msg = "Re-copied Perspective HMI View JSON to Clipboard!"
                    elif ch == "q":
                        print("\n[SHUTDOWN] Stopping OPC-UA SoftPLC...")
                        return

            if local_reset_pulse_frames > 0:
                local_reset_pulse_frames -= 1
                if local_reset_pulse_frames == 0:
                    await server.write_attribute_value(
                        nodes["xHmiResetBtn"].nodeid,
                        ua.DataValue(ua.Variant(False, ua.VariantType.Boolean)),
                    )

            # 2. Read client-writable tags from Ignition 8.3 OPC-UA space
            raw_mode = await nodes["iSimInjectMode"].read_value()
            raw_reset = await nodes["xHmiResetBtn"].read_value()
            plc.iSimInjectMode = int(raw_mode) if raw_mode is not None else 0
            plc.xHmiResetBtn = bool(raw_reset)

            # 3. Execute deterministic 20 ms IEC 61131-3 PLC_PRG scan
            enable_ripple = (plc.scan_count % 25 == 0)
            plc.execute_scan(dt_ms=20.0, enable_sensor_ripple=enable_ripple)

            # 4. Push changed outputs & simulated process tags back into OPC-UA AddressSpace
            for out_name in (
                "rCoilTempC",
                "rMotorCurrentA",
                "xLotoGateClosed",
                "xEStopCh1_NC",
                "xEStopCh2_NC",
                "xSafetyRelayOut",
                "xFaultLatched",
                "iFaultCode",
            ):
                cur_val = getattr(plc, out_name)
                if cur_val != last_pushed[out_name]:
                    await server.write_attribute_value(
                        nodes[out_name].nodeid,
                        ua.DataValue(ua.Variant(cur_val, vtypes[out_name])),
                    )
                    last_pushed[out_name] = cur_val

            # 5. Refresh live console monitor at ~5 Hz (every 10 scans)
            if plc.scan_count % 10 == 1:
                sys.stdout.write(render_plc_console(plc, tags_path, clip_msg) + "\n")
                sys.stdout.flush()

            elapsed = time.perf_counter() - t_start
            await asyncio.sleep(max(0.002, 0.020 - elapsed))


# ============================================================================
# BUILT-IN IEC 61131-3 FUNCTIONAL SAFETY UNIT TEST SUITE (`--self-test`)
# ============================================================================
class TestSoftPlcSafetyLogic(unittest.TestCase):
    def test_power_on_latch_and_r_trig_reset(self) -> None:
        plc = SafetyCellPlcState()
        plc.execute_scan()
        self.assertEqual(plc.iFaultCode, 100)
        self.assertFalse(plc.xSafetyRelayOut)

        plc.xHmiResetBtn = True
        plc.execute_scan()
        self.assertEqual(plc.iFaultCode, 0)
        self.assertTrue(plc.xSafetyRelayOut)

    def test_thermal_trip_hysteresis_and_anti_tie_down(self) -> None:
        plc = SafetyCellPlcState()
        plc.xHmiResetBtn = True
        plc.execute_scan()
        plc.xHmiResetBtn = False
        plc.execute_scan()
        self.assertTrue(plc.xSafetyRelayOut)

        plc.iSimInjectMode = 1
        plc.execute_scan()
        self.assertEqual(plc.iFaultCode, 204)
        self.assertFalse(plc.xSafetyRelayOut)

        plc.xHmiResetBtn = True
        plc.execute_scan()
        self.assertEqual(plc.iFaultCode, 204)
        self.assertFalse(plc.xSafetyRelayOut)

        plc.iSimInjectMode = 0
        plc.execute_scan()
        self.assertFalse(plc.xSafetyRelayOut)

        plc.xHmiResetBtn = False
        plc.execute_scan()
        plc.xHmiResetBtn = True
        plc.execute_scan()
        self.assertEqual(plc.iFaultCode, 0)
        self.assertTrue(plc.xSafetyRelayOut)

    def test_50ms_dual_channel_estop_discrepancy_timer(self) -> None:
        plc = SafetyCellPlcState()
        plc.xHmiResetBtn = True
        plc.execute_scan()
        plc.xHmiResetBtn = False
        plc.execute_scan()

        plc.iSimInjectMode = 4
        plc.execute_scan(dt_ms=20.0)
        self.assertFalse(plc.xSafetyRelayOut)
        self.assertEqual(plc.iFaultCode, 0)
        plc.execute_scan(dt_ms=20.0)
        self.assertEqual(plc.iFaultCode, 0)
        plc.execute_scan(dt_ms=20.0)
        self.assertEqual(plc.iFaultCode, 202)
        self.assertTrue(plc.xFaultLatched)

    def test_asyncua_v2_with_id_registration_dispatch(self) -> None:
        # Mock asyncua 1.2+/2.x strict `_with_id` API vs legacy `add_variable` API
        class FakeUa:
            class VariantType:
                Float = "Float"
            @staticmethod
            def NodeId(ident, ns):
                return ("NodeId", ident, ns)
            @staticmethod
            def QualifiedName(Name, NamespaceIndex):
                return ("QualifiedName", Name, NamespaceIndex)
            @staticmethod
            def Variant(val, vt):
                return ("Variant", val, vt)

        class StrictV2Folder:
            def __init__(self):
                self.calls = []
            async def add_variable(self, ns, name, val, vt=None):
                if not isinstance(ns, int):
                    raise TypeError("ns must be of type int, got NodeId")
            async def add_variable_with_id(self, nodeid, bname, val, datatype=None):
                self.calls.append((nodeid, bname, val, datatype))
                return "MOCK_NODE"

        folder = StrictV2Folder()
        res = asyncio.run(register_plc_variable(folder, FakeUa, "rCoilTempC", 28.4, FakeUa.VariantType.Float, 4))
        self.assertEqual(res, "MOCK_NODE")
        self.assertEqual(len(folder.calls), 1)
        nid, bname, val, dt = folder.calls[0]
        self.assertEqual(nid, ("NodeId", "|var|CODESYS Control Win V3 x64.Application.PLC_PRG.rCoilTempC", 4))
        self.assertEqual(bname, ("QualifiedName", "rCoilTempC", 4))
        self.assertIsNone(dt)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestSoftPlcSafetyLogic)
        res = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
        sys.exit(0 if res.wasSuccessful() else 1)

    ensure_asyncua_installed()
    try:
        asyncio.run(run_opcua_softplc())
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] SoftPLC stopped cleanly.")
