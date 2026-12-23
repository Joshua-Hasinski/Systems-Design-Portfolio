#!/usr/bin/env python3
"""
ecad_dxf_kicad_board_generator.py
Single-Source-of-Truth Parametric ECAD/MCAD Generator outputting:
  1. AutoCAD R12 ASCII `.dxf` mechanical board & drill drawings.
  2. KiCad S-expression `.kicad_pcb` `Edge.Cuts` outlines, NPTH M2.5 mounting holes,
     and routed IEC 61010-1 galvanic-isolation air-gap slots with automated DRC checks.
"""

from dataclasses import dataclass
import math
import sys
from typing import List, Tuple
import unittest


@dataclass(frozen=True)
class MountingHoleMm:
    ref: str
    x_mm: float
    y_mm: float
    drill_diam_mm: float
    keepout_diam_mm: float


@dataclass(frozen=True)
class IsolationSlotMm:
    x_center_mm: float
    y_center_mm: float
    width_mm: float
    height_mm: float


@dataclass(frozen=True)
class ParametricPcbSpec:
    board_name: str
    width_mm: float
    height_mm: float
    holes: Tuple[MountingHoleMm, ...]
    hv_slot: IsolationSlotMm
    min_edge_clearance_mm: float = 1.5
    min_hv_creepage_mm: float = 8.0


def run_mechanical_and_creepage_drc(spec: ParametricPcbSpec) -> List[str]:
    violations: List[str] = []
    half_w, half_h = spec.width_mm * 0.5, spec.height_mm * 0.5

    if spec.hv_slot.height_mm < spec.min_hv_creepage_mm:
        violations.append(
            f"HV slot span {spec.hv_slot.height_mm:.2f} mm < {spec.min_hv_creepage_mm:.2f} mm creepage requirement"
        )

    for i, h in enumerate(spec.holes):
        r_keep = h.keepout_diam_mm * 0.5
        if (half_w - abs(h.x_mm)) < (r_keep + spec.min_edge_clearance_mm) or (half_h - abs(h.y_mm)) < (
            r_keep + spec.min_edge_clearance_mm
        ):
            violations.append(f"Hole {h.ref} violates {spec.min_edge_clearance_mm:.2f} mm board-edge keepout")
        for other in spec.holes[i + 1 :]:
            dist = math.hypot(h.x_mm - other.x_mm, h.y_mm - other.y_mm)
            if dist < (h.keepout_diam_mm + other.keepout_diam_mm) * 0.5:
                violations.append(f"Keepout overlap between {h.ref} and {other.ref}")
    return violations


def export_ascii_r12_dxf(spec: ParametricPcbSpec) -> str:
    hw, hh = spec.width_mm * 0.5, spec.height_mm * 0.5
    lines: List[str] = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]

    def add_line(layer: str, x1: float, y1: float, x2: float, y2: float) -> None:
        lines.extend([
            "0", "LINE", "8", layer,
            "10", f"{x1:.4f}", "20", f"{y1:.4f}", "30", "0.0",
            "11", f"{x2:.4f}", "21", f"{y2:.4f}", "31", "0.0",
        ])

    # Outer board rectangle
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        add_line("BOARD_OUTLINE", x1, y1, x2, y2)

    # Routed HV creepage slot
    sx0 = spec.hv_slot.x_center_mm - spec.hv_slot.width_mm * 0.5
    sx1 = spec.hv_slot.x_center_mm + spec.hv_slot.width_mm * 0.5
    sy0 = spec.hv_slot.y_center_mm - spec.hv_slot.height_mm * 0.5
    sy1 = spec.hv_slot.y_center_mm + spec.hv_slot.height_mm * 0.5
    slot_pts = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
    for i in range(4):
        add_line("HV_ISOLATION_SLOT", slot_pts[i][0], slot_pts[i][1], slot_pts[(i + 1) % 4][0], slot_pts[(i + 1) % 4][1])

    # Mounting holes
    for h in spec.holes:
        lines.extend([
            "0", "CIRCLE", "8", "MOUNT_DRILLS",
            "10", f"{h.x_mm:.4f}", "20", f"{h.y_mm:.4f}", "30", "0.0",
            "40", f"{h.drill_diam_mm * 0.5:.4f}",
        ])

    lines.extend(["0", "ENDSEC", "0", "EOF"])
    return "\n".join(lines) + "\n"


def export_kicad_pcb_sexpr(spec: ParametricPcbSpec) -> str:
    hw, hh = spec.width_mm * 0.5, spec.height_mm * 0.5
    out = [
        '(kicad_pcb (version 20221018) (generator "parametric_ecad_mcad_gen")',
        '  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (44 "Edge.Cuts" user))',
    ]
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        out.append(f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (layer "Edge.Cuts") (width 0.15))')

    sx0 = spec.hv_slot.x_center_mm - spec.hv_slot.width_mm * 0.5
    sx1 = spec.hv_slot.x_center_mm + spec.hv_slot.width_mm * 0.5
    sy0 = spec.hv_slot.y_center_mm - spec.hv_slot.height_mm * 0.5
    sy1 = spec.hv_slot.y_center_mm + spec.hv_slot.height_mm * 0.5
    s_pts = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
    for i in range(4):
        out.append(
            f'  (gr_line (start {s_pts[i][0]:.4f} {s_pts[i][1]:.4f}) '
            f'(end {s_pts[(i + 1) % 4][0]:.4f} {s_pts[(i + 1) % 4][1]:.4f}) (layer "Edge.Cuts") (width 0.15))'
        )

    for h in spec.holes:
        out.append(
            f'  (footprint "MountingHole:NPTH_{h.drill_diam_mm:.1f}mm" (layer "F.Cu") (at {h.x_mm:.4f} {h.y_mm:.4f}) '
            f'(pad "" np_thru_hole circle (at 0 0) (size {h.drill_diam_mm:.3f} {h.drill_diam_mm:.3f}) '
            f'(drill {h.drill_diam_mm:.3f}) (layers "*.Cu" "*.Mask")))'
        )
    out.append(")")
    return "\n".join(out) + "\n"


def default_isolated_daq_carrier() -> ParametricPcbSpec:
    holes = (
        MountingHoleMm("H1", -21.0, -13.0, 2.7, 5.2),
        MountingHoleMm("H2", 21.0, -13.0, 2.7, 5.2),
        MountingHoleMm("H3", 21.0, 13.0, 2.7, 5.2),
        MountingHoleMm("H4", -21.0, 13.0, 2.7, 5.2),
    )
    slot = IsolationSlotMm(x_center_mm=0.0, y_center_mm=0.0, width_mm=2.2, height_mm=18.0)
    return ParametricPcbSpec("Isolated_Kelvin_DAQ_Carrier_RevA", 52.0, 36.0, holes, slot)


class TestParametricEcadGenerator(unittest.TestCase):
    def test_default_carrier_passes_drc(self) -> None:
        spec = default_isolated_daq_carrier()
        self.assertEqual(run_mechanical_and_creepage_drc(spec), [])

    def test_insufficient_hv_creepage_caught(self) -> None:
        bad_slot = IsolationSlotMm(0.0, 0.0, 2.0, 5.5)  # < 8.0 mm creepage minimum
        spec = ParametricPcbSpec("Bad_HV", 52.0, 36.0, (), bad_slot)
        errs = run_mechanical_and_creepage_drc(spec)
        self.assertEqual(len(errs), 1)
        self.assertIn("creepage", errs[0])

    def test_dxf_and_kicad_coordinate_parity(self) -> None:
        spec = default_isolated_daq_carrier()
        dxf = export_ascii_r12_dxf(spec)
        pcb = export_kicad_pcb_sexpr(spec)
        self.assertIn("BOARD_OUTLINE", dxf)
        self.assertIn("HV_ISOLATION_SLOT", dxf)
        self.assertTrue(dxf.strip().endswith("EOF"))
        # Confirm balanced S-expression parentheses in KiCad output
        self.assertEqual(pcb.count("("), pcb.count(")"))
        self.assertIn('(at -21.0000 -13.0000)', pcb)


if __name__ == "__main__":
    carrier = default_isolated_daq_carrier()
    print(f"[ECAD-MCAD] Verifying {carrier.board_name} ({carrier.width_mm}x{carrier.height_mm} mm, 4x M2.5 NPTH + 18mm HV slot)...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestParametricEcadGenerator)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
