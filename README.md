# lego_Spectometer_for_nic_parc_17_18

A compact, modular **"LEGO-style" 3D-printable mini-spectrometer** designed for **PH 3039** (Sri Lankan A/L & University Physics Practicals **No. 17** and **No. 18**):

1. **Experiment 17 — Angle of Minimum Deviation ($D$):** Measures deviation $d$ vs. angle of incidence $i$ across an equilateral glass prism ($A = 60^\circ$) to obtain $D_{\min}$ and compute $n_{\min} = \dfrac{\sin\left(\frac{A + D_{\min}}{2}\right)}{\sin(A/2)}$ (plus full Snell's-law nonlinear curve fit).
2. **Experiment 18 — Refractive Index by Critical Angle ($c$):** Sweeps $i$ smoothly using a `28BYJ-48` stepper motor while a plate-mounted diffuser photodiode (**Sensor R**) detects the total internal reflection (TIR) knee at $i_c$, yielding an independent measurement $n_{\text{crit}} = \sqrt{1 + \left(\frac{\sin i_c + \cos A}{\sin A}\right)^2}$ on the exact same prism and laser wavelength.

---

## Interactive Previews (Open Offline in Any Browser)

- **[`spectrometer_3d_viewer.html`](./spectrometer_3d_viewer.html)** — Interactive **Three.js 3D CAD Explorer** with exploded LEGO assembly view, live 3:1 gear kinematics, visible `AS5600` spinning N/S diametric magnets (`2.0 mm` air gap), live 3D laser ray tracing, and full non-printed electronics & wiring harness visualization.
- **[`prism_rig_design_report.html`](./prism_rig_design_report.html)** — Standalone interactive 2D optical simulator (Exp 17 & Exp 18 synchronized curves) and full design rationale report (printable to PDF).

---

## Repository Structure

```text
.
├── README.md
├── spectrometer_3d_viewer.html   # Interactive Three.js 3D CAD & wiring explorer
├── prism_rig_design_report.html  # Interactive 2D optics simulator + design report
├── refractive index and.pdf      # Practical handbook reference (Experiments 17 & 18)
└── cad/
    ├── build_spectrometer.py     # Parametric build123d CAD generator (all 12 parts)
    ├── build_topopt.py           # 2D Q4 SIMP FEA topology optimization generator (cad/stl_topopt/)
    ├── generate_viewer.py        # Packs build123d meshes into spectrometer_3d_viewer.html
    ├── assembly_meshes.json      # Generated Three.js mesh bundle
    ├── stl/                      # 12 standard watertight, flat-printable STL files (Anet A8 / Ender-6)
    ├── stl_topopt/               # 12 SIMP topology-optimized lightweight STL files (faster print, drop-in compatible)
    └── step/                     # 12 editable STEP CAD files
```

---

## Modular 3D-Printed "LEGO" Parts (12 Watertight STLs)

All optical components mount to **one unified flat baseplate** so the Laser, Prism mid-height, Sensor R diffuser window, and Manual Arm slit stay permanently co-planar at **`Z_BEAM = 34.0 mm`** (zero leveling screws required). All parts are pre-oriented flat at `Z = 0` and fit on a standard **Anet A8 (`220 × 220 mm`)** or **Creality Ender-6 (`250 × 250 mm`)** bed.

| STL File | Qty | Dimensions (mm) | Purpose |
|---|---:|---|---|
| `01_unified_baseplate.stl` | 1 | `196.0 × 180.0 × 19.0` | Sculpted lightweight 4 mm baseplate with truss cutouts (−42% PLA, `0%` overhang), stationary Ø28 mm arm collar, `608ZZ` seat, top-drop-in `28BYJ-48` opening, degree ticks, cable pass-through slots |
| `02_prism_table_gear.stl` | 1 | `99.7 × 99.7 × 9.5` | Lightened 48T (`m = 2.0`) geared prism deck (`3:1` w/ stepper → `0.029°`/half-step) + 40 mm prism pocket |
| `02b_center_shaft_pin.stl` | 1 | `9.6 × 9.6 × 26.2` | Double-D keyed Ø8 mm shaft through **dual `608ZZ`** bearings + sturdy Ø9.6 mm bottom cup (`1.6 mm` wall) holding magnet #1 (`2.0 mm` over `AS5600 #1`) |
| `03_sensor_r_diffuser_box.stl` | 1 | `24.0 × 23.0 × 18.0` | Fixed `2.0 mm` air gap beside prism base (`u = 27 mm` from vertex $B$); 18 mm white paper diffuser window → 1× `BPW34 #2` + outward rear wire spout |
| `04_stepper_pinion.stl` | 1 | `35.7 × 35.7 × 14.5` | 16T (`m = 2.0`) pinion pressing onto `28BYJ-48` 5 mm Double-D shaft (`7.5 mm` engagement) |
| `05_manual_detector_arm.stl` | 1 | `129.4 × 56.8 × 6.0` | Hand-guided arm pivoting on Ø28 mm collar (`0.35 mm` Anet A8 clearance) + 36T `3:1` gear sector + pointer |
| `06_arm_slit_head.stl` | 1 | `24.5 × 22.0 × 36.5` | 1.2 mm vertical slit + `BPW34 #1` housing at `Z_BEAM = 34 mm` + outward rear wire spout |
| `07_laser_mount_block.stl` | 1 | `24.0 × 26.0 × 41.0` | Clamps `KY-008` Ø6.5 mm barrel at `Z_BEAM = 34 mm` + front slot for white `1.5 mm` pinhole zeroing card |
| `08_arm_encoder_pinion.stl` | 1 | `27.6 × 27.6 × 10.7` | 12T (`m = 2.0`) pinion driven `3:1` by arm sector; holds diametric magnet #2 (`2.0 mm` over `AS5600 #2`) |
| `09_as5600_cradle.stl` | 2 | `28.4 × 39.0 × 7.0` | Plug-and-play cradle with **2 through-floor male header slots** (straight downward DuPont plugs!) + open side U-slots |
| `10_base_foot.stl` | 4 | `16.0 × 16.0 × 25.0` | Corner stand-off feet (`20 mm` clear under `AS5600` PCBs so straight female DuPont plugs connect cleanly from underneath) |
| `11_stepper_under_cradle.stl` | 1 | `45.0 × 34.0 × 12.5` | Anti-vibration bottom support cup clamping the `28BYJ-48` body from underneath via the same 2× `M3 × 25 mm` ear bolts |

**Recommended Anet A8 / Ender-6 print settings:** PLA, `0.2 mm` layer height, `2–3` walls, `15%` gyroid infill, **no supports** (use a `5 mm` brim on `01_unified_baseplate.stl`). Total estimated PLA mass across all 16 printed pieces: **~136 g** (~14% of a 1 kg spool).

---

## Hardware BOM & Wiring Architecture (Target < Rs. 5,000 LKR)

| Component | Qty | Role |
|---|---:|---|
| `28BYJ-48` 5V Stepper + `ULN2003` driver | 1 | Drives prism table via `3:1` printed gear (built-in `JST-XH 5P`) |
| `AS5600` Magnetic Encoder + Ø6×2.5 mm diametric magnet | 2 | **Power at `3.3V` from Arduino `3.3V` pin!** `#1` prism angle (I2C `A4/A5`); `#2` manual arm angle (Analog `OUT` → `A0`, `3:1` geared) |
| `BPW34` Silicon Photodiode | 2 | `#1` Arm slit detector (Exp 17); `#2` Sensor R diffuser box (Exp 18) |
| `LM358` DIP-8 Dual Op-Amp IC + resistors/caps | 1 | 2-channel DC photodiode amplifier on breadboard (`A1`, `A2`) |
| `KY-008` 650 nm 5 mW Red Laser Module | 1 | Fixed collimated source switched via `D6` + NPN transistor (ambient cancellation) |
| `5V` Buzzer | 1 | Audio peak-lock & sweep alert (`D7`) |
| `608ZZ` Deep Groove Ball Bearing (`8×22×7 mm`) | 2 | Stacked vertically inside the `15 mm` center collar (`14 mm` dual-bearing column → zero prism table wobble) |
| `LM2596` / `Mini360` 5V Buck Converter + `2× 18650` casing | 1 | Steps `7.4–8.4V` battery pack down to `5.0V` exclusively for `ULN2003` (common `GND` only; Arduino logic runs cleanly on USB `5V`) |
| `JST-XH 2.54 mm` Connector Sets + M3×10/16/25 screws & nuts | 4× 2P, 2× 4P | Plug-and-play LEGO wire harness into standard breadboard / Arduino DuPont headers |

---

## Regenerating the Parametric CAD & 3D Viewer

Requires Python 3.10–3.12 with `build123d`, `trimesh`, and `numpy`:

```bash
python3.12 -m venv .venv_cad
.venv_cad/bin/pip install build123d trimesh numpy
.venv_cad/bin/python cad/build_spectrometer.py
.venv_cad/bin/python cad/generate_viewer.py
```
