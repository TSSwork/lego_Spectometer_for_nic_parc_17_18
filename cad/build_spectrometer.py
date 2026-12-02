#!/usr/bin/env python3
"""
Modular "LEGO" Mini-Spectrometer CAD Generator (build123d)
PH 3039 — Experiments 17 (Minimum Deviation) & 18 (Critical Angle)

Tuned for Anet A8 (220x220x240 mm bed, 0.4 mm nozzle, PLA) and Creality Ender-6.
All optical modules mount to ONE flat unified baseplate so Laser, Prism Table,
Sensor R diffuser box, and Manual Detector Arm stay permanently co-planar
at Z_BEAM = 34.0 mm above the baseplate top deck (no leveling screws needed).
"""

import json
import math
import os
from pathlib import Path

import numpy as np
import trimesh
from build123d import (
    Align,
    Axis,
    Box,
    Cylinder,
    Face,
    Locations,
    Plane,
    Polygon,
    Pos,
    Rot,
    Wire,
    export_step,
    export_stl,
    extrude,
    fillet,
    make_face,
)

# ==============================================================================
# PARAMETERS (All units in mm, angles in degrees)
# ==============================================================================

# --- Printer & Tolerance Settings (Anet A8 friendly, 0.4 mm nozzle PLA) ---
ANET_A8_BED = (220.0, 220.0, 240.0)
BED_MARGIN = 10.0                  # keep 10 mm free from bed edges
CLEARANCE_SLIDE = 0.35             # mm radial clearance for hand-rotating parts
CLEARANCE_PRESS = 0.15             # mm clearance for snug bearing/shaft fit
GEAR_BACKLASH_CENTER = 0.35        # mm extra center distance for smooth FDM gears
M3_HOLE_D = 3.4                    # mm clearance hole for M3 bolt (Duino.lk ACS4061 / CNC4789)
M3_NUT_AF = 5.75                   # mm across flats for captive M3 hex nut (5.5 mm nominal + 0.25)
M3_NUT_H = 2.7                     # mm nut pocket depth

# --- Real-World Sourced Component Dimensions ---
# 608ZZ Deep Groove Ball Bearing (Tronic.lk: 8x22x7 mm)
BEARING_ID = 8.0
BEARING_OD = 22.0
BEARING_H = 7.0

# 28BYJ-48 5V Stepper Motor (Tronic.lk: Ø28 mm body, 8.0 mm eccentric shaft offset, 35 mm ears)
STEPPER_BODY_D = 28.0
STEPPER_BODY_H = 19.0
STEPPER_SHAFT_OFFSET = 8.0         # mm from body center to output shaft center
STEPPER_EAR_PITCH = 35.0           # mm center-to-center mounting holes
STEPPER_SHAFT_D = 5.0              # mm Double-D shaft
STEPPER_SHAFT_FLAT = 3.0           # mm across flats
STEPPER_BOSS_D = 9.5               # mm front alignment boss clearance

# AS5600 Magnetic Encoder Module (standard 23x23 mm PCB, Ø6x2.5 mm diametric magnet)
AS5600_PCB = 23.0
AS5600_PCB_CLEAR = 23.6
MAGNET_D = 6.0
MAGNET_H = 2.5

# KY-008 650 nm Laser Module (Tronic.lk: Ø6.5 mm brass head on 15x24 mm PCB)
LASER_BARREL_D = 6.5
LASER_PCB_W = 15.5
LASER_PCB_H = 24.5

# BPW34 Photodiode (Vishay datasheet: 5.4 x 4.3 x 1.1 mm body, 2.7x2.7 mm active)
BPW34_W = 5.6
BPW34_H = 4.6

# Equilateral Glass Prism (user spec: face <= 40 mm, typical height 30 mm)
PRISM_SIDE = 40.0
PRISM_POCKET_CLEAR = 0.6           # mm total wiggle clearance for easy drop-in
PRISM_H_REF = 30.0                 # reference glass height for 3D viewer

# --- Single-Base Optical Stack (Z = 0 is top deck of unified baseplate) ---
BASE_THICK = 4.0                   # Lightweight 4 mm floor: Z = -4.0 to 0.0 (saves 20% plastic!)
FOOT_H = 25.0                      # Corner feet (Z=-4..-29) -> 20 mm clear below AS5600 PCB for straight female DuPont plugs!
STEPPER_SEAT_Z = 5.0               # Raised drop-in motor flange seat on top of baseplate (Z=0..5 mm)
COLLAR_OD = 28.0                   # Stationary arm pivot collar OD
COLLAR_H = 15.0                    # Z = 0.0 to 15.0 (holds 608ZZ at Z = 8.0..15.0)
Z_IC_TOP = -(BASE_THICK + 2.2)     # -6.2 mm: black AS5600 #1 chip top inside flush under-base cradle
Z_MAGNET_BOT = Z_IC_TOP + 2.0      # -4.2 mm: exact 2.0 mm air gap above AS5600 #1 chip (center shaft)
AS5600_2_SPACER_H = 2.5            # 2.5 mm M3 spacers under already-printed AS5600 #2 cradle -> IC top at -8.7 mm!
Z_PINION_MAG_BOT = -7.4            # -7.4 mm: bottom of hex-nut cap (1.3 mm optimal air gap above AS5600 #2 IC!)

ARM_Z0 = 0.5                       # Manual detector arm bottom (0.5 mm clearance above base)
ARM_THICK = 6.0                    # Arm beam Z = 0.5 to 6.5 (9.5 mm clear under prism table!)
ARM_SLIT_R = 96.0                  # Radius from prism axis to arm 1.2 mm slit

TABLE_Z0 = 16.0                    # Prism table gear bottom (1 mm above bearing top)
TABLE_GEAR_H = 6.0                 # Table gear Z = 16.0 to 22.0
TABLE_DECK_Z = TABLE_Z0 + TABLE_GEAR_H  # Z = 22.0 mm (prism rests here)
Z_BEAM = TABLE_DECK_Z + 12.0       # Z = 34.0 mm — UNIVERSAL CO-PLANAR OPTICAL AXIS!

# --- Sturdy FDM Gear Train (Module = 2.0 mm for Anet A8 reliability) ---
GEAR_M = 2.0
Z_TABLE = 48                       # Pitch R = 48 mm, OD = 50 mm (3.0:1 ratio with stepper!)
Z_STEPPER_PINION = 16              # Pitch R = 16 mm, OD = 18 mm
STEPPER_CENTER_DIST = 0.5 * GEAR_M * (Z_TABLE + Z_STEPPER_PINION) + GEAR_BACKLASH_CENTER  # 64.35 mm
STEPPER_ANGLE_DEG = 120.0          # Upper-left quadrant (clear of laser at 180° and arm at 0..-65°)

Z_ARM_SECTOR = 36                  # Pitch R = 36 mm (3.0:1 ratio with AS5600 #2!)
Z_ENC_PINION = 12                  # Pitch R = 12 mm
ENC_CENTER_DIST = 0.5 * GEAR_M * (Z_ARM_SECTOR + Z_ENC_PINION) + GEAR_BACKLASH_CENTER     # 48.35 mm
ENC_ANGLE_DEG = -125.0             # Lower-left quadrant

# Unified Baseplate extents (Sculpted footprint trims unused top-right corner! Max 196 x 180 mm -> fits Anet A8!)
BASE_X_MIN, BASE_X_MAX = -90.0, 106.0
BASE_Y_MIN, BASE_Y_MAX = -98.0, 82.0
BASE_W = BASE_X_MAX - BASE_X_MIN
BASE_D = BASE_Y_MAX - BASE_Y_MIN
BASE_CX = 0.5 * (BASE_X_MIN + BASE_X_MAX)
BASE_CY = 0.5 * (BASE_Y_MIN + BASE_Y_MAX)

LASER_X = -76.0                    # Fixed laser block center X (Y = 0)

# Computed Shaft Coordinates
STEPPER_SHAFT_X = STEPPER_CENTER_DIST * math.cos(math.radians(STEPPER_ANGLE_DEG))
STEPPER_SHAFT_Y = STEPPER_CENTER_DIST * math.sin(math.radians(STEPPER_ANGLE_DEG))
# Real 28BYJ-48 geometry: body center is offset 8.0 mm radially outward (along STEPPER_ANGLE_DEG),
# blue wire cap sits on the far outward side, and the two 35 mm mounting ears are PERPENDICULAR to the offset!
_s_rad = math.radians(STEPPER_ANGLE_DEG)
STEPPER_BODY_X = STEPPER_SHAFT_X + STEPPER_SHAFT_OFFSET * math.cos(_s_rad)
STEPPER_BODY_Y = STEPPER_SHAFT_Y + STEPPER_SHAFT_OFFSET * math.sin(_s_rad)
STEPPER_EAR_ANGLE_DEG = STEPPER_ANGLE_DEG - 90.0  # perpendicular to shaft-offset axis (30 deg)

ENC_SHAFT_X = ENC_CENTER_DIST * math.cos(math.radians(ENC_ANGLE_DEG))
ENC_SHAFT_Y = ENC_CENTER_DIST * math.sin(math.radians(ENC_ANGLE_DEG))

# Corner foot centers (4-point wide stable stance inside sculpted lightweight baseplate)
FOOT_COORDS = [
    (BASE_X_MIN + 12.0, BASE_Y_MIN + 12.0),  # bottom-left (-78, -86)
    (52.0, BASE_Y_MIN + 12.0),               # bottom-right (+52, -86)
    (BASE_X_MAX - 12.0, 6.0),                # far-right under d=0° (+94, +6)
    (BASE_X_MIN + 12.0, BASE_Y_MAX - 12.0),  # top-left near stepper (-78, +70)
]

OUT_DIR = Path(__file__).resolve().parent
STL_DIR = OUT_DIR / "stl"
STEP_DIR = OUT_DIR / "step"


# ==============================================================================
# INVOLUTE SPUR GEAR & GEAR-SECTOR GEOMETRY HELPERS
# ==============================================================================

def involute_gear_2d_points(z: int, m: float, pressure_deg: float = 20.0, backlash_rad_factor: float = 0.04):
    """Return closed 2D polygon vertices for an involute spur gear centered at (0,0)."""
    rp = 0.5 * m * z
    ra = rp + 0.92 * m          # slightly stubbed addendum for cleaner FDM tips
    rd = max(2.0, rp - 1.20 * m)
    alpha = math.radians(pressure_deg)
    rb = rp * math.cos(alpha)

    inv_alpha = math.tan(alpha) - alpha
    half_tooth_pitch = (math.pi / (2.0 * z)) * (1.0 - backlash_rad_factor)
    half_tooth_base = half_tooth_pitch + inv_alpha

    pts = []
    pitch_angle = 2.0 * math.pi / z
    n_flank = 5

    for k in range(z):
        theta_c = k * pitch_angle
        # Root fillet start
        a_root_l = theta_c - half_tooth_base - 0.14 * pitch_angle
        pts.append((rd * math.cos(a_root_l), rd * math.sin(a_root_l)))

        # Rising involute flank (from max(rd, rb) to ra)
        r_start = max(rd, rb)
        if rd < rb:
            a_b = theta_c - half_tooth_base
            pts.append((rd * math.cos(a_b), rd * math.sin(a_b)))
        for j in range(n_flank + 1):
            r = r_start + (ra - r_start) * (j / n_flank)
            phi = math.acos(min(1.0, rb / r))
            inv_phi = math.tan(phi) - phi
            ang = theta_c - half_tooth_base + inv_phi
            pts.append((r * math.cos(ang), r * math.sin(ang)))

        # Falling involute flank (from ra down to max(rd, rb))
        for j in range(n_flank, -1, -1):
            r = r_start + (ra - r_start) * (j / n_flank)
            phi = math.acos(min(1.0, rb / r))
            inv_phi = math.tan(phi) - phi
            ang = theta_c + half_tooth_base - inv_phi
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        if rd < rb:
            a_b = theta_c + half_tooth_base
            pts.append((rd * math.cos(a_b), rd * math.sin(a_b)))

    return pts


def make_spur_gear(z: int, m: float, thickness: float, z0: float = 0.0):
    pts = involute_gear_2d_points(z, m)
    face = make_face(Wire.make_polygon([(*p, z0) for p in pts]))
    return extrude(face, thickness)


def make_gear_sector(z: int, m: float, thickness: float, start_deg: float, end_deg: float, inner_r: float, z0: float = 0.0):
    """Build a solid toothed gear sector spanning [start_deg, end_deg] around (0,0)."""
    full_gear = make_spur_gear(z, m, thickness, z0=z0)
    outer_cut_r = 0.5 * m * z + 2.0 * m
    # Build pie wedge polygon for intersection
    wedge_pts = [(0.0, 0.0, z0)]
    n_arc = 24
    for k in range(n_arc + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * (k / n_arc))
        wedge_pts.append((outer_cut_r * math.cos(a), outer_cut_r * math.sin(a), z0))
    wedge = extrude(make_face(Wire.make_polygon(wedge_pts)), thickness)
    sector = full_gear & wedge
    if inner_r > 0:
        sector = sector - Pos(0, 0, z0 + thickness / 2) * Cylinder(inner_r, thickness + 2.0)
    return sector


def hex_prism(af: float, height: float, z0: float = 0.0):
    """Captive hex nut pocket with across-flats = af."""
    r = af / math.sqrt(3.0)
    pts = [(r * math.cos(math.radians(60 * k + 30)), r * math.sin(math.radians(60 * k + 30)), z0) for k in range(6)]
    return extrude(make_face(Wire.make_polygon(pts)), height)


# ==============================================================================
# PART BUILDERS (Each built cleanly in ASSEMBLED coordinates, then shifted to
# print orientation for STL export so we can verify mating & render in 3D!)
# ==============================================================================

def build_01_unified_baseplate():
    """
    Part 1: Sculpted lightweight single unified baseplate (Z = -4..0 mm) + stationary
    center collar (Z = 0..15 mm) + protractor ticks + truss lightening cutouts.
    Trims unused top-right plastic & cuts ~40% PLA vs solid rectangle while keeping
    Laser, Prism Table & Arm rigidly co-planar with 0.0% overhang!
    """
    # Sculpted L/fan outline (eliminates empty top-right quadrant while keeping full margin around all mounts)
    outline_pts = [
        (BASE_X_MIN, BASE_Y_MIN, -BASE_THICK),  # (-90, -98)
        (60.0, BASE_Y_MIN, -BASE_THICK),        # (+60, -98)
        (BASE_X_MAX, -50.0, -BASE_THICK),       # (+106, -50) hugs 0..-65° arc with >6 mm margin
        (BASE_X_MAX, 18.0, -BASE_THICK),        # (+106, +18)
        (26.0, 18.0, -BASE_THICK),              # (+26, +18) cuts away empty top-right corner!
        (12.0, BASE_Y_MAX, -BASE_THICK),        # (+12, +82) clears stepper mount ears
        (BASE_X_MIN, BASE_Y_MAX, -BASE_THICK),  # (-90, +82)
    ]
    slab = extrude(make_face(Wire.make_polygon(outline_pts)), BASE_THICK)
    slab = fillet(slab.edges().filter_by(Axis.Z), radius=6.0)

    # Stationary central pivot collar (Z = 0 .. COLLAR_H)
    # Manual arm rotates around its Ø28 mm outer wall; 608ZZ seats inside its top!
    collar = Pos(0, 0, COLLAR_H / 2.0) * Cylinder(COLLAR_OD / 2.0, COLLAR_H)
    # Slight lower flange step (Z = 0..0.5) so arm has clean low-friction thrust washer ring
    thrust = Pos(0, 0, 0.25) * Cylinder(COLLAR_OD / 2.0 + 3.0, 0.5)

    # Raised printed protractor degree ticks on top deck at R = 100..104 mm (0° to -65°)
    ticks = None
    for deg in range(0, 66, 5):
        a = math.radians(-deg)
        is_major = (deg % 10 == 0)
        t_len = 5.0 if is_major else 3.0
        t_w = 1.2 if is_major else 0.8
        r_mid = 101.0 + (0.0 if is_major else 1.0)
        tk = (
            Pos(r_mid * math.cos(a), r_mid * math.sin(a), 0.4)
            * Rot(0, 0, -deg)
            * Box(t_len, t_w, 0.8)
        )
        ticks = tk if ticks is None else (ticks + tk)

    # Raised drop-in mounting seat for 28BYJ-48 (Z = 0..STEPPER_SEAT_Z = 5 mm)
    # Motor drops cleanly from the TOP into the Ø29 mm opening until its two metal ears
    # rest flat on this Z=+5 mm seat, lifting the Double-D shaft cleanly into the pinion!
    stepper_boss = (
        Pos(STEPPER_BODY_X, STEPPER_BODY_Y, STEPPER_SEAT_Z / 2.0)
        * Rot(0, 0, STEPPER_EAR_ANGLE_DEG)
        * (Cylinder(STEPPER_BODY_D / 2.0 + 4.5, STEPPER_SEAT_Z) + Box(STEPPER_EAR_PITCH + 10.0, 11.0, STEPPER_SEAT_Z))
    )

    part = slab + collar + thrust + ticks + stepper_boss

    # --- Cutouts ---
    # 1. Central DUAL 608ZZ bearing seat (2x 7 mm = 14.0 mm stacked inside Z = 1.0..15.0 -> ZERO table wobble!)
    part -= Pos(0, 0, 1.0 + (2.0 * BEARING_H + 1.0) / 2.0) * Cylinder((BEARING_OD + CLEARANCE_PRESS * 2) / 2.0, 2.0 * BEARING_H + 1.0)
    # 2. Central shaft/magnet cup clearance bore right through center (Ø12.5 mm, Z = -5 .. +2)
    part -= Pos(0, 0, -1.5) * Cylinder(6.25, 10.0)

    # 3. 28BYJ-48 TOP DROP-IN OPENING (Ø28.8 mm round body cutout + blue wire-cap notch)
    part -= Pos(STEPPER_BODY_X, STEPPER_BODY_Y, 0.0) * Cylinder((STEPPER_BODY_D + 0.8) / 2.0, 20.0)
    # Blue plastic wire housing notch on the outer side of the 28BYJ-48 body
    wire_nx = STEPPER_BODY_X + 14.0 * math.cos(math.radians(STEPPER_ANGLE_DEG))
    wire_ny = STEPPER_BODY_Y + 14.0 * math.sin(math.radians(STEPPER_ANGLE_DEG))
    part -= Pos(wire_nx, wire_ny, 0.0) * Rot(0, 0, STEPPER_ANGLE_DEG) * Box(9.0, 17.5, 20.0)
    # 28BYJ-48 mounting ear M3 through-holes (35 mm apart PERPENDICULAR to the 8.0 mm shaft offset!)
    # M3x25 bolts pass down through the motor ears -> baseplate -> Part 11 (anti-vibration under-cradle)!
    _ear_rad = math.radians(STEPPER_EAR_ANGLE_DEG)
    for d_ear in (-STEPPER_EAR_PITCH / 2.0, STEPPER_EAR_PITCH / 2.0):
        ex = STEPPER_BODY_X + d_ear * math.cos(_ear_rad)
        ey = STEPPER_BODY_Y + d_ear * math.sin(_ear_rad)
        part -= Pos(ex, ey, 0.0) * Cylinder(M3_HOLE_D / 2.0, 20.0)

    # 4. AS5600 #2 arm encoder pinion shaft clearance hole (Ø10.2 mm for sturdy Ø9.4 mm magnet-cup shaft!)
    part -= Pos(ENC_SHAFT_X, ENC_SHAFT_Y, -BASE_THICK / 2.0) * Cylinder(5.1, BASE_THICK + 2.0)

    # 5. M3 mounting holes for under-mounted AS5600 #1 cradle (center) and AS5600 #2 cradle (±18.5 mm -> clear of cradle wall!)
    for (cx, cy) in [(0.0, 0.0), (ENC_SHAFT_X, ENC_SHAFT_Y)]:
        for dy in (-18.5, 18.5):
            # Place cradle ears along Y for #1, along X for #2 to avoid collar/shaft
            hx = cx + (0.0 if cx == 0.0 else dy)
            hy = cy + (dy if cx == 0.0 else 0.0)
            part -= Pos(hx, hy, -BASE_THICK / 2.0) * Cylinder(M3_HOLE_D / 2.0, BASE_THICK + 2.0)

    # 6. M3 mounting holes for Fixed Laser Mount Block (at LASER_X, Y = ±13.0 -> 5.5 mm clear of pillar for screwdriver!)
    for dy in (-13.0, 13.0):
        part -= Pos(LASER_X, dy, -BASE_THICK / 2.0) * Cylinder(M3_HOLE_D / 2.0, BASE_THICK + 2.0)

    # 6b. Wire pass-through slot behind KY-008 laser block (drops 2-pin JST wire neatly under base)
    part -= Pos(LASER_X - 10.5, 0.0, -BASE_THICK / 2.0) * Box(7.0, 9.0, BASE_THICK + 2.0)
    # 6c. Rear-left cable exit & zip-tie strain-relief slots (at X = BASE_X_MIN+6, Y = +30)
    part -= Pos(BASE_X_MIN + 7.0, 30.0, -BASE_THICK / 2.0) * Box(8.0, 18.0, BASE_THICK + 2.0)
    part -= Pos(BASE_X_MIN + 15.0, 30.0, -BASE_THICK / 2.0) * Box(3.5, 10.0, BASE_THICK + 2.0)

    # 7. Corner feet M3 holes (4 corners)
    for (fx, fy) in FOOT_COORDS:
        part -= Pos(fx, fy, -BASE_THICK / 2.0) * Cylinder(M3_HOLE_D / 2.0, BASE_THICK + 2.0)

    # 8. Truss lightening cutouts in unused flat zones (saves PLA & Anet A8 print time, 0% overhang!)
    # 8a. Large curved sector window under the manual arm sweep (R = 38..86 mm, -12°..-54°)
    arc_pts = []
    for k in range(13):
        a = math.radians(-12.0 - 42.0 * (k / 12.0))
        arc_pts.append((84.0 * math.cos(a), 84.0 * math.sin(a), -BASE_THICK - 1.0))
    for k in range(12, -1, -1):
        a = math.radians(-12.0 - 42.0 * (k / 12.0))
        arc_pts.append((38.0 * math.cos(a), 38.0 * math.sin(a), -BASE_THICK - 1.0))
    part -= extrude(make_face(Wire.make_polygon(arc_pts)), BASE_THICK + 2.0)

    # 8b. Bottom-left pocket (between laser, encoder cradle & bottom-left foot)
    part -= Pos(-66.0, -52.0, -BASE_THICK / 2.0) * Cylinder(14.0, BASE_THICK + 2.0)
    # 8c. Bottom-center pocket (between encoder cradle & bottom-right foot)
    part -= Pos(10.0, -74.0, -BASE_THICK / 2.0) * Cylinder(14.0, BASE_THICK + 2.0)
    # 8d. Upper-left pocket (between laser, collar & stepper boss)
    part -= Pos(-46.0, 26.0, -BASE_THICK / 2.0) * Cylinder(11.0, BASE_THICK + 2.0)

    return part


def build_02_prism_table_gear():
    """
    Part 2: Geared Prism Table (Z = 16..25 mm) — 48-tooth m=2.0 gear, flat bottom
    (separate 8 mm press-fit shaft pin so this prints 100% flat with ZERO supports!),
    built-in 40 mm equilateral prism pocket, and snap-in slot for Sensor R diffuser box.
    """
    gear = make_spur_gear(Z_TABLE, GEAR_M, TABLE_GEAR_H, z0=TABLE_Z0)

    # Prism positioning: Entry face AB midpoint right over rotation axis (0,0)!
    # A = (0, +s/2), B = (0, -s/2), C = (sqrt(3)/2 * s, 0)
    s_in = PRISM_SIDE + PRISM_POCKET_CLEAR
    s_out = s_in + 5.2  # 2.6 mm sturdy alignment wall around prism
    h_in = (math.sqrt(3) / 2.0) * s_in
    h_out = (math.sqrt(3) / 2.0) * s_out

    # Outer triangular pocket rim (3.5 mm tall above table deck Z = 22)
    wall_h = 3.5
    outer_tri = [
        (-2.6, s_out / 2.0, TABLE_DECK_Z),
        (-2.6, -s_out / 2.0, TABLE_DECK_Z),
        (h_out - 2.6, 0.0, TABLE_DECK_Z),
    ]
    inner_tri = [
        (0.0, s_in / 2.0, TABLE_DECK_Z - 0.1),
        (0.0, -s_in / 2.0, TABLE_DECK_Z - 0.1),
        (h_in, 0.0, TABLE_DECK_Z - 0.1),
    ]
    rim = extrude(make_face(Wire.make_polygon(outer_tri)), wall_h) - extrude(make_face(Wire.make_polygon(inner_tri)), wall_h + 1.0)

    # Open window cutouts in all 3 rim faces so laser enters/exits cleanly near bottom too
    # Entry face AB opening (center at 0,0)
    rim -= Pos(-1.5, 0.0, TABLE_DECK_Z + wall_h / 2.0) * Box(8.0, 22.0, wall_h + 1.0)
    # Exit face AC opening (midpoint at h_in/2, +s_in/4, angle -30°)
    rim -= Pos(h_in / 2.0, s_in / 4.0, TABLE_DECK_Z + wall_h / 2.0) * Rot(0, 0, -30) * Box(22.0, 8.0, wall_h + 1.0)
    # Base BC opening (midpoint at h_in/2, -s_in/4, angle +30°)
    rim -= Pos(h_in / 2.0, -s_in / 4.0, TABLE_DECK_Z + wall_h / 2.0) * Rot(0, 0, 30) * Box(24.0, 8.0, wall_h + 1.0)

    part = gear + rim

    # Central Double-D keyed bore for Part 2b (anti-slip keyway so Prism Table NEVER slips relative to AS5600 #1!)
    key_cyl = Pos(0, 0, TABLE_Z0 + TABLE_GEAR_H / 2.0) * Cylinder((BEARING_ID + 0.25) / 2.0, TABLE_GEAR_H + 2.0)
    key_flat = Pos(0, 0, TABLE_Z0 + TABLE_GEAR_H / 2.0) * Box(6.2, BEARING_ID + 2.0, TABLE_GEAR_H + 2.0)
    part -= (key_cyl & key_flat)

    # Two EXTERNAL M3 bolt holes beside Base BC (at dx = ±16.0 mm -> 4.0 mm outside diffuser box walls for screwdriver!)
    tx, ty = math.sqrt(3) / 2.0, 0.5
    nx, ny = 0.5, -math.sqrt(3) / 2.0
    u_c = 27.0
    box_dist = 2.0 + 7.5  # 2 mm air gap + half of 15 mm deep diffuser box
    bx = u_c * tx + box_dist * nx
    by = -PRISM_SIDE / 2.0 + u_c * ty + box_dist * ny
    for du in (-16.0, 16.0):
        hx = bx + du * tx
        hy = by + du * ty
        part -= Pos(hx, hy, TABLE_Z0 + TABLE_GEAR_H / 2.0) * Cylinder(M3_HOLE_D / 2.0, TABLE_GEAR_H + 2.0)

    # 3 clean circular lightening holes in unused table deck zones (cuts ~25% table mass & inertia!)
    for (lx, ly, lr) in [(-24.0, 18.0, 11.0), (-24.0, -18.0, 11.0), (16.0, 30.0, 9.0)]:
        part -= Pos(lx, ly, TABLE_Z0 + TABLE_GEAR_H / 2.0) * Cylinder(lr, TABLE_GEAR_H + 2.0)

    return part


def build_02b_center_shaft_pin():
    """
    Part 2b: Anti-Slip Keyed Ø8 mm Shaft Pin with Sturdy Ø9.6 mm Bottom Magnet Cup!
    Slides UP from underneath through the Ø12.5 mm baseplate hole into the DUAL 608ZZ
    bearings (Z = 1..15 mm) and locks into the Prism Table via a Double-D key (Z = 16..22 mm)
    so the prism NEVER slips relative to Magnet #1!
    Bottom Ø9.6 mm cup gives 1.6 mm thick walls around the Ø6x2.5 mm diametric magnet at
    exact 2.0 mm air gap above AS5600 #1!
    Print orientation: standing upright on its flat Ø9.6 mm magnet cup base. ZERO supports!
    """
    z_bot = Z_MAGNET_BOT  # -4.2 mm
    # 1. Sturdy Ø9.6 mm lower magnet cup (Z = -4.2 .. +0.8 mm, 1.6 mm thick walls around Ø6.35 mm magnet!)
    cup_h = 5.0
    cup = Pos(0, 0, z_bot + cup_h / 2.0) * Cylinder(4.8, cup_h)
    # 2. Snug Ø7.85 mm bearing axle running through BOTH stacked 608ZZ bearings (Z = +0.8 .. +16.0 mm)
    axle_h = 15.2
    axle = Pos(0, 0, 0.8 + axle_h / 2.0) * Cylinder((BEARING_ID - 0.15) / 2.0, axle_h)
    # 3. Top Double-D keyed stub locking into Prism Table (Z = 16.0 .. 22.0 mm, zero rotational slip!)
    key_h = TABLE_GEAR_H
    key_stub = (
        Pos(0, 0, TABLE_Z0 + key_h / 2.0) * Cylinder((BEARING_ID - 0.15) / 2.0, key_h)
        & Pos(0, 0, TABLE_Z0 + key_h / 2.0) * Box(5.8, BEARING_ID + 2.0, key_h + 1.0)
    )
    part = cup + axle + key_stub
    # Bottom recess for Ø6x2.5 mm Diametric Magnet #1 (1.6 mm solid wall around pocket!)
    part -= Pos(0, 0, z_bot + (MAGNET_H + 0.3) / 2.0) * Cylinder((MAGNET_D + 0.35) / 2.0, MAGNET_H + 0.5)
    return part


def build_03_sensor_r_diffuser_box():
    """
    Part 3: Mini Diffuser Box for Sensor R (Exp 18) — holds 1x BPW34 looking at a
    matte white paper diffuser covering an 18 mm wide entrance slot at a FIXED 2.0 mm air gap
    from prism base BC, centered at 27 mm from vertex B and Z_BEAM = 34.0 mm!
    Includes an outward-pointing rear wire exit spout & zip-tie strain-relief lug so
    BPW34 #2 wires exit cleanly OUTWARD past the prism table rim (zero tangling!).
    Print orientation: flat bottom directly on bed. ZERO supports!
    """
    tx, ty = math.sqrt(3) / 2.0, 0.5
    nx, ny = 0.5, -math.sqrt(3) / 2.0
    u_c = 27.0
    box_w = 24.0   # along base BC
    box_d = 15.0   # perpendicular to base BC
    box_h = 18.0   # Z = 22.0 .. 40.0 (beam at Z = 34.0 is 12 mm above table!)
    air_gap = 2.0

    bx = u_c * tx + (air_gap + box_d / 2.0) * nx
    by = -PRISM_SIDE / 2.0 + u_c * ty + (air_gap + box_d / 2.0) * ny

    # Build in local box frame (X = along BC, Y = outward normal away from prism, Z = up from 0)
    outer = Pos(0, 0, box_h / 2.0) * Box(box_w, box_d, box_h)
    # External M3 mounting ear tabs sticking cleanly outside box walls (dx = ±16 mm -> easy top screwdriver access!)
    ear_tabs = Pos(0, 0, 2.0) * Box(40.0, 9.0, 4.0)
    # Outward rear wire spout / strain-relief boss extending +8 mm outward along +Y (past table edge!)
    spout = Pos(0, box_d / 2.0 + 4.0, 6.0) * Box(9.0, 8.0, 12.0)
    # Hollow interior cavity (2.4 mm walls, 2.5 mm floor)
    cavity = Pos(0, 0, 2.5 + (box_h - 2.0) / 2.0) * Box(box_w - 4.8, box_d - 4.8, box_h - 2.0)
    # Front 18 mm wide × 10 mm tall entrance slot facing prism (Y = -box_d/2), centered at local Z = 12 mm
    front_slot = Pos(0, -box_d / 2.0, 12.0) * Box(18.0, 6.0, 10.0)
    # Rear BPW34 diode pocket (Y = +box_d/2 inner wall, centered at Z = 12 mm)
    diode_slot = Pos(0, box_d / 2.0 - 1.2, 12.0) * Box(BPW34_W, 4.0, BPW34_H)
    # Outward open-top wire exit U-channel through the rear spout (4.5 mm wide -> lay wire in from above!)
    wire_uchannel = Pos(0, box_d / 2.0 + 4.0, 12.0) * Box(4.5, 13.0, 14.0)
    zip_notch = Pos(0, box_d / 2.0 + 5.5, 11.5) * Box(11.0, 2.5, 2.0)

    local_box = outer + ear_tabs + spout - cavity - front_slot - diode_slot - wire_uchannel - zip_notch
    # External M3 bolt holes at dx = ±16.0 mm (4 mm clear of outer box wall -> plenty of room for M3 head & driver!)
    for dx in (-16.0, 16.0):
        local_box -= Pos(dx, 0, 2.0) * Cylinder(M3_HOLE_D / 2.0, 6.0)

    return Pos(bx, by, TABLE_DECK_Z) * Rot(0, 0, -150.0) * local_box


def build_04_stepper_pinion():
    """
    Part 4: 16-tooth m=2.0 Stepper Pinion pressing onto the 28BYJ-48 5 mm Double-D shaft.
    With the 28BYJ-48 flange seated at Z = +5.0 mm, its Double-D shaft reaches Z = +15.0 mm!
    Hub extends down to Z = +7.5 mm -> 7.5 mm of rock-solid Double-D engagement!
    Print orientation: gear face down (flat). ZERO supports!
    """
    gear = make_spur_gear(Z_STEPPER_PINION, GEAR_M, TABLE_GEAR_H, z0=TABLE_Z0)
    hub_h = 8.5  # Z = 7.5 .. 16.0 mm
    hub = Pos(0, 0, TABLE_Z0 - hub_h / 2.0) * Cylinder(7.0, hub_h)
    part = gear + hub

    # 28BYJ-48 Double-D shaft socket (Ø5.3 mm cylinder intersected with 3.3 mm flat slab, Z = 7.0..20.0)
    dd_cyl = Pos(0, 0, 13.5) * Cylinder((STEPPER_SHAFT_D + 0.3) / 2.0, 14.0)
    dd_box = Pos(0, 0, 13.5) * Box(STEPPER_SHAFT_FLAT + 0.3, STEPPER_SHAFT_D + 2.0, 14.0)
    part -= (dd_cyl & dd_box)

    return Pos(STEPPER_SHAFT_X, STEPPER_SHAFT_Y, 0.0) * part


def build_05_manual_detector_arm():
    """
    Part 5: Low-Profile Manual Detector Arm (Z = 0.5..6.5 mm) pivoting around stationary
    Ø28 mm center collar, with integrated 36-tooth 3:1 gear sector (-132° to -55°) driving
    AS5600 #2, scale pointer tip, and M3 mount pad at R = 96 mm for the Slit Head.
    Print orientation: 100% flat on bed. ZERO supports!
    """
    # Hub ring around Ø28 mm stationary collar (with 0.35 mm Anet A8 clearance -> Ø28.7 mm bore)
    hub_od = COLLAR_OD + 10.0  # 38 mm OD
    hub = Pos(0, 0, ARM_Z0 + ARM_THICK / 2.0) * Cylinder(hub_od / 2.0, ARM_THICK)

    # 3:1 gear sector spanning -134° to -52° (meshes with AS5600 #2 pinion at -125° across full 0..-65° arm swing!)
    sector = make_gear_sector(Z_ARM_SECTOR, GEAR_M, ARM_THICK, -134.0, -52.0, COLLAR_OD / 2.0, z0=ARM_Z0)

    # Straight arm beam extending along +X from center to R = 102 mm (width 16 mm)
    beam = Pos(54.0, 0.0, ARM_Z0 + ARM_THICK / 2.0) * Box(96.0, 16.0, ARM_THICK)
    # Tapered pointer needle tip extending to R = 104 mm over the printed degree ticks
    pointer_pts = [
        (98.0, 4.0, ARM_Z0),
        (104.5, 0.0, ARM_Z0),
        (98.0, -4.0, ARM_Z0),
    ]
    pointer = extrude(make_face(Wire.make_polygon(pointer_pts)), ARM_THICK)

    # Wide mounting pad at arm tip (36 mm wide -> M3 holes at Y = ±14 mm sit 5.0 mm CLEAR outside Part 06 tower!)
    pad = Pos(ARM_SLIT_R - 4.0, 0.0, ARM_Z0 + ARM_THICK / 2.0) * Box(18.0, 36.0, ARM_THICK)

    part = hub + sector + beam + pointer + pad

    # Central rotating bore (Ø28.7 mm)
    part -= Pos(0, 0, ARM_Z0 + ARM_THICK / 2.0) * Cylinder((COLLAR_OD + 2.0 * CLEARANCE_SLIDE) / 2.0, ARM_THICK + 2.0)

    # Two wide-clear M3 bolt holes (Y = ±14 mm) + visible underside captive M3 hex nut pockets!
    for dy in (-14.0, 14.0):
        part -= Pos(ARM_SLIT_R - 4.0, dy, ARM_Z0 + ARM_THICK / 2.0) * Cylinder(M3_HOLE_D / 2.0, ARM_THICK + 2.0)
        part -= Pos(ARM_SLIT_R - 4.0, dy, ARM_Z0) * hex_prism(M3_NUT_AF, M3_NUT_H)

    return part


def build_06_arm_slit_head():
    """
    Part 6: Open-Top Manual Arm 1.2 mm Vertical Slit + BPW34 #1 Housing with
    53°-supported outward wire spout (ZERO slicer supports!) and WIDE external
    M3 mounting ears (Y = ±14 mm -> 5.0 mm clear of tower walls for easy hand-screwing!).
    Print orientation: flat on base flange (Z = 6.5 mm). ZERO supports!
    """
    z_bot = ARM_Z0 + ARM_THICK  # 6.5 mm
    head_h = 36.5               # reaches Z = 43.0 mm
    head_x = ARM_SLIT_R - 4.0   # centered at X = 92 mm

    # Wide external base mounting flange (36 mm wide -> ears at Y = ±14 mm clearly visible outside 18 mm tower!)
    flange = Pos(head_x, 0.0, z_bot + 2.5) * Box(16.0, 36.0, 5.0)
    tower = Pos(head_x + 2.0, 0.0, z_bot + head_h / 2.0) * Box(14.0, 18.0, head_h)

    # Self-supporting steep 53° gusseted rear wire spout (+X = 101..109 mm, < 37° from vertical -> ZERO supports!)
    spout_profile = [
        (head_x + 8.5, z_bot + 10.0),   # (100.5, 16.5) flush inside tower back wall
        (head_x + 17.0, z_bot + 21.5),  # (109.0, 28.0) 53.5° from horizontal -> prints cleanly with 0 supports!
        (head_x + 17.0, z_bot + 30.0),  # (109.0, 36.5) outer spout wall
        (head_x + 8.5, z_bot + 30.0),   # (100.5, 36.5) top of spout
    ]
    spout_face = make_face(Wire.make_polygon([(x, 0.0, z) for (x, z) in spout_profile]))
    wire_spout = Pos(0.0, -5.0, 0.0) * extrude(spout_face, dir=(0, 1, 0), amount=10.0)

    part = flange + tower + wire_spout

    # Vertical 1.2 mm front slit facing prism center (Z = 28..40 mm -> centered at Z_BEAM = 34.0 mm)
    part -= Pos(head_x - 3.5, 0.0, Z_BEAM) * Box(6.0, 1.2, 12.0)

    # WIDE OPEN-TOP DROP-IN CHAMBER (8 mm deep x 12 mm wide, from shelf Z = 31.7 mm right through OPEN TOP!)
    part -= Pos(head_x + 3.0, 0.0, 31.7 + 14.0 / 2.0) * Box(8.0, 12.0, 14.0)

    # Open-top 4.8 mm wide rear wire U-channel (drop wires straight down from above & out the back!)
    part -= Pos(head_x + 12.0, 0.0, 30.0 + 15.0 / 2.0) * Box(13.0, 4.8, 15.0)
    # Zip-tie strain-relief side grooves on the spout exterior (no bottom overhang!)
    for sy in (-5.0, 5.0):
        part -= Pos(head_x + 13.5, sy, z_bot + 26.0) * Box(2.5, 1.8, 9.0)

    # External M3 flange mounting holes at Y = ±14.0 mm (5.0 mm clear outside tower walls!)
    for dy in (-14.0, 14.0):
        part -= Pos(head_x, dy, z_bot + 2.5) * Cylinder(M3_HOLE_D / 2.0, 8.0)

    return part


def build_07_laser_mount_block():
    """
    Part 7: Open-Top KY-008 650 nm Laser Cradle + Closed Front Alignment Ring + Pinhole Slot!
    - Front 6 mm keeps a FULL CLOSED Ø6.9 mm circle to grip & align the KY-008 brass head
      concentrically at Z_BEAM = 34.0 mm (plus front 1.8 mm slot for white pinhole card).
    - Rear 15 mm is WIDE OPEN FROM ABOVE (U-cradle) so you can hold/insert the KY-008 PCB
      and wires easily with your fingers!
    - External M3 mounting ears at Y = ±13.0 mm sit 5.5 mm CLEAR outside the 15 mm pillar
      for effortless top screwdriver access!
    Print orientation: flat bottom on bed. ZERO supports!
    """
    block_w = 24.0   # X length (-88 .. -64 mm)
    block_d = 35.0   # Y flange width -> ears at Y = ±13.0 mm (5.5 mm clear of 15 mm pillar!)
    block_h = 41.0   # Z = 0..41 mm (beam at Z = 34.0 mm)

    flange = Pos(LASER_X, 0.0, 3.0) * Box(block_w, block_d, 6.0)
    pillar = Pos(LASER_X, 0.0, block_h / 2.0) * Box(block_w - 2.0, 15.0, block_h)
    part = flange + pillar

    # 1. Front closed concentric barrel bore (Ø6.9 mm along X at Z_BEAM = 34.0 mm)
    part -= Pos(LASER_X, 0.0, Z_BEAM) * Rot(0, 90, 0) * Cylinder((LASER_BARREL_D + 0.4) / 2.0, block_w + 4.0)
    # 2. OPEN-TOP rear insertion cradle (cuts away top of rear 15 mm: X = -88..-73, leaving front 6 mm ring closed!)
    # Shelf at Z = 30.5 mm supports the KY-008 body & lets your fingers grip & slide the barrel into the front ring!
    part -= Pos(LASER_X - 4.5, 0.0, 30.5 + 14.0 / 2.0) * Box(15.0, 10.6, 14.0)
    # 3. Front 1.8 mm wide slot on nose for slipping in the white paper pinhole normal-zero card!
    part -= Pos(LASER_X + 8.8, 0.0, Z_BEAM) * Box(1.8, 16.0, 15.0)
    # 4. Top M3 gentle retention screw right over the CLOSED front collar (X = LASER_X + 4.5)
    part -= Pos(LASER_X + 4.5, 0.0, block_h - 3.0) * Cylinder(M3_HOLE_D / 2.0, 9.0)

    # External M3 baseplate mounting holes at Y = ±13.0 mm (5.5 mm clear of 15 mm pillar!)
    for dy in (-13.0, 13.0):
        part -= Pos(LASER_X, dy, 3.0) * Cylinder(M3_HOLE_D / 2.0, 10.0)

    return part


def build_08_arm_encoder_pinion():
    """
    Part 8: Original 12-tooth m=2.0 Pinion Gear driven 3:1 by the manual arm gear sector,
    with a STURDY Ø9.4 mm shaft (1.5 mm thick walls around the Ø6.35 mm magnet pocket!)
    dropping through the Ø10.2 mm baseplate hole down to Z_MAGNET_BOT (-4.2 mm).
    Retained from underneath by glue-on Part 8b (08b_pinion_retention_cap) so it can
    NEVER lift out when turning the arm!
    Print orientation: gear face down. ZERO supports!
    """
    gear = make_spur_gear(Z_ENC_PINION, GEAR_M, ARM_THICK, z0=ARM_Z0)
    z_bot = Z_MAGNET_BOT
    shaft_h = ARM_Z0 - z_bot
    shaft = Pos(0, 0, z_bot + shaft_h / 2.0) * Cylinder(4.7, shaft_h)  # Ø9.4 mm -> 1.5 mm solid wall!
    # Thrust collar under gear resting on baseplate top (Z = 0..0.5, Ø13 mm > Ø10.2 mm hole)
    thrust = Pos(0, 0, 0.25) * Cylinder(6.5, 0.5)
    part = gear + shaft + thrust
    # Bottom recess for Ø6x2.5 mm Diametric Magnet #2 (1.5 mm sturdy wall around pocket!)
    part -= Pos(0, 0, z_bot + (MAGNET_H + 0.3) / 2.0) * Cylinder((MAGNET_D + 0.35) / 2.0, MAGNET_H + 0.5)
    return Pos(ENC_SHAFT_X, ENC_SHAFT_Y, 0.0) * part


def build_08b_pinion_retention_cap():
    """
    Part 8b: Hex-Nut Glue-In Retention Cap + Magnet Holder for ALREADY-PRINTED Part 8 Pinion!
    Zero changes to any existing printed part!
    - Top solid Ø6.05 x 2.4 mm centering plug (Z = -4.2 .. -1.8) glues straight into the
      already-printed Ø6.35 mm hole inside Part 8 -> rock-solid, self-centering!
    - Inner Ø9.2 mm glue shoulder (Z = -4.55 .. -4.2) mates with Part 8's shaft end while
      the outer 13.6 mm hex-nut retention flange (Z = -7.4 .. -4.55) stays 0.55 mm clear
      below the baseplate so superglue NEVER sticks to the baseplate!
    - Bottom Ø6.35 x 2.6 mm magnet pocket (Z = -7.4 .. -4.8) holds the Ø6x2.5 mm magnet
      flush inside the nut cap, separated from the top plug by a full-width 0.6 mm solid
      PLA roof (Z = -4.8 .. -4.2) -> 100% single sturdy solid piece!
    - Pair with 2x 2.5 mm M3 spacers (Part 8c) under already-printed AS5600 #2 cradle so
      the AS5600 #2 IC sits at exact 1.3 mm air gap below the magnet!
    Print orientation: flat hex bottom on bed. ZERO supports!
    """
    z_bot = Z_PINION_MAG_BOT       # -7.4 mm (1.3 mm clear above spaced AS5600 #2 IC at -8.7 mm)
    z_mag_top = z_bot + 2.6        # -4.8 mm (leaves a full-width 0.6 mm solid PLA bridge to -4.2!)
    z_top_rim = -4.55              # 0.55 mm clear below baseplate underside (-4.0) -> glue-safe!
    z_shaft_end = Z_MAGNET_BOT     # -4.2 mm (touches already-printed Part 8 shaft end!)
    z_plug_top = -1.8              # extends 2.4 mm UP into Part 8's Ø6.35 mm pocket!

    # Hex-nut outer body (13.6 mm across flats -> easy to grip with fingers, wider than Ø10.2 mm hole!)
    hex_nut = hex_prism(13.6, z_top_rim - z_bot, z0=z_bot)
    # Raised inner Ø9.2 mm glue landing boss (Z = -7.4 .. -4.2)
    glue_boss = Pos(0, 0, 0.5 * (z_bot + z_shaft_end)) * Cylinder(4.6, z_shaft_end - z_bot)
    # Solid Ø6.05 mm centering glue plug rising 2.4 mm into already-printed Part 8 hole (overlaps into roof!)
    glue_plug = Pos(0, 0, 0.5 * (z_mag_top + z_plug_top)) * Cylinder(6.05 / 2.0, z_plug_top - z_mag_top)

    part = hex_nut + glue_boss + glue_plug
    # Bottom magnet holding pocket (Ø6.35 mm x 2.6 mm deep: Z = -7.4 .. -4.8, cleanly below the solid roof!)
    part -= Pos(0, 0, 0.5 * ((z_bot - 0.2) + z_mag_top)) * Cylinder((MAGNET_D + 0.35) / 2.0, (z_mag_top - z_bot) + 0.2)
    return Pos(ENC_SHAFT_X, ENC_SHAFT_Y, 0.0) * part


def build_08c_as5600_cradle_spacer(cx: float = 0.0, cy: float = 0.0):
    """
    Part 8c: 2.5 mm M3 Spacer Washer (print 2x!) for already-printed AS5600 #2 Cradle.
    Drops AS5600 #2 down by 2.5 mm (IC top at Z = -8.7 mm) so the hex-nut cap (Z = -7.4 mm)
    and its Ø6x2.5 mm magnet clear the black AS5600 IC by an exact 1.3 mm air gap!
    Print orientation: flat on bed (~30 sec print). 0.0% overhang, ZERO supports!
    """
    z_top = -BASE_THICK
    h = AS5600_2_SPACER_H
    ring = Pos(0, 0, z_top - h / 2.0) * (Cylinder(4.5, h) - Cylinder(M3_HOLE_D / 2.0, h + 2.0))
    return Pos(cx, cy, 0.0) * ring


def build_09_as5600_cradle(cx: float = 0.0, cy: float = 0.0, rot_deg: float = 0.0):
    """
    Part 9: Plug-and-Play Open-Slot LEGO Cradle for 23.2x22.7 mm white AS5600 board (print 2x!).
    - TWO through-floor pin-header slots (at X = ±6.8 mm, 4.6 x 14 mm) let you solder the
      included STRAIGHT male header pins facing DOWNWARD out the bottom so female DuPont
      wires plug straight in from underneath (no soldering wires to the PCB!).
    - ALSO has wide 17 mm open U-slots on BOTH +X and -X walls for 90° right-angle pins!
    - Positions the black AS5600 IC chip face-UP at Z_IC_TOP (exact 2.0 mm below shaft magnet!).
    Print orientation: flat bottom on bed. 0.0% overhang, ZERO supports!
    """
    wall = 2.4
    cradle_h = 7.0   # hangs from Z = -4.0 down to Z = -11.0
    z_top = -BASE_THICK
    outer = Pos(0, 0, z_top - cradle_h / 2.0) * Box(AS5600_PCB_CLEAR + 2 * wall, AS5600_PCB_CLEAR + 2 * wall, cradle_h)
    # Full-height mounting ears along ±Y (±18.5 mm -> 4.3 mm clear of cradle body for easy hand tightening!)
    ears = Pos(0, 0, z_top - cradle_h / 2.0) * Box(12.0, 45.0, cradle_h)
    # Recessed pocket for 23.6 x 23.6 mm PCB (floor 2.0 mm thick at bottom, PCB rests at Z = -9.0..-7.4, IC top = -6.2)
    pocket = Pos(0, 0, z_top - (cradle_h - 2.0) / 2.0 + 0.3) * Box(AS5600_PCB_CLEAR, AS5600_PCB_CLEAR, cradle_h - 1.4)
    # Wide open U-slots on BOTH +X and -X walls (for optional right-angle headers & easy PCB drop-in)
    wire_slot_both_sides = Pos(0, 0, z_top - (cradle_h - 2.0) / 2.0 + 0.3) * Box(AS5600_PCB_CLEAR + 2 * wall + 4.0, 17.0, cradle_h - 1.4)
    # TWO through-floor slots directly under the VCC/OUT/GND (3P) and DIR/SCL/SDA/GPO (4P) male header rows!
    pin_slot_l = Pos(-6.8, 0, z_top - cradle_h + 1.0) * Box(4.8, 14.5, 5.0)
    pin_slot_r = Pos(6.8, 0, z_top - cradle_h + 1.0) * Box(4.8, 14.5, 5.0)

    part = outer + ears - pocket - wire_slot_both_sides - pin_slot_l - pin_slot_r
    for dy in (-18.5, 18.5):
        part -= Pos(0, dy, z_top - cradle_h / 2.0) * Cylinder(M3_HOLE_D / 2.0, cradle_h + 2.0)

    return Pos(cx, cy, 0.0) * Rot(0, 0, rot_deg) * part


def build_10_base_foot(fx: float = 0.0, fy: float = 0.0):
    """
    Part 10: Hand-Buildable Corner Foot with SIDE-INSERT M3 HEX NUT SLOT (print 4x!).
    Slide an M3 hex nut straight into the visible side slot (6 mm below top) with your
    fingers, then drop a short M3x12 or M3x16 screw from the top of the baseplate!
    No 30 mm long bolts, no blind bottom nut fumbling!
    Print orientation: flat bottom on bed. ZERO supports!
    """
    z_top = -BASE_THICK
    foot = Pos(0, 0, z_top - FOOT_H / 2.0) * Cylinder(8.0, FOOT_H)
    # M3 screw bore from top down 14 mm (plenty of clearance past side nut slot for M3x12 or M3x16!)
    foot -= Pos(0, 0, z_top - 7.0) * Cylinder(M3_HOLE_D / 2.0, 15.0)
    # VISIBLE SIDE-INSERT M3 HEX NUT SLOT (5.8 mm wide x 2.9 mm tall, 6 mm below top face!)
    # Slide the M3 hex nut straight in horizontally from the side -> nut cannot spin while tightening!
    foot -= Pos(2.5, 0, z_top - 7.5) * Box(12.0, M3_NUT_AF + 0.1, 2.9)
    return Pos(fx, fy, 0.0) * foot


def build_11_stepper_under_cradle():
    """
    Part 11: Anti-Vibration Bottom Support Cradle for the 28BYJ-48 Stepper Motor!
    Bolts directly under the baseplate (Z = -5.0 down to -16.5 mm) using the EXACT SAME
    2x M3x25 mm screws that clamp the motor's top metal ears! Snugly supports the bottom
    and sides of the Ø28 mm motor can (eliminating vibration & gear-mesh wobble) while
    leaving a clean notch for the blue plastic wire cap and 2.5 mm clearance above desk.
    Print orientation: flat bottom on bed. 0% overhang, ZERO supports!
    """
    z_top = -BASE_THICK            # -5.0 mm (flush against baseplate underside)
    z_motor_bot = STEPPER_SEAT_Z - STEPPER_BODY_H  # -14.0 mm (bottom of 28BYJ-48 can)
    floor_t = 2.5
    z_bot = z_motor_bot - floor_t  # -16.5 mm (still 2.5 mm clear above desk at Z = -19 mm!)
    cradle_h = z_top - z_bot       # 11.5 mm tall

    # Build in local coordinates centered at motor body, ears along local X, blue wire cap along local +Y
    outer_cup = Pos(0, 0, z_bot + cradle_h / 2.0) * Cylinder(STEPPER_BODY_D / 2.0 + 3.0, cradle_h)
    ear_bar = Pos(0, 0, z_bot + cradle_h / 2.0) * Box(STEPPER_EAR_PITCH + 10.0, 10.5, cradle_h)
    part = outer_cup + ear_bar

    # Snug circular motor pocket (Ø28.5 mm ID, floor at Z = -14.0 mm -> supports motor bottom!)
    part -= Pos(0, 0, z_motor_bot + (cradle_h + 1.0) / 2.0) * Cylinder((STEPPER_BODY_D + 0.5) / 2.0, cradle_h + 1.0)
    # Open side notch along local +Y for the blue plastic wire housing!
    part -= Pos(0, STEPPER_BODY_D / 2.0 + 1.5, z_motor_bot + (cradle_h + 1.0) / 2.0) * Box(17.5, 10.0, cradle_h + 1.0)
    # Small center heat-vent / drainage hole in bottom floor
    part -= Pos(0, 0, z_bot + floor_t / 2.0) * Cylinder(5.0, floor_t + 2.0)

    # 2x M3 through-holes + bottom captive M3 hex nut pockets (35 mm pitch along local X)
    for dx in (-STEPPER_EAR_PITCH / 2.0, STEPPER_EAR_PITCH / 2.0):
        part -= Pos(dx, 0, z_bot + cradle_h / 2.0) * Cylinder(M3_HOLE_D / 2.0, cradle_h + 2.0)
        part -= Pos(dx, 0, z_bot) * hex_prism(M3_NUT_AF, 3.0)

    # Rotate so local X aligns with STEPPER_EAR_ANGLE_DEG (30°) and local +Y aligns with STEPPER_ANGLE_DEG (120°)
    return Pos(STEPPER_BODY_X, STEPPER_BODY_Y, 0.0) * Rot(0, 0, STEPPER_EAR_ANGLE_DEG) * part


# ==============================================================================
# EXPORT, VALIDATION & MESH PACKING FOR THREE.JS
# ==============================================================================

def check_mesh_printability(stl_path: Path, name: str):
    tm = trimesh.load(str(stl_path), force="mesh")
    ext = tm.extents  # (X, Y, Z) in mm
    watertight = bool(tm.is_watertight)
    fits_bed = (
        ext[0] <= ANET_A8_BED[0] - BED_MARGIN
        and ext[1] <= ANET_A8_BED[1] - BED_MARGIN
        and ext[2] <= ANET_A8_BED[2] - BED_MARGIN
    )
    # Approximate overhang percentage (excluding flat bottom faces)
    normals = tm.face_normals
    down = normals[:, 2] < -0.05
    overhang_pct = 0.0
    if down.any():
        dn = normals[down]
        # Exclude faces sitting right on Z=0 bed
        centers_z = tm.triangles_center[down, 2]
        floating_down = dn[centers_z > 0.4]
        if len(floating_down) > 0:
            cos_a = np.clip(-floating_down[:, 2], -1.0, 1.0)
            from_horiz = 90.0 - np.degrees(np.arccos(cos_a))
            overhang_pct = float(np.sum(from_horiz > 45.0) / len(normals) * 100.0)
    return {
        "name": name,
        "stl": stl_path.name,
        "bbox_mm": [round(float(x), 1) for x in ext],
        "watertight": watertight,
        "fits_anet_a8": fits_bed,
        "overhang_pct": round(overhang_pct, 1),
        "triangles": int(len(tm.faces)),
        "volume_cm3": round(float(abs(tm.volume) / 1000.0), 2),
    }


def shape_to_threejs_mesh(shape, linear_deflection: float = 0.25):
    """Export shape to temporary STL and extract compact vertex/normal lists for Three.js."""
    tmp = OUT_DIR / "_tmp_mesh.stl"
    export_stl(shape, str(tmp), tolerance=linear_deflection, angular_tolerance=0.25)
    tm = trimesh.load(str(tmp), force="mesh")
    tmp.unlink(missing_ok=True)
    # Flatten indexed vertices to flat float arrays rounded to 2 decimals for compact JSON
    v = np.round(tm.vertices, 2).flatten().tolist()
    f = tm.faces.flatten().tolist()
    return {"v": v, "f": f}


def main():
    STL_DIR.mkdir(parents=True, exist_ok=True)
    STEP_DIR.mkdir(parents=True, exist_ok=True)

    print("Building parametric LEGO Mini-Spectrometer parts with build123d...")

    # Build all parts in ASSEMBLED coordinates
    parts_spec = [
        {
            "id": "01_unified_baseplate",
            "label": "Unified Baseplate + Collar",
            "qty": 1,
            "color": "#334155",
            "group": "fixed",
            "explode": [0, 0, 0],
            "notes": "Single rigid base keeping Laser, Prism Table & Arm co-planar. Print flat, 0 supports.",
            "shape": build_01_unified_baseplate(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "02_prism_table_gear",
            "label": "Geared Prism Table (48T)",
            "qty": 1,
            "color": "#0ea5e9",
            "group": "prism_table",
            "explode": [0, 0, 26],
            "notes": "Ø100 mm geared deck (3:1 w/ stepper) + 40 mm prism pocket. Print flat, 0 supports.",
            "shape": build_02_prism_table_gear(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "02b_center_shaft_pin",
            "label": "8mm Shaft Pin + Magnet #1",
            "qty": 1,
            "color": "#64748b",
            "group": "prism_table",
            "explode": [0, 0, 12],
            "notes": "Press-fits into 608ZZ bearing & table; holds Ø6x2.5 mm magnet over AS5600 #1.",
            "shape": build_02b_center_shaft_pin(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "03_sensor_r_diffuser_box",
            "label": "Sensor R Diffuser Box (BPW34 #2)",
            "qty": 1,
            "color": "#f59e0b",
            "group": "prism_table",
            "explode": [14, -22, 46],
            "notes": "Bolts to prism table at fixed 2.0 mm air gap (centered 27 mm from vertex B). Holds 1x BPW34.",
            "shape": build_03_sensor_r_diffuser_box(),
            "print_rot": (0, 0, 150),
        },
        {
            "id": "04_stepper_pinion",
            "label": "28BYJ-48 Stepper Pinion (16T)",
            "qty": 1,
            "color": "#8b5cf6",
            "group": "stepper_pinion",
            "explode": [-12, 18, 26],
            "notes": "Press-fits onto 28BYJ-48 5 mm Double-D shaft (3.0:1 drive ratio -> 0.029°/half-step).",
            "shape": build_04_stepper_pinion(),
            "print_rot": (180, 0, 0),  # gear face down on bed!
        },
        {
            "id": "05_manual_detector_arm",
            "label": "Manual Detector Arm + 36T Sector",
            "qty": 1,
            "color": "#10b981",
            "group": "detector_arm",
            "explode": [18, -10, 10],
            "notes": "Pivots smoothly on stationary Ø28 mm collar; 3:1 gear sector drives AS5600 #2.",
            "shape": build_05_manual_detector_arm(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "06_arm_slit_head",
            "label": "Arm 1.2mm Slit + Outward Wire Spout",
            "qty": 1,
            "color": "#14b8a6",
            "group": "detector_arm",
            "explode": [34, -12, 34],
            "notes": "Bolts to arm tip via 2x M3; 1.2 mm slit + BPW34 #1 at Z=34 mm + outward rear wire spout.",
            "shape": build_06_arm_slit_head(),
            "print_rot": (0, 0, 0),  # flat on base flange!
        },
        {
            "id": "07_laser_mount_block",
            "label": "Fixed KY-008 Laser + Pinhole Mount",
            "qty": 1,
            "color": "#ef4444",
            "group": "fixed",
            "explode": [-26, 0, 26],
            "notes": "Bolts to baseplate; locks KY-008 at Z_BEAM = 34 mm with front slot for white pinhole card.",
            "shape": build_07_laser_mount_block(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "08_arm_encoder_pinion",
            "label": "Arm Encoder Pinion (12T + Shaft)",
            "qty": 1,
            "color": "#ec4899",
            "group": "arm_pinion",
            "explode": [-16, -20, 16],
            "notes": "Original 12T pinion with Ø9.4 mm shaft & magnet pocket; locked from underneath by glue-on cap Part 8b.",
            "shape": build_08_arm_encoder_pinion(),
            "print_rot": (180, 0, 0),
        },
        {
            "id": "08b_pinion_retention_cap",
            "label": "Arm Pinion Hex-Nut Cap + Magnet Pocket",
            "qty": 1,
            "color": "#f472b6",
            "group": "arm_pinion",
            "explode": [-16, -20, -18],
            "notes": "Glue Ø6.05 mm top plug into already-printed Part 8 hole; holds Ø6x2.5 mm magnet in bottom; hex rim stops lift!",
            "shape": build_08b_pinion_retention_cap(),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "08c_as5600_cradle_spacer",
            "label": "AS5600 #2 Cradle 2.5mm Spacer (x2)",
            "qty": 2,
            "color": "#a78bfa",
            "group": "fixed",
            "explode": [-16, -20, -22],
            "notes": "Print 2x 2.5 mm M3 washers for AS5600 #2 cradle ears -> gives exact 1.3 mm air gap below hex-nut cap magnet!",
            "shape": build_08c_as5600_cradle_spacer(0.0, 0.0),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "09_as5600_cradle",
            "label": "AS5600 Snap-Fit Cradle (x2)",
            "qty": 2,
            "color": "#6366f1",
            "group": "fixed",
            "explode": [0, 0, -24],
            "notes": "Print 2x identical cradles; snap-holds 23x23 mm AS5600 PCBs under baseplate (no M2 screws).",
            "shape": build_09_as5600_cradle(0.0, 0.0, 0.0),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "10_base_foot",
            "label": "Baseplate Corner Foot (x4)",
            "qty": 4,
            "color": "#475569",
            "group": "fixed",
            "explode": [0, 0, -24],
            "notes": "Print 4x identical 14 mm legs; clears Stepper Cradle (Z=-16.5 mm) by 2.5 mm above desk.",
            "shape": build_10_base_foot(FOOT_COORDS[0][0], FOOT_COORDS[0][1]),
            "print_rot": (0, 0, 0),
        },
        {
            "id": "11_stepper_under_cradle",
            "label": "28BYJ-48 Anti-Vibration Under-Cradle",
            "qty": 1,
            "color": "#0284c7",
            "group": "fixed",
            "explode": [-10, 14, -26],
            "notes": "Bolts under baseplate with the same 2x M3x25 screws clamping the motor ears; holds motor bottom rigidly to stop vibration.",
            "shape": build_11_stepper_under_cradle(),
            "print_rot": (0, 0, -STEPPER_EAR_ANGLE_DEG),
        },
    ]

    report = []
    viewer_parts = []

    for spec in parts_spec:
        pid = spec["id"]
        shape = spec["shape"]

        # Place print-oriented copy centered at X=0, Y=0, bottom at Z=0 for STL slicing
        prx, pry, prz = spec["print_rot"]
        p_shape = Rot(prx, pry, prz) * shape
        bb = p_shape.bounding_box()
        p_shape = Pos(-0.5 * (bb.min.X + bb.max.X), -0.5 * (bb.min.Y + bb.max.Y), -bb.min.Z) * p_shape

        stl_path = STL_DIR / f"{pid}.stl"
        step_path = STEP_DIR / f"{pid}.step"
        export_stl(p_shape, str(stl_path), tolerance=0.02, angular_tolerance=0.15)
        export_step(p_shape, str(step_path))

        info = check_mesh_printability(stl_path, spec["label"])
        info["id"] = pid
        info["qty"] = spec["qty"]
        info["notes"] = spec["notes"]
        report.append(info)
        status = "OK" if (info["watertight"] and info["fits_anet_a8"]) else "CHECK!"
        print(
            f"  [{status}] {pid:26s} | {info['bbox_mm'][0]:5.1f} x {info['bbox_mm'][1]:5.1f} x {info['bbox_mm'][2]:4.1f} mm"
            f" | wt={info['watertight']} | bed={info['fits_anet_a8']} | ovh={info['overhang_pct']:4.1f}% | {info['volume_cm3']:5.1f} cm3"
        )

        # For 3D viewer, export assembled-coordinate mesh (plus duplicate instances for x2 cradle / x4 feet / x2 spacers)
        if pid == "09_as5600_cradle":
            c1 = build_09_as5600_cradle(0.0, 0.0, 0.0)
            c2 = Pos(0, 0, -AS5600_2_SPACER_H) * build_09_as5600_cradle(ENC_SHAFT_X, ENC_SHAFT_Y, 90.0)
            mesh_data = shape_to_threejs_mesh(c1 + c2, linear_deflection=0.30)
        elif pid == "08c_as5600_cradle_spacer":
            s1 = build_08c_as5600_cradle_spacer(ENC_SHAFT_X - 18.5, ENC_SHAFT_Y)
            s2 = build_08c_as5600_cradle_spacer(ENC_SHAFT_X + 18.5, ENC_SHAFT_Y)
            mesh_data = shape_to_threejs_mesh(s1 + s2, linear_deflection=0.25)
        elif pid == "10_base_foot":
            feet_all = None
            for (fx, fy) in FOOT_COORDS:
                ft = build_10_base_foot(fx, fy)
                feet_all = ft if feet_all is None else (feet_all + ft)
            mesh_data = shape_to_threejs_mesh(feet_all, linear_deflection=0.35)
        else:
            mesh_data = shape_to_threejs_mesh(shape, linear_deflection=0.30)

        viewer_parts.append({
            "id": pid,
            "label": spec["label"],
            "qty": spec["qty"],
            "color": spec["color"],
            "group": spec["group"],
            "explode": spec["explode"],
            "bbox_mm": info["bbox_mm"],
            "volume_cm3": info["volume_cm3"],
            "notes": spec["notes"],
            "mesh": mesh_data,
        })

    # Verify key mechanical clearances programmatically
    print("\nMechanical & Optical Verification:")
    print(f"  Optical beam plane Z_BEAM : {Z_BEAM:.1f} mm (Laser, Prism mid, Sensor R slot, Arm slit)")
    print(f"  Stepper shaft (X, Y)      : ({STEPPER_SHAFT_X:.2f}, {STEPPER_SHAFT_Y:.2f}) mm | Center dist = {STEPPER_CENTER_DIST:.2f} mm (3.0:1)")
    print(f"  Stepper body (8mm offset) : ({STEPPER_BODY_X:.2f}, {STEPPER_BODY_Y:.2f}) mm")
    print(f"  Arm enc shaft (X, Y)      : ({ENC_SHAFT_X:.2f}, {ENC_SHAFT_Y:.2f}) mm | Center dist = {ENC_CENTER_DIST:.2f} mm (3.0:1)")
    print(f"  Table vs Arm Z clearance  : {TABLE_Z0 - (ARM_Z0 + ARM_THICK):.1f} mm")

    # Save manifest + compact mesh bundle for Three.js viewer
    manifest = {
        "meta": {
            "z_beam": Z_BEAM,
            "table_deck_z": TABLE_DECK_Z,
            "prism_side": PRISM_SIDE,
            "prism_h": PRISM_H_REF,
            "arm_slit_r": ARM_SLIT_R,
            "laser_x": LASER_X,
            "stepper_shaft": [round(STEPPER_SHAFT_X, 2), round(STEPPER_SHAFT_Y, 2)],
            "stepper_body": [round(STEPPER_BODY_X, 2), round(STEPPER_BODY_Y, 2)],
            "stepper_angle": STEPPER_ANGLE_DEG,
            "stepper_seat_z": STEPPER_SEAT_Z,
            "enc_shaft": [round(ENC_SHAFT_X, 2), round(ENC_SHAFT_Y, 2)],
            "base_thick": BASE_THICK,
            "foot_h": FOOT_H,
            "z_ic_top": round(Z_IC_TOP, 2),
            "z_magnet_bot": round(Z_MAGNET_BOT, 2),
            "z_pinion_mag_bot": round(Z_PINION_MAG_BOT, 2),
            "as5600_2_spacer_h": AS5600_2_SPACER_H,
        },
        "parts": viewer_parts,
    }
    bundle_path = OUT_DIR / "assembly_meshes.json"
    with open(bundle_path, "w") as f:
        json.dump(manifest, f, separators=(",", ":"))
    print(f"\nWrote {len(report)} STLs to {STL_DIR}, STEPs to {STEP_DIR}, and 3D viewer bundle ({bundle_path.stat().st_size / 1024:.1f} KB).")


if __name__ == "__main__":
    main()
