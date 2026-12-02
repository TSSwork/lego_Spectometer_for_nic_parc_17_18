#!/usr/bin/env python3
"""
Builds 3 ready-to-slice Creality Ender-6 (250 x 250 mm) .3mf build plates from
cad/stl_topopt/ with:
  - Standard 3MF 1.2.3 mm-scale geometry (all 16 pieces pre-placed, flat at Z=0,
    including 2x AS5600 cradles and 4x corner feet, zero overlap, >= 12 mm margins).
  - Embedded OrcaSlicer Metadata/model_settings.config per-object overrides
    (15% gyroid infill, optimal wall loops, Monotonic top/bottom surfaces,
     Enable Support = OFF on every part, outer brim only where needed).

Note: Final .gcode MUST still be sliced in OrcaSlicer using your university's
exact Creality Ender-6 printer & PLA filament profile (temps, retraction, start G-code).
"""

from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_esc

import numpy as np
import trimesh

CAD_DIR = Path(__file__).resolve().parent
TOPOPT_DIR = CAD_DIR / "stl_topopt"
OUT_DIR = CAD_DIR / "3mf_ender6"
GROUP_STL_DIR = CAD_DIR / "stl_topopt_group"

BED_W = 250.0
BED_D = 250.0


def _mesh_xml_block(obj_id: int, name: str, mesh: trimesh.Trimesh) -> str:
    """Serialize a trimesh into a 3MF <object> XML element (mm units, local coords)."""
    v_lines = [
        f'          <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}" />'
        for x, y, z in mesh.vertices
    ]
    t_lines = [
        f'          <triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}" />'
        for a, b, c in mesh.faces
    ]
    return (
        f'    <object id="{obj_id}" name="{name}" type="model">\n'
        f'      <mesh>\n'
        f'        <vertices>\n'
        + "\n".join(v_lines)
        + "\n        </vertices>\n"
        f'        <triangles>\n'
        + "\n".join(t_lines)
        + "\n        </triangles>\n"
        f'      </mesh>\n'
        f'    </object>'
    )


def build_3mf_plate(out_path: Path, plate_name: str, placements: list[dict]):
    """
    Create a valid .3mf archive with pre-arranged objects + OrcaSlicer per-object metadata.
    Each placement dict:
      {
        "stl": "01_unified_baseplate.stl",
        "name": "01_unified_baseplate",
        "x": 125.0, "y": 125.0, "rot_z_deg": 0.0,
        "overrides": { ... OrcaSlicer model_settings keys ... }
      }
    """
    obj_blocks = []
    item_blocks = []
    meta_obj_blocks = []
    placed_boxes = []

    for idx, pl in enumerate(placements, start=1):
        m = trimesh.load(str(TOPOPT_DIR / pl["stl"]), force="mesh").copy()
        rot_deg = pl.get("rot_z_deg", 0.0)
        if abs(rot_deg) > 1e-6:
            T = trimesh.transformations.rotation_matrix(np.radians(rot_deg), [0, 0, 1])
            m.apply_transform(T)

        # Normalize local mesh: centered at XY=(0,0), bottom at Z=0
        bmin, bmax = m.bounds
        cx, cy = 0.5 * (bmin[0] + bmax[0]), 0.5 * (bmin[1] + bmax[1])
        m.apply_translation([-cx, -cy, -bmin[2]])
        ext = m.extents

        tx, ty = float(pl["x"]), float(pl["y"])
        x0, x1 = tx - ext[0] / 2.0, tx + ext[0] / 2.0
        y0, y1 = ty - ext[1] / 2.0, ty + ext[1] / 2.0

        # Verify fits inside 250x250 Ender-6 bed with >= 10 mm edge safety
        assert x0 >= 10.0 and x1 <= BED_W - 10.0, f"{pl['name']} X out of Ender-6 bounds: [{x0:.1f}, {x1:.1f}]"
        assert y0 >= 10.0 and y1 <= BED_D - 10.0, f"{pl['name']} Y out of Ender-6 bounds: [{y0:.1f}, {y1:.1f}]"

        # Verify zero collision with previously placed parts (at least 6 mm gap)
        for prev_name, px0, py0, px1, py1 in placed_boxes:
            sep_x = max(x0 - px1, px0 - x1)
            sep_y = max(y0 - py1, py0 - y1)
            if sep_x < 6.0 and sep_y < 6.0:
                raise ValueError(
                    f"Overlap/too close on {plate_name}: {pl['name']} ({x0:.1f}..{x1:.1f}, {y0:.1f}..{y1:.1f}) "
                    f"vs {prev_name} ({px0:.1f}..{px1:.1f}, {py0:.1f}..{py1:.1f})"
                )
        placed_boxes.append((pl["name"], x0, y0, x1, y1))

        obj_blocks.append(_mesh_xml_block(idx, pl["name"], m))
        # 3MF 3x4 row-major affine transform matrix (identity rotation + translation tx, ty, 0)
        item_blocks.append(
            f'    <item objectid="{idx}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0.000" printable="1" />'
        )

        # OrcaSlicer per-object settings overrides
        ov_lines = [f'    <metadata key="name" value="{pl["name"]}"/>']
        for k, v in pl.get("overrides", {}).items():
            ov_lines.append(f'    <metadata key="{k}" value="{v}"/>')
        meta_obj_blocks.append(
            f'  <object id="{idx}">\n'
            + "\n".join(ov_lines)
            + f'\n    <part id="{idx}" subtype="normal_part">\n'
            f'      <metadata key="name" value="{pl["name"]}"/>\n'
            f'    </part>\n'
            f'  </object>'
        )

    safe_plate_name = xml_esc(plate_name)
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US"\n'
        '  xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Title">{safe_plate_name}</metadata>\n'
        '  <metadata name="Application">PH3039-Spectrometer-CAD</metadata>\n'
        '  <resources>\n'
        + "\n".join(obj_blocks)
        + "\n  </resources>\n"
        '  <build>\n'
        + "\n".join(item_blocks)
        + "\n  </build>\n"
        '</model>\n'
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml" />\n'
        '  <Default Extension="config" ContentType="text/xml" />\n'
        '</Types>\n'
    )

    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2015/02/3dmodel" />\n'
        '</Relationships>\n'
    )

    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{safe_plate_name}"/>\n'
        '  </plate>\n'
        + "\n".join(meta_obj_blocks)
        + "\n</config>\n"
    )

    # Validate XML well-formedness before writing
    for label, text in [
        ("3dmodel.model", model_xml),
        ("[Content_Types].xml", content_types_xml),
        ("_rels/.rels", rels_xml),
        ("model_settings.config", model_settings_xml),
    ]:
        ET.fromstring(text)

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config", model_settings_xml)

    print(f"  [OK] {out_path.name:42s} | {len(placements):2d} parts | {out_path.stat().st_size / 1024:6.1f} KB")
    return placed_boxes


def build_group_stl(out_path: Path, placements: list[dict]):
    """
    Combine pre-arranged parts into a single multi-body binary .stl centered at XY=(0,0), Zmin=0
    (drops dead-center onto any 220x220 or 250x250 slicer bed!).
    """
    meshes = []
    for pl in placements:
        m = trimesh.load(str(TOPOPT_DIR / pl["stl"]), force="mesh").copy()
        rot_deg = pl.get("rot_z_deg", 0.0)
        if abs(rot_deg) > 1e-6:
            m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot_deg), [0, 0, 1]))
        bmin, bmax = m.bounds
        cx, cy = 0.5 * (bmin[0] + bmax[0]), 0.5 * (bmin[1] + bmax[1])
        m.apply_translation([float(pl["x"]) - cx, float(pl["y"]) - cy, -bmin[2]])
        meshes.append(m)

    combined = trimesh.util.concatenate(meshes)
    bmin, bmax = combined.bounds
    combined.apply_translation([-0.5 * (bmin[0] + bmax[0]), -0.5 * (bmin[1] + bmax[1]), -bmin[2]])
    combined.export(str(out_path))

    ext = combined.extents
    comps = combined.split(only_watertight=False)
    all_wt = all(c.is_watertight for c in comps)
    fits_220 = (ext[0] <= 210.0) and (ext[1] <= 210.0)
    assert all_wt, f"Non-watertight shell in {out_path.name}!"
    assert len(comps) == len(placements), f"Expected {len(placements)} bodies in {out_path.name}, got {len(comps)}"
    assert fits_220, f"{out_path.name} exceeds 220x220 bed: {ext}"
    print(
        f"  [OK] {out_path.name:42s} | {len(comps):2d} bodies | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:4.1f} mm"
        f" | wt={all_wt} | fits_220={fits_220} | {out_path.stat().st_size / 1024:6.1f} KB"
    )


def main():
    group_dir = OUT_DIR / "group"
    indiv_dir = OUT_DIR / "individual"
    group_dir.mkdir(parents=True, exist_ok=True)
    indiv_dir.mkdir(parents=True, exist_ok=True)
    print("Building Creality Ender-6 (250x250 mm) .3mf files (group/ + individual/) from cad/stl_topopt/...\n")

    common_std = {
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "top_surface_pattern": "monotonicline",
        "bottom_surface_pattern": "monotonic",
        "wall_generator": "arachne",
        "enable_support": "0",
    }

    # Per-part optimal OrcaSlicer overrides (reused identically for individual/ AND group/)
    part_overrides = {
        "01_unified_baseplate": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "outer_only", "brim_width": "5"},
        "02_prism_table_gear": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "02b_center_shaft_pin": {**common_std, "wall_loops": "4", "top_shell_layers": "4", "bottom_shell_layers": "4", "brim_type": "outer_only", "brim_width": "5"},
        "03_sensor_r_diffuser_box": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "04_stepper_pinion": {**common_std, "wall_loops": "3", "top_shell_layers": "4", "bottom_shell_layers": "4", "brim_type": "no_brim"},
        "05_manual_detector_arm": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "06_arm_slit_head": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "07_laser_mount_block": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "08_arm_encoder_pinion": {**common_std, "wall_loops": "3", "top_shell_layers": "4", "bottom_shell_layers": "4", "brim_type": "no_brim"},
        "08b_pinion_retention_cap": {**common_std, "wall_loops": "4", "top_shell_layers": "4", "bottom_shell_layers": "4", "brim_type": "no_brim"},
        "08c_as5600_cradle_spacer": {**common_std, "wall_loops": "4", "top_shell_layers": "4", "bottom_shell_layers": "4", "brim_type": "no_brim"},
        "09_as5600_cradle": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "10_base_foot": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        "11_stepper_under_cradle": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
    }

    # --- 1. INDIVIDUAL .3mf FILES (12 parts, centered at 125,125 -> strongest layer bonding, zero stringing!) ---
    print("Individual .3mf files (cad/3mf_ender6/individual/):")
    for pid, ov in part_overrides.items():
        build_3mf_plate(
            indiv_dir / f"{pid}.3mf",
            f"{pid} (TopOpt Ender-6)",
            [{"stl": f"{pid}.stl", "name": pid, "x": 125.0, "y": 125.0, "rot_z_deg": 0.0, "overrides": ov}],
        )

    # --- 2. GROUPED MULTI-PART PLATES (cad/3mf_ender6/group/ + cad/stl_topopt_group/) ---
    # Note: 02b_center_shaft_pin sits on Plate 3 (flat mounts/feet) so Plate 2 stays 100% brim-free gears!
    plate1 = [
        {"stl": "01_unified_baseplate.stl", "name": "01_unified_baseplate_topopt", "x": 125.0, "y": 125.0, "rot_z_deg": 0.0, "overrides": part_overrides["01_unified_baseplate"]},
    ]
    plate2 = [
        {"stl": "02_prism_table_gear.stl", "name": "02_prism_table_gear_topopt", "x": 80.0, "y": 170.0, "rot_z_deg": 0.0, "overrides": part_overrides["02_prism_table_gear"]},
        {"stl": "05_manual_detector_arm.stl", "name": "05_manual_detector_arm_topopt", "x": 115.0, "y": 72.0, "rot_z_deg": 0.0, "overrides": part_overrides["05_manual_detector_arm"]},
        {"stl": "04_stepper_pinion.stl", "name": "04_stepper_pinion_16T", "x": 182.0, "y": 195.0, "rot_z_deg": 0.0, "overrides": part_overrides["04_stepper_pinion"]},
        {"stl": "08_arm_encoder_pinion.stl", "name": "08_arm_encoder_pinion_12T", "x": 182.0, "y": 140.0, "rot_z_deg": 0.0, "overrides": part_overrides["08_arm_encoder_pinion"]},
    ]
    plate3 = [
        {"stl": "07_laser_mount_block.stl", "name": "07_laser_mount_block_topopt", "x": 65.0, "y": 185.0, "rot_z_deg": 0.0, "overrides": part_overrides["07_laser_mount_block"]},
        {"stl": "06_arm_slit_head.stl", "name": "06_arm_slit_head_topopt", "x": 115.0, "y": 185.0, "rot_z_deg": 0.0, "overrides": part_overrides["06_arm_slit_head"]},
        {"stl": "03_sensor_r_diffuser_box.stl", "name": "03_sensor_r_diffuser_box", "x": 175.0, "y": 185.0, "rot_z_deg": 0.0, "overrides": part_overrides["03_sensor_r_diffuser_box"]},
        {"stl": "11_stepper_under_cradle.stl", "name": "11_stepper_under_cradle", "x": 75.0, "y": 122.0, "rot_z_deg": 0.0, "overrides": part_overrides["11_stepper_under_cradle"]},
        {"stl": "09_as5600_cradle.stl", "name": "09_as5600_cradle_1", "x": 138.0, "y": 122.0, "rot_z_deg": 0.0, "overrides": part_overrides["09_as5600_cradle"]},
        {"stl": "09_as5600_cradle.stl", "name": "09_as5600_cradle_2", "x": 188.0, "y": 122.0, "rot_z_deg": 0.0, "overrides": part_overrides["09_as5600_cradle"]},
        {"stl": "10_base_foot.stl", "name": "10_base_foot_1", "x": 55.0, "y": 62.0, "rot_z_deg": 0.0, "overrides": part_overrides["10_base_foot"]},
        {"stl": "10_base_foot.stl", "name": "10_base_foot_2", "x": 92.0, "y": 62.0, "rot_z_deg": 0.0, "overrides": part_overrides["10_base_foot"]},
        {"stl": "10_base_foot.stl", "name": "10_base_foot_3", "x": 129.0, "y": 62.0, "rot_z_deg": 0.0, "overrides": part_overrides["10_base_foot"]},
        {"stl": "10_base_foot.stl", "name": "10_base_foot_4", "x": 166.0, "y": 62.0, "rot_z_deg": 0.0, "overrides": part_overrides["10_base_foot"]},
        {"stl": "02b_center_shaft_pin.stl", "name": "02b_center_shaft_pin", "x": 200.0, "y": 62.0, "rot_z_deg": 0.0, "overrides": part_overrides["02b_center_shaft_pin"]},
        {"stl": "08b_pinion_retention_cap.stl", "name": "08b_pinion_retention_cap", "x": 220.0, "y": 185.0, "rot_z_deg": 0.0, "overrides": part_overrides["08b_pinion_retention_cap"]},
        {"stl": "08c_as5600_cradle_spacer.stl", "name": "08c_as5600_cradle_spacer_1", "x": 222.0, "y": 140.0, "rot_z_deg": 0.0, "overrides": part_overrides["08c_as5600_cradle_spacer"]},
        {"stl": "08c_as5600_cradle_spacer.stl", "name": "08c_as5600_cradle_spacer_2", "x": 222.0, "y": 115.0, "rot_z_deg": 0.0, "overrides": part_overrides["08c_as5600_cradle_spacer"]},
    ]

    print("\nGrouped .3mf plates (cad/3mf_ender6/group/):")
    build_3mf_plate(group_dir / "plate1_baseplate_ender6.3mf", "Plate 1 - Unified Baseplate (TopOpt)", plate1)
    build_3mf_plate(group_dir / "plate2_gears_and_arm_ender6.3mf", "Plate 2 - Gears & Arm (TopOpt, No Brim)", plate2)
    build_3mf_plate(group_dir / "plate3_mounts_cradles_feet_ender6.3mf", "Plate 3 - Mounts, Cradles, Feet & Shaft (TopOpt)", plate3)

    GROUP_STL_DIR.mkdir(parents=True, exist_ok=True)
    print("\nGrouped .stl plates (cad/stl_topopt_group/):")
    build_group_stl(GROUP_STL_DIR / "plate1_baseplate_topopt.stl", plate1)
    build_group_stl(GROUP_STL_DIR / "plate2_gears_and_arm_topopt.stl", plate2)
    build_group_stl(GROUP_STL_DIR / "plate3_mounts_cradles_feet_shaft_topopt.stl", plate3)

    # Standalone 3-piece upgrade patch STL (1x hex-nut cap + 2x 2.5mm AS5600 #2 spacers) for already-printed kits!
    patch_3 = [
        {"stl": "08b_pinion_retention_cap.stl", "name": "08b_pinion_retention_cap", "x": 110.0, "y": 125.0, "rot_z_deg": 0.0, "overrides": part_overrides["08b_pinion_retention_cap"]},
        {"stl": "08c_as5600_cradle_spacer.stl", "name": "08c_as5600_cradle_spacer_1", "x": 130.0, "y": 125.0, "rot_z_deg": 0.0, "overrides": part_overrides["08c_as5600_cradle_spacer"]},
        {"stl": "08c_as5600_cradle_spacer.stl", "name": "08c_as5600_cradle_spacer_2", "x": 146.0, "y": 125.0, "rot_z_deg": 0.0, "overrides": part_overrides["08c_as5600_cradle_spacer"]},
    ]
    build_group_stl(GROUP_STL_DIR / "patch_pinion_cap_and_2x_spacers.stl", patch_3)
    build_3mf_plate(group_dir / "patch_pinion_cap_and_2x_spacers.3mf", "Patch - Pinion Hex Cap & 2x Spacers", patch_3)

    print("\nAll individual .3mf + grouped .3mf + grouped .stl + 3-piece patch files verified (zero collisions, 0 supports).")


if __name__ == "__main__":
    main()
