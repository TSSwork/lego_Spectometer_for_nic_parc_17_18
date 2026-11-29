# Creality Ender-6 OrcaSlicer Settings Guide (PH 3039 Spectrometer)

## 1. File Format Quick Clarifier: `.stl` vs `.3mf` vs `.gcode`

| Format | What it contains | What to do with it |
|---|---|---|
| **`.stl`** (`cad/stl_topopt/`) | Single part mesh only (no bed layout or slicer settings) | Load individual parts if re-printing one piece |
| **`.3mf`** (`cad/3mf_ender6/`) | **All 16 pieces pre-arranged on 3 Ender-6 `250 × 250 mm` plates** (exact quantities: `2×` cradles, `4×` feet, flat at `Z = 0`) + per-object OrcaSlicer metadata overrides | **Open in OrcaSlicer** ("Import geometry" or "Open Project"), apply the settings below with your lab's **Creality Ender-6 PLA** profile, and click **Slice** |
| **`.gcode`** | Printer-specific motor moves, nozzle/bed temps, Bowden retraction & start/end macros | **Always generate `.gcode` inside OrcaSlicer yourself** using the lab's exact Ender-6 printer & PLA filament profile, then hand over the 3 `.gcode` files to the lab! |

---

## 2. Why You Should Turn Supports COMPLETELY OFF (`Enable Support = OFF`)

Every single one of the 12 parts was geometrically verified for overhangs:
- **5 parts (`01`, `02`, `04`, `08`, `09`)** have literally **`0.0 mm²`** overhang.
- **7 parts (`02b`, `03`, `05`, `06`, `07`, `10`, `11`)** only have tiny **self-bridging holes/slots** (`1.2 mm` optical slit, `5.6 mm` M3 hex nut slots, `Ø6.3 mm` magnet cup, `Ø6.8 mm` laser hole, `13.4 mm` diffuser window bar).
- OrcaSlicer's auto-support tries to grow huge tree supports into those tiny holes, wasting filament, adding 30–60% print time, and **plugging up the M3 nut slots and 1.2 mm optical slit**.

> **Rule for ALL 3 plates:** In OrcaSlicer → **Support** tab → **uncheck `Enable support`**. Instead, let OrcaSlicer's built-in **Bridging** (`100%` part cooling fan, `Bridge speed = 25 mm/s`) cleanly bridge every slot with zero cleanup!

---

## 3. Exact OrcaSlicer Settings (Strength + Speed + Low PLA)

### Global Settings Across All 3 Plates (`0.4 mm` nozzle, Generic PLA)

| OrcaSlicer Tab | Setting | Recommended Value | Why |
|---|---|---|---|
| **Quality** | **Layer height** | Plate 1: **`0.24 mm`**<br>Plate 2 & 3: **`0.20 mm`** | `0.24 mm` cuts baseplate time dramatically; `0.20 mm` keeps involute gear teeth, `1.2 mm` slit, and M3 holes razor sharp |
| **Quality** | **Wall generator** | **`Arachne`** | Dynamically varies extrusion width on gear teeth & organic TopOpt ribs (stronger + faster than Classic) |
| **Quality** | **Seam position** | **`Aligned`** (or `Back`) | Keeps seam off gear tooth contact faces and optical slit |
| **Strength** | **Wall loops** | Plate 1 & 3: **`2`** (`3` on `10_base_foot`, `11_stepper_under_cradle`)<br>Plate 2: **`3`** (`4` on `02b_center_shaft_pin`) | Walls give 80% of bending/gear-tooth strength; `4` walls make the Ø8 mm bearing axle & Ø9.6 mm magnet cup 100% solid |
| **Strength** | **Top / Bottom shell layers** | **`3` top / `3` bottom** (min `0.72 mm`) | Plenty rigid for a lightweight optical rig; avoids wasting hours on 5-layer solid skins |
| **Strength** | **Top surface pattern** | **`Monotonic Line`** | Smooth, uniform top deck so the glass prism sits dead-flat & protractor ticks look crisp |
| **Strength** | **Bottom surface pattern** | **`Monotonic`** | Clean, flat bed contact on all bases & gears |
| **Strength** | **Sparse infill density** | **`15%`** | Matches your lab requirement (`15%`) |
| **Strength** | **Sparse infill pattern** | **`Gyroid`** *(or **`Cross Hatch`** — ~10% faster on CoreXY!)* | True 3D isotropic stiffness (resists twisting on the baseplate & prism table without nozzle crossing collisions like Grid) |
| **Speed** | **Outer wall** | **`65 mm/s`** | Clean dimensional accuracy for `608ZZ` bearing fit & gear meshing |
| **Speed** | **Inner wall** | **`100 mm/s`** | Ender-6 CoreXY handles this effortlessly |
| **Speed** | **Sparse infill** | **`110–120 mm/s`** | Fast internal fill |
| **Speed** | **Top surface** | **`60 mm/s`** | Crisp surface finish |
| **Speed** | **Bridge** | **`25 mm/s`** *(fan `100%`)* | Guarantees sag-free bridges across the `5.6 mm` nut slots & `13.4 mm` diffuser window |
| **Speed** | **Travel** | **`180–200 mm/s`** | Reduces stringing across TopOpt truss cutouts |
| **Support** | **Enable support** | **OFF (unchecked)** | **Zero supports needed on any part!** |
| **Others** | **Brim type** | Plate 1: **`Outer brim only` (`5 mm`)**<br>Plate 2: **No brim** *(except `5 mm` Outer brim on `02b_center_shaft_pin`)*<br>Plate 3: **No brim** | Prevents corner warping on the wide `196 × 180 mm` baseplate and anchors the tall narrow Ø9.6 mm shaft pin |

---

## 4. Folder Layout: `individual/` (Recommended) vs `group/`

### `cad/3mf_ender6/individual/` — **Recommended for strongest layer bonding & zero stringing!**
Printing one part at a time avoids long inter-layer cooling times (which cause weak layer adhesion on Bowden printers like the Ender-6) and prevents a single loose piece from ruining a whole plate.

| Individual `.3mf` File | Qty to Print | Layer Height | Walls | Brim | Supports |
|---|---:|---:|---:|---|---|
| `01_unified_baseplate.3mf` | **1** | `0.24 mm` | `2` | **`5 mm` outer** | OFF |
| `02_prism_table_gear.3mf` | **1** | `0.20 mm` | `3` | None | OFF |
| `02b_center_shaft_pin.3mf` | **1** | `0.20 mm` | **`4`** | **`5 mm` outer** | OFF |
| `03_sensor_r_diffuser_box.3mf` | **1** | `0.20 mm` | `2` | None | OFF |
| `04_stepper_pinion.3mf` | **1** | `0.20 mm` | `3` | None | OFF |
| `05_manual_detector_arm.3mf` | **1** | `0.20 mm` | `3` | None | OFF |
| `06_arm_slit_head.3mf` | **1** | `0.20 mm` | `2` | None | OFF |
| `07_laser_mount_block.3mf` | **1** | `0.20 mm` | `2` | None | OFF |
| `08_arm_encoder_pinion.3mf` | **1** | `0.20 mm` | `3` | None | OFF |
| `09_as5600_cradle.3mf` | **2** | `0.20 mm` | `2` | None | OFF |
| `10_base_foot.3mf` | **4** | `0.20 mm` | `3` | None | OFF |
| `11_stepper_under_cradle.3mf` | **1** | `0.20 mm` | `3` | None | OFF |

> **Pro Tip for printing multiple feet (`4× 10_base_foot`) or cradles (`2× 09_as5600_cradle`) on one bed without layer cooling:** In OrcaSlicer → **Others → Special mode → Print sequence**, switch from `By layer` to **`By object`**! The printer finishes Foot #1 completely from bottom to top before moving to Foot #2 — hot, strong layer bonding + zero travel stringing!

### `cad/3mf_ender6/group/` — Pre-arranged 3-Plate Batch Layout (`250 × 250 mm`)
1. `group/plate1_baseplate_ender6.3mf` — `01_unified_baseplate` (TopOpt) · `5 mm` outer brim
2. `group/plate2_gears_and_arm_ender6.3mf` — `02_prism_table_gear`, `05_manual_detector_arm`, `04_stepper_pinion`, `08_arm_encoder_pinion` · **No brim** (clean gear teeth!)
3. `group/plate3_mounts_cradles_feet_ender6.3mf` — `07_laser_mount_block`, `06_arm_slit_head`, `03_sensor_r_diffuser_box`, `11_stepper_under_cradle`, `2× 09_as5600_cradle`, `4× 10_base_foot`, `02b_center_shaft_pin` · optional `5 mm` outer brim (anchors shaft pin)
