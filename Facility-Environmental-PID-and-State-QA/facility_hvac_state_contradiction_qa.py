#!/usr/bin/env python3
"""
facility_hvac_state_contradiction_qa.py
Multi-Zone Facility Environmental Telemetry & Hierarchical State-Machine QA Verifier:
  1. Magnus-Tetens dew-point calculation & condensation-margin guard.
  2. Reproduction of the legacy flat-rule damper/blower state contradiction.
  3. Verification of the remediated 4-tier hierarchical state controller with hysteresis.
"""

from dataclasses import dataclass
import math
import sys
from typing import Tuple
import unittest


@dataclass(frozen=True)
class ZoneTelemetry:
    temp_c: float
    rel_humidity_pct: float
    voc_ppm: float
    occupied: bool
    loto_healthy: bool = True


@dataclass(frozen=True)
class ActuatorCommand:
    mode: str
    intake_damper_pct: float
    exhaust_blower_pct: float
    anticondensation_heater_on: bool


def compute_dew_point_c(temp_c: float, rel_humidity_pct: float) -> float:
    """Magnus-Tetens approximation accurate within +-0.2 C across -20..60 C."""
    rh = max(1.0, min(100.0, rel_humidity_pct))
    a, b = 17.625, 243.04
    gamma = math.log(rh / 100.0) + (a * temp_c) / (b + temp_c)
    return round((b * gamma) / (a - gamma), 3)


def legacy_flat_rule_eval(t: ZoneTelemetry) -> Tuple[float, float]:
    """Demonstrates the legacy flat-rule contradiction (0% intake damper + 100% exhaust)."""
    intake_pct = 40.0 if t.occupied else 0.0
    exhaust_pct = 100.0 if t.voc_ppm >= 50.0 else (40.0 if t.occupied else 10.0)
    return intake_pct, exhaust_pct


class HierarchicalFacilityController:
    def __init__(self) -> None:
        self.purge_latched = False

    def step(self, t: ZoneTelemetry) -> ActuatorCommand:
        if not t.loto_healthy:
            self.purge_latched = False
            return ActuatorCommand("EMERGENCY_LOTO_SHUTDOWN", 0.0, 0.0, False)

        dew_c = compute_dew_point_c(t.temp_c, t.rel_humidity_pct)
        dew_margin_c = t.temp_c - dew_c

        # Rising threshold vs hysteresis recovery deadband (50 -> 35 ppm; 2.0 -> 3.5 C)
        if t.voc_ppm >= 50.0 or dew_margin_c <= 2.0:
            self.purge_latched = True
        elif self.purge_latched and (t.voc_ppm < 35.0 and dew_margin_c >= 3.5):
            self.purge_latched = False

        if self.purge_latched:
            # Parent guard enforces 100% make-up air intake whenever 100% purge exhaust is active
            return ActuatorCommand("SAFETY_PURGE_INTERLOCK", 100.0, 100.0, dew_margin_c <= 3.5)

        if t.occupied:
            return ActuatorCommand("ACTIVE_PRODUCTION_PID", 45.0, 45.0, False)

        return ActuatorCommand("IDLE_ECONOMY_RECIRC", 15.0, 15.0, False)


class TestFacilityStateContradictionQa(unittest.TestCase):
    def test_magnus_dew_point_accuracy(self) -> None:
        # At 25.0 C and 100% RH, dew point equals 25.0 C; at 50% RH, ~13.9 C
        self.assertAlmostEqual(compute_dew_point_c(25.0, 100.0), 25.0, places=2)
        self.assertTrue(13.8 <= compute_dew_point_c(25.0, 50.0) <= 14.0)

    def test_unoccupied_solvent_wipe_contradiction_resolved(self) -> None:
        wipe_event = ZoneTelemetry(temp_c=22.0, rel_humidity_pct=48.0, voc_ppm=68.0, occupied=False)
        # Legacy flat rules starve intake (0%) while running 100% exhaust
        bad_in, bad_ex = legacy_flat_rule_eval(wipe_event)
        self.assertEqual((bad_in, bad_ex), (0.0, 100.0))

        # Remediated hierarchical controller forces 100% make-up intake before 100% purge
        ctrl = HierarchicalFacilityController()
        cmd = ctrl.step(wipe_event)
        self.assertEqual(cmd.mode, "SAFETY_PURGE_INTERLOCK")
        self.assertEqual((cmd.intake_damper_pct, cmd.exhaust_blower_pct), (100.0, 100.0))

    def test_hysteresis_deadband_prevents_damper_hunting(self) -> None:
        ctrl = HierarchicalFacilityController()
        ctrl.step(ZoneTelemetry(22.0, 45.0, 55.0, occupied=True))
        # Drop to 42 ppm (inside 35..50 ppm deadband) -> must stay latched in purge
        mid = ctrl.step(ZoneTelemetry(22.0, 45.0, 42.0, occupied=True))
        self.assertEqual(mid.mode, "SAFETY_PURGE_INTERLOCK")
        # Drop to 28 ppm (< 35 ppm) -> cleanly releases back to normal production mode
        clear = ctrl.step(ZoneTelemetry(22.0, 45.0, 28.0, occupied=True))
        self.assertEqual(clear.mode, "ACTIVE_PRODUCTION_PID")

    def test_loto_preempts_all_child_states(self) -> None:
        ctrl = HierarchicalFacilityController()
        cmd = ctrl.step(ZoneTelemetry(22.0, 96.0, 120.0, occupied=True, loto_healthy=False))
        self.assertEqual(cmd.mode, "EMERGENCY_LOTO_SHUTDOWN")
        self.assertEqual((cmd.intake_damper_pct, cmd.exhaust_blower_pct), (0.0, 0.0))


if __name__ == "__main__":
    print("[FACILITY-QA] Running Magnus dew-point & hierarchical state-contradiction QA suite...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestFacilityStateContradictionQa)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
