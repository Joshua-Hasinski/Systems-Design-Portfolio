# Programmatic ECAD-to-MCAD Board Generator (AutoCAD R12 DXF & KiCad `.kicad_pcb`)

**Target Roles:** CAD / ECAD Drafter, Electro-Mechanical Packaging Technician, PCB & Test-Fixture Layout Designer  
**Atlas Traceability:** [Engineering_Competency_Atlas_2027.md](../Engineering_Competency_Atlas_2027.md) — **Section 2** (*5 kVrms Creepage Routing & MCPCB Layout*) & **Section 5** (*Programmatic Code-CAD & Tolerance Stack-Up*).

---

## 1. Engineering Problem: Eliminating Manual ECAD-to-MCAD Mounting-Hole & Creepage Drift
When mechanical enclosures (`build123d` / `STEP`) and sensor carrier PCBs are drawn manually in separate tools, mounting-hole pitch circles, connector cutouts, and high-voltage isolation slots frequently drift out of tolerance across revisions.

Adapted from my multi-stage ECAD/MCAD build pipeline, `ecad_dxf_kicad_board_generator.py` compiles a **single parametric Python dimensional specification** simultaneously into:
1. **AutoCAD `R12` ASCII `.dxf` Mechanical Fabrication Drawing:** Emits `HEADER`, `ENTITIES`, closed `LINE`/`CIRCLE` board outlines, `M2.5` mounting bores, and routed `IEC 61010-1` air-gap isolation slots on dedicated CAD layers (`BOARD_OUTLINE`, `MOUNT_DRILLS`, `HV_ISOLATION_SLOT`).
2. **Native KiCad 7/8 S-Expression `.kicad_pcb` Layout File:** Generates exact `(gr_line ... (layer "Edge.Cuts"))` board geometry, routed dielectric creepage cutouts (`>= 8.0 mm` reinforced creepage barrier for `ADuM4165BRIZ` straddling), and non-plated through-hole (`np_thru_hole`) mounting footprints guaranteed to match the mechanical `STEP` boss coordinates to `0.001 mm`.

~~~mermaid
flowchart LR
    SPEC["Single Python Parametric Spec (Outline, M2.5 Drills, 8.5 mm Creepage Slot)"] --> CHECK{"IEC 61010-1 Creepage & Edge-Margin Rule Check"}
    CHECK -->|Verified| DXF["AutoCAD R12 ASCII .dxf (Mechanical QA & Laser/Waterjet)"]
    CHECK -->|Verified| KICAD["KiCad S-Expression .kicad_pcb (Edge.Cuts + NPTH Footprints)"]
    DXF & KICAD --> STEP["Zero-Drift Fit Inside build123d STEP Housing"]
~~~

---

## 2. Run the Parametric DXF & KiCad DRC Verification Suite
~~~bash
python3 ecad_dxf_kicad_board_generator.py
~~~
