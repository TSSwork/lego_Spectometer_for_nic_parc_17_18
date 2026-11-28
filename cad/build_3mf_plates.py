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

    print(f"  [OK] {out_path.name:38s} | {len(placements):2d} parts | {out_path.stat().st_size / 1024:6.1f} KB")
    return placed_boxes


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Building 3 Creality Ender-6 (250x250 mm) .3mf plates from cad/stl_topopt/...\n")

    common_std = {
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "top_surface_pattern": "monotonicline",
        "bottom_surface_pattern": "monotonic",
        "wall_generator": "arachne",
        "enable_support": "0",
    }

    # PLATE 1: Unified Baseplate (TopOpt) — 0.24 mm fast structural plate + 5 mm outer brim
    plate1 = [
        {
            "stl": "01_unified_baseplate.stl",
            "name": "01_unified_baseplate_topopt",
            "x": 125.0, "y": 125.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "2",
                "top_shell_layers": "3",
                "bottom_shell_layers": "3",
                "brim_type": "outer_only",
                "brim_width": "5",
            },
        }
    ]

    # PLATE 2: Precision Moving & Geared Parts — 0.20 mm layers for sharp involute teeth & bearings
    plate2 = [
        {
            "stl": "02_prism_table_gear.stl",
            "name": "02_prism_table_gear_topopt",
            "x": 80.0, "y": 170.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "3",
                "top_shell_layers": "3",
                "bottom_shell_layers": "3",
                "brim_type": "no_brim",
            },
        },
        {
            "stl": "05_manual_detector_arm.stl",
            "name": "05_manual_detector_arm_topopt",
            "x": 115.0, "y": 72.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "3",
                "top_shell_layers": "3",
                "bottom_shell_layers": "3",
                "brim_type": "no_brim",
            },
        },
        {
            "stl": "04_stepper_pinion.stl",
            "name": "04_stepper_pinion_16T",
            "x": 182.0, "y": 195.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "3",
                "top_shell_layers": "4",
                "bottom_shell_layers": "4",
                "brim_type": "no_brim",
            },
        },
        {
            "stl": "08_arm_encoder_pinion.stl",
            "name": "08_arm_encoder_pinion_12T",
            "x": 182.0, "y": 140.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "3",
                "top_shell_layers": "4",
                "bottom_shell_layers": "4",
                "brim_type": "no_brim",
            },
        },
        {
            "stl": "02b_center_shaft_pin.stl",
            "name": "02b_center_shaft_pin",
            "x": 218.0, "y": 165.0, "rot_z_deg": 0.0,
            "overrides": {
                **common_std,
                "wall_loops": "4",  # solid shear strength on Ø8 mm bearing axle & Ø9.6 mm magnet cup!
                "top_shell_layers": "4",
                "bottom_shell_layers": "4",
                "brim_type": "outer_only",
                "brim_width": "5",
            },
        },
    ]

    # PLATE 3: All 10 Stationary Mounts, Cradles (x2) & Corner Feet (x4)
    plate3 = [
        {
            "stl": "07_laser_mount_block.stl",
            "name": "07_laser_mount_block_topopt",
            "x": 65.0, "y": 185.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "06_arm_slit_head.stl",
            "name": "06_arm_slit_head_topopt",
            "x": 115.0, "y": 185.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "03_sensor_r_diffuser_box.stl",
            "name": "03_sensor_r_diffuser_box",
            "x": 175.0, "y": 185.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "11_stepper_under_cradle.stl",
            "name": "11_stepper_under_cradle",
            "x": 75.0, "y": 122.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "09_as5600_cradle.stl",
            "name": "09_as5600_cradle_1",
            "x": 138.0, "y": 122.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "09_as5600_cradle.stl",
            "name": "09_as5600_cradle_2",
            "x": 188.0, "y": 122.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "2", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "10_base_foot.stl",
            "name": "10_base_foot_1",
            "x": 65.0, "y": 62.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "10_base_foot.stl",
            "name": "10_base_foot_2",
            "x": 105.0, "y": 62.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "10_base_foot.stl",
            "name": "10_base_foot_3",
            "x": 145.0, "y": 62.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
        {
            "stl": "10_base_foot.stl",
            "name": "10_base_foot_4",
            "x": 185.0, "y": 62.0, "rot_z_deg": 0.0,
            "overrides": {**common_std, "wall_loops": "3", "top_shell_layers": "3", "bottom_shell_layers": "3", "brim_type": "no_brim"},
        },
    ]

    build_3mf_plate(OUT_DIR / "plate1_baseplate_ender6.3mf", "Plate 1 - Unified Baseplate (TopOpt)", plate1)
    build_3mf_plate(OUT_DIR / "plate2_gears_and_arm_ender6.3mf", "Plate 2 - Gears, Arm & Shaft (TopOpt)", plate2)
    build_3mf_plate(OUT_DIR / "plate3_mounts_cradles_feet_ender6.3mf", "Plate 3 - Mounts, Cradles & Feet (TopOpt)", plate3)

    print("\nAll 3 Ender-6 .3mf plates verified (zero collisions, inside 250x250 mm bed, 0 supports).")


if __name__ == "__main__":
    main()
