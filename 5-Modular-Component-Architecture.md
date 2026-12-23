# 5. Toolless LRU Modularity, Maxwell Kinematic Couplings & 0.1 mm 3D Metrology

**Atlas Traceability:** Cross-references [Engineering_Competency_Atlas_2027.md](./Engineering_Competency_Atlas_2027.md) — **Section 4** (*Artec 0.1 mm Structured-Light 3D Scanning & Mitutoyo Optical GD&T*), **Section 5** (*Maxwell Kinematic V-Grooves, `build123d` STEP Export, `Ti-6Al-4V` Fastening*), and **Section 6** (*`PA12-CF` / `PEEK`*).

---

## Engineering Problem: Micron Optical Alignment vs. Rapid Field Serviceability
High-duty optical sensor heads, battery cartridges, and fluidic/pneumatic manifolds require cleaning or calibration far more frequently than structural machine frames. Conventional 4-bolt flanges introduce two maintenance failure modes:

1. **Over-Constrained Thermal & Bolting Warp:** Torquing four M3 screws across dissimilar materials (`PA12-CF` carbon-reinforced nylon at `25 ppm/K` vs. `Ti-6Al-4V` Grade 5 Titanium at `8.6 ppm/K`) induces **`28.70 um`** of differential radial strain across a `50.0 mm` pitch circle over a `35 C` operating rise—knocking optical boresights out of alignment.
2. **Ferromagnetic Sensor Interference:** Standard alloy-steel fasteners distort local Hall-effect seating interlocks and nearby `6-axis` inertial sensors.

### The Cartridge & Maxwell Kinematic Coupling Solution
- **Exact `6-DOF` Constraint (`DOF = 6 - 6 = 0`):** Three `Ti-6Al-4V` hemisphere pins engage three radial `90-deg` V-grooves spaced at `120 deg` (`0, 120, 240 deg`), preloaded by a central magnetic/detent latch. Each sphere-in-groove pair constrains `2` contact normals (`3 x 2 = 6` constraints), allowing differential radial thermal growth to slide stress-free along the groove axes while holding sub-micron center repeatability.
- **24-Pin Dry-Break Pogo Bay & Hall Seated-Interlock:** Power and high-speed differential lines cross a central `FKM`-sealed `24-pin` gold pogo receptor; high-energy strobe/actuator rails remain hardware-inhibited until a solid-state Hall latch confirms full mechanical seating.
- **Physical `0.1 mm` Structured-Light Scan Registration:** Mating enclosure contours are registered against **`0.1 mm` structured-light 3D point-cloud meshes** captured at the **Kent State University Design Innovation Hub** (`Artec Eva Lite` / `Artec Studio 15`) and verified on `2-axis` Mitutoyo optical inspection equipment prior to `PA12-CF` fabrication.

~~~mermaid
flowchart TB
    SCAN["0.1 mm Artec Structured-Light 3D Scan (Kent State DI Hub Point-Cloud Mesh)"] --> CAD["Parametric Code-CAD (build123d / STEP) PA12-CF Frame + Ti-6Al-4V Non-Magnetic Inserts"]
    CAD --> KIN["3x 120-Deg Maxwell V-Groove Interface (6 Contact Normals -> Zero Over-Constraint)"]
    KIN --> SEAL["AS568-028 FKM O-Ring Dam (22.5% Squeeze) + 24-Pin Gold Pogo Receptor"]
    SEAL --> HALL{"Hall-Effect Seated Interlock Confirmed?"}
    HALL -->|No (Unseated)| SAFE["High-Energy & Strobe Rails Physically Inhibited"]
    HALL -->|Yes (Locked)| RUN["Enable SPI / GMSL2 / Power Telemetry"]
~~~

---

## Interactive 3D CAD Model & Parametric Source
- **Spin the 3D Mesh Right in GitHub:** [Maxwell_Kinematic_LRU_Base.stl](./Kinematic-LRU-CAD-and-3D-Metrology/Maxwell_Kinematic_LRU_Base.stl)
- **Inspect the `build123d` STEP Generator:** [maxwell_kinematic_lru_mount.py](./Kinematic-LRU-CAD-and-3D-Metrology/maxwell_kinematic_lru_mount.py)
