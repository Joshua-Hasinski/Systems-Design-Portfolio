# Low-RAM 3D Scan Outlier Filtering, Datum Alignment & Volumetric CAD Clearance Solver

**Target Roles:** Mechanical CAD Technician / Drafter, Dimensional & Optical Metrology QA, Manufacturing Test Technician  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 4** (*Structured-Light 0.1 mm 3D Scanning*) & **Section 5** (*Parametric 3D CAD, Tolerance Stack-Up & Fastener Boss Verification*).

---

## 1. Engineering Problem: Raw Structured-Light Scan Artifacts & Multi-Part CAD Interference
Raw `0.1 mm` structured-light 3D point-cloud meshes (`Artec Eva Lite` / `.stl` / `.gltf`) exported from benchtop metrology sessions contain disconnected floating reflection artifacts ("scan confetti"), arbitrary coordinate-frame tilts, and occasional meter-vs-millimeter (`0.001x`) export scale mismatches. Once imported into parametric assemblies (`build123d` / `STEP`), internal fasteners (such as `M3` `Ti-6Al-4V` Torx screws and knurled heat-set inserts) must also be checked for solid-body interference (`overlap_vol_mm3 == 0.0`) and minimum boss wall thickness.

Adapted from my Linux Crostini (`penguin`) 3D metrology pre-processor and STEP assembly solver, `pointcloud_datum_and_clearance_solver.py` implements:
1. **Graph Connected-Component Scan "Confetti" Stripping:** Uses `O(F)` vertex-adjacency breadth-first traversal to isolate the primary scanned fixture shell and discard floating optical noise islands without loading heavy external C++ mesh libraries.
2. **Automatic Metric Scale-Factor Locking (`m` vs. `mm`):** Detects sub-unity bounding spans exported in meters and locks geometry to canonical millimeters (`1000.0x`) before CAD registration.
3. **Volumetric Solid Interference (`overlap_vol_mm3`) & Heat-Set Boss Wall Audit:** Computes exact 3D bounding-box intersection volumes across placed PCB/housing/fastener solids and enforces minimum radial polymer wall thickness (`>= 1.60 mm` in `PA12-CF`) around heat-set threaded inserts.

~~~mermaid
flowchart LR
    RAW["Raw 0.1 mm 3D Scan Mesh (STL / Point Cloud)"] --> BFS["Connected-Component Filter (Strip Floating Noise Islands)"]
    BFS --> UNIT["Metric Scale Lock (Auto-Normalize m -> mm)"]
    UNIT --> DATUM["Centroid & Primary Datum Plane Registration"]
    DATUM --> CLEAR{"3D Interference & Boss Wall Check (overlap_vol_mm3 == 0)"}
    CLEAR -->|Pass| STEP["Approved Reference Mesh for build123d STEP Assembly"]
~~~

---

## 2. Run the 3D Metrology & Clearance Verification Suite
~~~bash
python3 pointcloud_datum_and_clearance_solver.py
~~~
