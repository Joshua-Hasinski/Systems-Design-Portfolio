# Maxwell Kinematic LRU Coupling, Parametric Code-CAD & 0.1 mm 3D Metrology

**Target Roles:** CAD Drafter / Mechanical Designer, Optical & Dimensional Metrology QA, Manufacturing / R&D Technician  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 4** (*Artec 0.1 mm 3D Scanning, Mitutoyo GD&T*) & **Section 5** (*Maxwell Kinematic V-Grooves, `build123d` STEP Export, `PA12-CF` / `Ti-6Al-4V` / `FKM`*).

---

## 1. Interactive 3D Mesh Preview & Parametric STEP Source
- **[Maxwell_Kinematic_LRU_Base.stl](./Maxwell_Kinematic_LRU_Base.stl)** — Watertight `2-manifold` (`V - E + F = 2`, `3,240`-triangle) `60.0 mm` OD x `14.0 mm` H kinematic receptor flange featuring **three `120-deg` radial `90-deg` V-grooves**, a continuous **`2.0 mm` annular `IP67` O-ring sealing dam**, an **`AS568-028` `FKM` gland step**, and a **`22.0 mm` ID central `24-pin` dry-break pogo bay** (renders natively in GitHub's browser 3D viewer).
- **[maxwell_kinematic_lru_mount.py](./maxwell_kinematic_lru_mount.py)** — Parametric **`build123d` (OpenCASCADE BREP)** Python CAD generator exporting exact `ISO 10303-21` `.step` solids and running dimensional GD&T stack-up checks.

---

## 2. Mechanical & Metrology Stack-Up Calculations
| Design Parameter | Specification | Engineering Justification |
| :--- | :--- | :--- |
| **Kinematic Constraint Count** | `3` radial V-grooves (`0, 120, 240 deg`) x `2` walls = **`6` contact normals** | `DOF = 6 - 6 = 0` (exact constraint; eliminates four-bolt flange warp, sub-micron center repeatability) |
| **Thermal Strain Decoupling** | `PA12-CF` (`25 ppm/K`) vs. `Ti-6Al-4V` (`8.6 ppm/K`) over `dT = 35 C` | Absorbs **`28.70 um`** of radial differential expansion across a `50.0 mm` pitch circle via stress-free groove sliding |
| **Elastomer Face-Seal Squeeze** | `AS568-028` `FKM` (`Viton`), `CS = 1.78 mm`, gland depth = `1.38 mm` | **`0.40 mm` (`22.5%`) squeeze** inside continuous `r = 15.5..17.5 mm` sealing dam (ideal `18%-25%` static seal window) |
| **Non-Magnetic Hardware** | `Ti-6Al-4V` (Grade 5 Titanium) Torx + non-magnetic heat-set inserts | Zero ferromagnetic distortion of Hall-effect seating interlocks & `6-axis` inertial sensors |
| **3D Scan & Optical Inspection** | **`0.1 mm` structured-light scan** (`Artec Eva Lite`) + **Mitutoyo 2-axis scope** | Physical scan registration performed at **Kent State University Design Innovation Hub**; GD&T verified optically |

~~~mermaid
flowchart LR
    MESH["0.1 mm Artec 3D Scan (Kent State DI Hub)"] --> BREP["build123d OpenCASCADE BREP -> ISO 10303-21 STEP"]
    BREP --> DAM["Continuous 360-Deg FKM Sealing Dam (22.5% AS568-028 Squeeze)"]
    DAM --> VGRV["Outer 3x 120-Deg Maxwell V-Grooves (28.70 um Thermal Slide)"]
    VGRV --> GDT["Mitutoyo 2-Axis Optical Scope & Comparator Verification"]
~~~

---

## 3. Run the GD&T Stack-Up Audit (and Optional STEP Export)
~~~bash
python3 maxwell_kinematic_lru_mount.py
~~~
