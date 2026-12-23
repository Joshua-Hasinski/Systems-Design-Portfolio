#!/usr/bin/env python3
"""
pointcloud_datum_and_clearance_solver.py
Zero-Dependency 3D Scan Mesh Pre-Processor & CAD Assembly Interference Verifier:
  1. Connected-component breadth-first mesh filtering (stripping floating scan "confetti").
  2. Automatic meter-to-millimeter (`1000.0x`) metric scale-factor locking & datum centering.
  3. Exact 3D AABB volumetric overlap (`overlap_vol_mm3`) & heat-set insert wall-thickness checks.
"""

from collections import defaultdict, deque
from dataclasses import dataclass
import sys
from typing import Dict, List, Set, Tuple
import unittest


Point3D = Tuple[float, float, float]
Triangle = Tuple[Point3D, Point3D, Point3D]


@dataclass(frozen=True)
class SolidBBoxMm:
    part_id: str
    xmin: float
    ymin: float
    zmin: float
    xmax: float
    ymax: float
    zmax: float


def isolate_primary_mesh_and_strip_confetti(triangles: List[Triangle]) -> Tuple[List[Triangle], int]:
    """Keeps the largest vertex-connected triangle component and strips disconnected scan noise."""
    if not triangles:
        return [], 0

    vert_to_tris: Dict[Point3D, List[int]] = defaultdict(list)
    for idx, tri in enumerate(triangles):
        for v in tri:
            q_v = (round(v[0], 5), round(v[1], 5), round(v[2], 5))
            vert_to_tris[q_v].append(idx)

    visited: Set[int] = set()
    components: List[List[int]] = []

    for start_idx in range(len(triangles)):
        if start_idx in visited:
            continue
        comp: List[int] = []
        queue: deque[int] = deque([start_idx])
        visited.add(start_idx)
        while queue:
            cur = queue.popleft()
            comp.append(cur)
            for v in triangles[cur]:
                q_v = (round(v[0], 5), round(v[1], 5), round(v[2], 5))
                for nbr in vert_to_tris[q_v]:
                    if nbr not in visited:
                        visited.add(nbr)
                        queue.append(nbr)
        components.append(comp)

    components.sort(key=len, reverse=True)
    kept_indices = set(components[0])
    cleaned = [triangles[i] for i in range(len(triangles)) if i in kept_indices]
    removed_islands = len(components) - 1
    return cleaned, removed_islands


def lock_metric_scale_and_register_datum(triangles: List[Triangle]) -> Tuple[List[Triangle], float]:
    """Normalizes meter-exported scans (< 1.5 unit max span) to mm and registers Z_min = 0.0 datum."""
    verts = [v for tri in triangles for v in tri]
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    max_span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    scale = 1000.0 if 0.005 <= max_span <= 1.5 else 1.0

    cx = ((min(xs) + max(xs)) * 0.5) * scale
    cy = ((min(ys) + max(ys)) * 0.5) * scale
    z_floor = min(zs) * scale

    registered: List[Triangle] = []
    for tri in triangles:
        new_tri = tuple(
            (round(v[0] * scale - cx, 4), round(v[1] * scale - cy, 4), round(v[2] * scale - z_floor, 4))
            for v in tri
        )
        registered.append(new_tri)  # type: ignore[arg-type]
    return registered, scale


def overlap_vol_mm3(a: SolidBBoxMm, b: SolidBBoxMm) -> float:
    dx = max(0.0, min(a.xmax, b.xmax) - max(a.xmin, b.xmin))
    dy = max(0.0, min(a.ymax, b.ymax) - max(a.ymin, b.ymin))
    dz = max(0.0, min(a.zmax, b.zmax) - max(a.zmin, b.zmin))
    return round(dx * dy * dz, 6)


def verify_heatset_insert_boss(boss_od_mm: float, insert_bore_mm: float, min_wall_mm: float = 1.60) -> Tuple[bool, float]:
    radial_wall = (boss_od_mm - insert_bore_mm) * 0.5
    return (radial_wall + 1e-9 >= min_wall_mm), round(radial_wall, 3)


class TestPointCloudAndClearanceSuite(unittest.TestCase):
    def test_confetti_noise_islands_stripped(self) -> None:
        # 3 connected triangles forming fixture corner + 1 detached reflection artifact far away
        main_shell: List[Triangle] = [
            ((0.0, 0.0, 0.0), (0.050, 0.0, 0.0), (0.0, 0.050, 0.0)),
            ((0.050, 0.0, 0.0), (0.050, 0.050, 0.0), (0.0, 0.050, 0.0)),
            ((0.0, 0.0, 0.0), (0.0, 0.050, 0.0), (0.0, 0.0, 0.020)),
        ]
        confetti: List[Triangle] = [((0.400, 0.400, 0.400), (0.401, 0.400, 0.400), (0.400, 0.401, 0.400))]
        cleaned, islands_removed = isolate_primary_mesh_and_strip_confetti(main_shell + confetti)
        self.assertEqual(len(cleaned), 3)
        self.assertEqual(islands_removed, 1)

        # Verify meter -> millimeter auto-scaling (0.050 m -> 50.0 mm) and Z=0 datum floor lock
        reg, scale = lock_metric_scale_and_register_datum(cleaned)
        self.assertEqual(scale, 1000.0)
        min_z = min(v[2] for tri in reg for v in tri)
        max_z = max(v[2] for tri in reg for v in tri)
        self.assertEqual(min_z, 0.0)
        self.assertEqual(max_z, 20.0)

    def test_assembly_interference_caught_and_cleared(self) -> None:
        pcb = SolidBBoxMm("AFE_Carrier_PCB", -18.0, -12.0, 4.0, 18.0, 12.0, 5.6)
        good_screw = SolidBBoxMm("M3_Ti64_Torx", 19.5, -10.0, 0.0, 22.5, -7.0, 8.0)
        clashing_screw = SolidBBoxMm("M3_Bad_Placement", 16.5, -10.0, 2.0, 19.5, -7.0, 8.0)
        self.assertEqual(overlap_vol_mm3(pcb, good_screw), 0.0)
        self.assertGreater(overlap_vol_mm3(pcb, clashing_screw), 0.0)

    def test_pa12cf_heatset_boss_wall_margin(self) -> None:
        # M3 knurled insert bore = 4.0 mm -> 8.0 mm OD boss gives 2.0 mm radial wall (PASS)
        ok_good, wall_good = verify_heatset_insert_boss(boss_od_mm=8.0, insert_bore_mm=4.0)
        self.assertTrue(ok_good)
        self.assertEqual(wall_good, 2.0)
        ok_thin, _ = verify_heatset_insert_boss(boss_od_mm=6.2, insert_bore_mm=4.0)
        self.assertFalse(ok_thin)


if __name__ == "__main__":
    print("[3D-METROLOGY] Running scan confetti filter, metric datum lock & CAD interference suite...")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestPointCloudAndClearanceSuite)
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
