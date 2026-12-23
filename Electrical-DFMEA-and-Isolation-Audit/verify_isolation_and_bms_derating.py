#!/usr/bin/env python3
"""
verify_isolation_and_bms_derating.py
Automated Pre-Procurement Electrical DFMEA & IEC 61010-1 Reinforced Isolation Test Suite.
Validates:
  1. Single-component resistor-short fault leakage < 50.0 uA (IEC 61010-1 DC touch-current limit).
  2. BMS IC cell-stack bounds (catching TI BQ76920 2S undervoltage mismatch).
  3. I2C bus address uniqueness per multiplexer channel.
  4. Active-high Normally-Closed (NC) E-Stop wire-break fail-safe behavior.
"""

from dataclasses import dataclass
import sys
from typing import Dict, List, Tuple
import unittest


IC_CELL_BOUNDS: Dict[str, Tuple[int, int]] = {
    "BQ76920": (3, 5),    # Datasheet min 3S, max 5S
    "BQ76930": (6, 10),
    "BQ76942": (3, 10),
    "BQ28Z610": (1, 2),   # Valid 1S-2S pack protector
}


@dataclass
class HvLimiterStage:
    rail_voltage_v: float
    series_resistors_ohm: List[float]
    max_single_fault_ua: float = 50.0

    def nominal_leakage_ua(self) -> float:
        return (self.rail_voltage_v / sum(self.series_resistors_ohm)) * 1e6

    def worst_single_short_leakage_ua(self) -> float:
        if len(self.series_resistors_ohm) < 2:
            return float("inf")
        remaining = sum(self.series_resistors_ohm) - max(self.series_resistors_ohm)
        return float("inf") if remaining <= 0 else (self.rail_voltage_v / remaining) * 1e6


def audit_bms_selection(ic_mpn: str, series_cells: int) -> Tuple[bool, str]:
    if ic_mpn not in IC_CELL_BOUNDS:
        return False, f"UNKNOWN_MPN:{ic_mpn}"
    c_min, c_max = IC_CELL_BOUNDS[ic_mpn]
    if not (c_min <= series_cells <= c_max):
        return False, f"DRH_HOLD: {ic_mpn} requires {c_min}S-{c_max}S, got {series_cells}S"
    return True, "PASS"


def audit_i2c_bus(devices: List[Tuple[str, int, int]]) -> List[str]:
    seen: Dict[Tuple[int, int], str] = {}
    collisions: List[str] = []
    for refdes, ch, addr in devices:
        key = (ch, addr)
        if key in seen:
            collisions.append(f"COLLISION on MuxCh={ch} Addr=0x{addr:02X}: {seen[key]} vs {refdes}")
        else:
            seen[key] = refdes
    return collisions


def evaluate_dual_channel_estop(ch1_line_v: float, ch2_line_v: float, min_healthy_v: float = 18.0) -> bool:
    """Returns True (contactor energized) ONLY when both NC 24V channels are healthy."""
    return (ch1_line_v >= min_healthy_v) and (ch2_line_v >= min_healthy_v)


class TestElectricalDfmeaSuite(unittest.TestCase):
    def test_hv_series_resistor_single_fault_safety(self) -> None:
        stage = HvLimiterStage(rail_voltage_v=160.0, series_resistors_ohm=[5.1e6, 5.1e6, 5.1e6])
        self.assertLess(stage.nominal_leakage_ua(), 12.0)
        self.assertLess(stage.worst_single_short_leakage_ua(), stage.max_single_fault_ua)
        naive = HvLimiterStage(rail_voltage_v=160.0, series_resistors_ohm=[15.3e6])
        self.assertEqual(naive.worst_single_short_leakage_ua(), float("inf"))

    def test_bq76920_2s_hold_caught(self) -> None:
        ok_bad, msg_bad = audit_bms_selection("BQ76920", series_cells=2)
        self.assertFalse(ok_bad)
        self.assertIn("DRH_HOLD", msg_bad)
        ok_good, _ = audit_bms_selection("BQ76920", series_cells=4)
        self.assertTrue(ok_good)

    def test_i2c_opt3001_address_strapping(self) -> None:
        bad_bus = [("U1_OPT3001_A", 0, 0x44), ("U2_OPT3001_B", 0, 0x44)]
        self.assertEqual(len(audit_i2c_bus(bad_bus)), 1)
        fixed_bus = [("U1_OPT3001_A", 0, 0x44), ("U2_OPT3001_B", 0, 0x45), ("U3_PCA9685", 0, 0x40)]
        self.assertEqual(len(audit_i2c_bus(fixed_bus)), 0)

    def test_wire_break_trips_safe_torque_off(self) -> None:
        self.assertTrue(evaluate_dual_channel_estop(24.0, 24.0))
        self.assertFalse(evaluate_dual_channel_estop(24.0, 0.0))
        self.assertFalse(evaluate_dual_channel_estop(0.0, 0.0))


if __name__ == "__main__":
    stage = HvLimiterStage(160.0, [5.1e6, 5.1e6, 5.1e6])
    print(f"[DFMEA-V&V] 160V 3x5.1M Nominal Leakage     : {stage.nominal_leakage_ua():.2f} uA (Guard < 12.0 uA)")
    print(f"[DFMEA-V&V] 160V 1-Resistor-Shorted Leakage : {stage.worst_single_short_leakage_ua():.2f} uA (IEC 61010-1 Limit < 50.0 uA)")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestElectricalDfmeaSuite)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
