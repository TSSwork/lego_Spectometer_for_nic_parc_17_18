#!/usr/bin/env python3
"""
Builds a standalone, zero-CORS interactive Three.js 3D CAD Explorer HTML page
embedding the exact build123d-generated meshes from assembly_meshes.json.
"""
import json
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
BUNDLE_PATH = CAD_DIR / "assembly_meshes.json"
TOPOPT_BUNDLE_PATH = CAD_DIR / "topopt_meshes.json"
OUT_HTML = CAD_DIR.parent / "spectrometer_3d_viewer.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LEGO Mini-Spectrometer — Interactive 3D CAD Viewer (Three.js)</title>
  <script src="https://cdn.jsdelivr.net/npm/three@0.146.0/build/three.min.js"></script>
  <style>
    :root {
      --bg: #0b0e14;
      --panel: #131822;
      --panel-2: #1a2130;
      --border: #273145;
      --fg: #edf2f7;
      --muted: #94a3b8;
      --accent: #3b82f6;
      --success: #10b981;
      --warn: #f59e0b;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0; padding: 0; width: 100%; height: 100%;
      overflow: hidden; background: var(--bg); color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      font-size: 13px;
    }
    .layout {
      display: grid;
      grid-template-columns: 320px 1fr;
      width: 100%; height: 100%;
    }
    @media (max-width: 820px) {
      .layout { grid-template-columns: 1fr; grid-template-rows: 52% 48%; }
    }
    aside {
      background: var(--panel);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .aside-header {
      padding: 12px 14px;
      border-bottom: 1px solid var(--border);
    }
    .aside-header h1 {
      margin: 0 0 3px; font-size: 15px; font-weight: 700;
    }
    .aside-header p {
      margin: 0; font-size: 11.5px; color: var(--muted);
    }
    .aside-body {
      padding: 12px 14px;
      overflow-y: auto;
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .section-title {
      font-size: 11px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px;
    }
    .ctrl {
      display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px;
    }
    .ctrl-row {
      display: flex; justify-content: space-between; align-items: center;
      font-size: 12px;
    }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
    input[type="range"] {
      width: 100%; accent-color: var(--accent); cursor: pointer;
    }
    .btn-grid {
      display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px;
    }
    button {
      font: inherit; font-size: 11.5px; padding: 6px 8px;
      border-radius: 6px; border: 1px solid var(--border);
      background: var(--panel-2); color: var(--fg); cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
    }
    button:hover { border-color: var(--accent); }
    button.active { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }

    .part-list {
      display: flex; flex-direction: column; gap: 5px;
    }
    .part-item {
      display: flex; align-items: center; gap: 8px;
      padding: 6px 8px; border-radius: 6px;
      background: var(--panel-2); border: 1px solid transparent;
      cursor: pointer; transition: border-color 0.12s;
    }
    .part-item:hover, .part-item.selected { border-color: var(--accent); }
    .part-item.muted-part { opacity: 0.42; }
    .mode-badge {
      padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 600;
      background: rgba(59, 130, 246, 0.18); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.35);
    }
    .mode-badge.manual {
      background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.38);
    }
    .swatch {
      width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0;
    }
    .part-meta { flex: 1; min-width: 0; }
    .part-name { font-size: 12px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .part-dim { font-size: 10.5px; color: var(--muted); }
    .part-item input[type="checkbox"] { cursor: pointer; accent-color: var(--accent); }

    .inspector {
      padding: 10px 14px;
      border-top: 1px solid var(--border);
      background: var(--panel-2);
      font-size: 11.5px;
      min-height: 76px;
    }
    .inspector strong { display: block; font-size: 12.5px; margin-bottom: 3px; }
    .inspector span { color: var(--muted); line-height: 1.45; }

    main {
      position: relative;
      width: 100%; height: 100%;
      overflow: hidden;
    }
    #viewport { width: 100%; height: 100%; display: block; cursor: grab; }
    #viewport:active { cursor: grabbing; }

    .hud-top {
      position: absolute; top: 12px; left: 12px; right: 12px;
      display: flex; justify-content: space-between; align-items: flex-start;
      pointer-events: none; gap: 10px;
    }
    .hud-pill {
      pointer-events: auto;
      background: rgba(19, 24, 34, 0.86);
      backdrop-filter: blur(8px);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 11px;
      font-size: 12px;
      display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
    }
    .hud-bottom {
      position: absolute; bottom: 12px; left: 12px;
      background: rgba(19, 24, 34, 0.82);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 6px 10px;
      font-size: 11.5px; color: var(--muted);
      pointer-events: none;
    }
    .toggle-line {
      display: flex; align-items: center; justify-content: space-between;
      font-size: 12px; padding: 3px 0;
    }
    .toggle-line input { accent-color: var(--accent); cursor: pointer; }
  </style>
</head>
<body>
  <div class="layout">
    <aside>
      <div class="aside-header">
        <h1>LEGO Mini-Spectrometer CAD</h1>
        <p>build123d STL Assembly · Ender-6 / Anet A8 · Z<sub>beam</sub> = 34 mm</p>
      </div>

      <div class="aside-body">
        <div>
          <div class="section-title">Drive Mode Tab</div>
          <div class="btn-grid">
            <button id="btnModeStepper" type="button" class="active">With Stepper (28BYJ-48)</button>
            <button id="btnModeManual" type="button">Manual (No Stepper)</button>
          </div>
        </div>

        <div>
          <div class="section-title">STL Geometry Variant</div>
          <div class="btn-grid">
            <button id="btnVarTopOpt" type="button" class="active">TopOpt (SIMP −14%)</button>
            <button id="btnVarStd" type="button">Standard STLs</button>
          </div>
        </div>

        <div>
          <div class="section-title">Mechanism &amp; Optical Controls</div>
          <div class="ctrl">
            <div class="ctrl-row">
              <span>Exploded LEGO View</span>
              <span id="valExplode" class="mono">0%</span>
            </div>
            <input id="slExplode" type="range" min="0" max="100" step="1" value="0" />
          </div>
          <div class="ctrl">
            <div class="ctrl-row">
              <span id="lblPrismAngle">Prism Table Angle <strong>i</strong> (3:1 Stepper)</span>
              <span id="valI" class="mono">48.6°</span>
            </div>
            <input id="slI" type="range" min="0" max="75" step="0.5" value="48.6" />
          </div>
          <div class="ctrl">
            <div class="ctrl-row">
              <span>Manual Detector Arm <strong>φ</strong> (3:1 AS5600)</span>
              <span id="valArm" class="mono">37.2°</span>
            </div>
            <input id="slArm" type="range" min="0" max="64" step="0.5" value="37.2" />
          </div>
          <div class="toggle-line">
            <span>Auto-track arm to exit beam</span>
            <input id="chkTrack" type="checkbox" checked />
          </div>
          <div class="toggle-line">
            <span>Show off-the-shelf hardware</span>
            <input id="chkHardware" type="checkbox" checked />
          </div>
          <div class="toggle-line">
            <span id="lblWiring">Show wiring, Uno &amp; 18650 bench</span>
            <input id="chkWiring" type="checkbox" checked />
          </div>
          <div class="toggle-line">
            <span>Show 3D laser ray trace</span>
            <input id="chkLaser" type="checkbox" checked />
          </div>
        </div>

        <div>
          <div class="section-title">Camera Views &amp; Presets</div>
          <div class="btn-grid">
            <button id="camIso" type="button">Isometric</button>
            <button id="camTop" type="button">Top (XY)</button>
            <button id="camSide" type="button">Side (Z-Stack)</button>
            <button id="camUnder" type="button">Under-Base</button>
            <button id="camEnc" type="button">AS5600 Magnet Zoom</button>
            <button id="camWiring" type="button">Wiring &amp; Uno</button>
            <button id="presetZero" type="button">i = 0° (Pinhole)</button>
            <button id="presetCrit" type="button">i = 27.9° (TIR)</button>
            <button id="presetMinD" type="button">i = 48.6° (Min D)</button>
            <button id="btnAnim" type="button">▶ Sweep Prism</button>
          </div>
        </div>

        <div>
          <div class="section-title">3D-Printed LEGO Parts (14 STLs)</div>
          <div id="partList" class="part-list"></div>
        </div>
      </div>

      <div id="inspector" class="inspector">
        <strong>Click any part in the list or 3D view</strong>
        <span>All 12 STL parts are watertight, fit Anet A8 (max 196×178 mm), and print flat with zero supports.</span>
      </div>
    </aside>

    <main>
      <canvas id="viewport"></canvas>
      <div class="hud-top">
        <div class="hud-pill">
          <span id="hudMode" class="mode-badge">Stepper · 28BYJ-48</span>
          <span id="hudStatus" style="font-weight:600; color: var(--success);">Minimum Deviation (D = 37.2°)</span>
          <span class="mono" style="color:var(--muted);">n = 1.50</span>
          <span id="hudDev" class="mono">d = 37.2°</span>
          <span id="hudR" class="mono" style="color:var(--warn);">Sensor R: 6%</span>
        </div>
      </div>
      <div class="hud-bottom">
        Left-drag: Orbit · Right-drag / Shift+drag: Pan · Scroll: Zoom · All optics locked to Z = 34.0 mm on one base
      </div>
    </main>
  </div>

  <script id="cad-bundle" type="application/json">__CAD_JSON__</script>
  <script>
    const CAD = JSON.parse(document.getElementById('cad-bundle').textContent);
    const M = CAD.meta;
    const DEG = Math.PI / 180;
    const RAD = 180 / Math.PI;
    const N_GLASS = 1.50;

    // --- Three.js Scene Setup (Z-up CAD coordinates!) ---
    const canvas = document.getElementById('viewport');
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b0e14);

    const camera = new THREE.PerspectiveCamera(40, 1, 1, 2000);
    camera.up.set(0, 0, 1); // CAD Z-up!

    // Studio Lighting
    scene.add(new THREE.AmbientLight(0xdbeafe, 0.55));
    const keyLight = new THREE.DirectionalLight(0xffffff, 0.95);
    keyLight.position.set(140, -180, 260);
    keyLight.castShadow = true;
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0x93c5fd, 0.45);
    fillLight.position.set(-180, 140, 120);
    scene.add(fillLight);
    const bottomLight = new THREE.DirectionalLight(0xfde68a, 0.35);
    bottomLight.position.set(40, 60, -180);
    scene.add(bottomLight);

    // Subtle desk grid at feet bottom (Z = -(base_thick + foot_h) = -27 mm)
    const deskZ = -(M.base_thick + M.foot_h);
    const grid = new THREE.GridHelper(320, 32, 0x2a3548, 0x19202e);
    grid.rotation.x = Math.PI / 2;
    grid.position.z = deskZ;
    scene.add(grid);

    // --- Kinematic Pivot Groups ---
    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    const prismTablePivot = new THREE.Group(); // rotates around (0,0,Z) by -i
    const detectorArmPivot = new THREE.Group(); // rotates around (0,0,Z) by -armDeg
    const stepperPinionPivot = new THREE.Group(); // centered at stepper shaft
    stepperPinionPivot.position.set(M.stepper_shaft[0], M.stepper_shaft[1], 0);
    const armPinionPivot = new THREE.Group(); // centered at enc shaft
    armPinionPivot.position.set(M.enc_shaft[0], M.enc_shaft[1], 0);

    rootGroup.add(prismTablePivot, detectorArmPivot, stepperPinionPivot, armPinionPivot);

    // --- Build CAD Meshes from Embedded build123d Data ---
    const partEntries = [];
    const clickableMeshes = [];

    function makeGeometryFromData(meshObj, offset) {
      const geom = new THREE.BufferGeometry();
      const verts = new Float32Array(meshObj.v);
      if (offset) {
        for (let k = 0; k < verts.length; k += 3) {
          verts[k] -= offset[0];
          verts[k + 1] -= offset[1];
          verts[k + 2] -= offset[2];
        }
      }
      geom.setAttribute('position', new THREE.BufferAttribute(verts, 3));
      geom.setIndex(meshObj.f);
      geom.computeVertexNormals();
      return geom;
    }

    CAD.parts.forEach((p) => {
      let parent = rootGroup;
      let localOffset = null;
      if (p.group === 'prism_table') parent = prismTablePivot;
      else if (p.group === 'detector_arm') parent = detectorArmPivot;
      else if (p.group === 'stepper_pinion') {
        parent = stepperPinionPivot;
        localOffset = [M.stepper_shaft[0], M.stepper_shaft[1], 0];
      } else if (p.group === 'arm_pinion') {
        parent = armPinionPivot;
        localOffset = [M.enc_shaft[0], M.enc_shaft[1], 0];
      }

      const geomStd = makeGeometryFromData(p.mesh, localOffset);
      const geomTopOpt = p.mesh_topopt ? makeGeometryFromData(p.mesh_topopt, localOffset) : null;
      const mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(p.color),
        roughness: 0.45,
        metalness: 0.12,
      });
      const mesh = new THREE.Mesh(geomTopOpt || geomStd, mat);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.userData = { partId: p.id };
      parent.add(mesh);

      partEntries.push({ spec: p, mesh, mat, geomStd, geomTopOpt, baseColor: new THREE.Color(p.color) });
      clickableMeshes.push(mesh);
    });

    // --- Off-the-Shelf Hardware Ghost Models (Glass Prism, 608ZZ, 28BYJ-48, AS5600s, KY-008, BPW34s) ---
    const hwFixed = new THREE.Group();
    const hwPrism = new THREE.Group();
    const hwArm = new THREE.Group();
    rootGroup.add(hwFixed);
    prismTablePivot.add(hwPrism);
    detectorArmPivot.add(hwArm);

    // 1. Equilateral Glass Prism (40 mm face, 30 mm tall, entry midpoint at (0,0), resting on Z = 22)
    {
      const s = M.prism_side, hTri = Math.sqrt(3) / 2 * s;
      const triShape = new THREE.Shape();
      triShape.moveTo(0, s / 2);
      triShape.lineTo(0, -s / 2);
      triShape.lineTo(hTri, 0);
      triShape.closePath();
      const prismGeom = new THREE.ExtrudeGeometry(triShape, { depth: M.prism_h, bevelEnabled: false });
      const prismMat = new THREE.MeshPhysicalMaterial({
        color: 0x7dd3fc, transparent: true, opacity: 0.36, roughness: 0.08, metalness: 0.05, clearcoat: 1.0,
      });
      const prismMesh = new THREE.Mesh(prismGeom, prismMat);
      prismMesh.position.z = M.table_deck_z + 0.1;
      hwPrism.add(prismMesh);
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(prismGeom), new THREE.LineBasicMaterial({ color: 0xbae6fd }));
      edges.position.z = M.table_deck_z + 0.1;
      hwPrism.add(edges);
    }

    // 2. DUAL Stacked 608ZZ Steel Bearings (2x 8x22x7 mm at Z = 1..15 mm -> zero prism table wobble!)
    {
      const outer = new THREE.Shape();
      outer.absarc(0, 0, 11, 0, Math.PI * 2, false);
      const hole = new THREE.Path();
      hole.absarc(0, 0, 4, 0, Math.PI * 2, true);
      outer.holes.push(hole);
      const bGeom = new THREE.ExtrudeGeometry(outer, { depth: 6.8, bevelEnabled: false });
      const bMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.85, roughness: 0.25 });
      const b1 = new THREE.Mesh(bGeom, bMat); b1.position.z = 1.0;
      const b2 = new THREE.Mesh(bGeom, bMat); b2.position.z = 8.0;
      hwFixed.add(b1, b2);
    }

    // 3. 28BYJ-48 Stepper Motor dropping into top opening (ears rest on Z = stepper_seat_z = +5 mm!)
    const stepperHwGroup = new THREE.Group();
    hwFixed.add(stepperHwGroup);
    {
      const seatZ = M.stepper_seat_z || 5.0;
      const sRad = (M.stepper_angle || 120) * DEG;
      const earRad = sRad - Math.PI / 2;

      const motorGrp = new THREE.Group();
      // Main Ø28x19 mm silver steel body hanging from seatZ down to seatZ-19
      const bodyGeom = new THREE.CylinderGeometry(14, 14, 19, 32);
      bodyGeom.rotateX(Math.PI / 2);
      const metalMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.78, roughness: 0.28 });
      const body = new THREE.Mesh(bodyGeom, metalMat);
      body.position.set(M.stepper_body[0], M.stepper_body[1], seatZ - 9.5);
      motorGrp.add(body);

      // Mounting ear plate with real rounded tabs + 2x M3x25 bolts clamping top ears -> baseplate -> under-cradle!
      const earShape = new THREE.Shape();
      earShape.moveTo(-17.5, -3.5);
      earShape.lineTo(17.5, -3.5);
      earShape.absarc(17.5, 0, 3.5, -Math.PI / 2, Math.PI / 2, false);
      earShape.lineTo(-17.5, 3.5);
      earShape.absarc(-17.5, 0, 3.5, Math.PI / 2, 3 * Math.PI / 2, false);
      [-17.5, 17.5].forEach((hx) => {
        const h = new THREE.Path();
        h.absarc(hx, 0, 2.1, 0, Math.PI * 2, true);
        earShape.holes.push(h);
      });
      const ears = new THREE.Mesh(new THREE.ExtrudeGeometry(earShape, { depth: 1.0, bevelEnabled: false }), metalMat);
      ears.position.set(M.stepper_body[0], M.stepper_body[1], seatZ);
      ears.rotation.z = earRad;
      motorGrp.add(ears);

      // Visible M3x25 stainless steel socket bolts + hex nuts clamping the motor & anti-vibration under-cradle!
      const boltMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.9, roughness: 0.2 });
      [-17.5, 17.5].forEach((dEar) => {
        const bx = M.stepper_body[0] + dEar * Math.cos(earRad);
        const by = M.stepper_body[1] + dEar * Math.sin(earRad);
        // Socket cap head sitting on top of metal ear (Z = seatZ+1 .. seatZ+4)
        const headG = new THREE.CylinderGeometry(2.75, 2.75, 3.0, 16);
        headG.rotateX(Math.PI / 2);
        const head = new THREE.Mesh(headG, boltMat);
        head.position.set(bx, by, seatZ + 2.5);
        motorGrp.add(head);
        // Threaded M3x25 shaft going straight through ear -> baseplate -> bottom under-cradle!
        const shankG = new THREE.CylinderGeometry(1.5, 1.5, 24.0, 12);
        shankG.rotateX(Math.PI / 2);
        const shank = new THREE.Mesh(shankG, boltMat);
        shank.position.set(bx, by, seatZ - 11.0);
        motorGrp.add(shank);
        // Captive M3 hex nut seated inside bottom of under-cradle (Z = -16.5..-14.0)
        const nutG = new THREE.CylinderGeometry(3.2, 3.2, 2.5, 6);
        nutG.rotateX(Math.PI / 2);
        const nut = new THREE.Mesh(nutG, boltMat);
        nut.position.set(bx, by, -15.2);
        motorGrp.add(nut);
      });

      // Blue plastic wire housing on far outward edge of motor body
      const cap = new THREE.Mesh(new THREE.BoxGeometry(7, 15, 17), new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.4 }));
      cap.position.set(M.stepper_body[0] + 13.5 * Math.cos(sRad), M.stepper_body[1] + 13.5 * Math.sin(sRad), seatZ - 9.5);
      cap.rotation.z = sRad;
      motorGrp.add(cap);

      // Protruding Ø5 mm brass/steel Double-D output shaft rising from seatZ up to seatZ + 10 mm!
      const shaftGeom = new THREE.CylinderGeometry(2.5, 2.5, 10, 16);
      shaftGeom.rotateX(Math.PI / 2);
      const shaft = new THREE.Mesh(shaftGeom, new THREE.MeshStandardMaterial({ color: 0xfbbf24, metalness: 0.85, roughness: 0.2 }));
      shaft.position.set(M.stepper_shaft[0], M.stepper_shaft[1], seatZ + 5.0);
      motorGrp.add(shaft);

      stepperHwGroup.add(motorGrp);
    }

    // 4. 2x Purple AS5600 PCBs + Black Square Hall IC Chips + Spinning Red/Blue Diametric Magnets (2.0 mm air gap!)
    function makeDiametricMagnet() {
      const mg = new THREE.Group();
      // Half Red (North pole) + Half Blue (South pole) Ø6 x 2.5 mm disc magnet!
      const nHalf = new THREE.CylinderGeometry(3.0, 3.0, 2.5, 20, 1, false, 0, Math.PI);
      nHalf.rotateX(Math.PI / 2);
      const sHalf = new THREE.CylinderGeometry(3.0, 3.0, 2.5, 20, 1, false, Math.PI, Math.PI);
      sHalf.rotateX(Math.PI / 2);
      mg.add(new THREE.Mesh(nHalf, new THREE.MeshStandardMaterial({ color: 0xef4444, metalness: 0.4, roughness: 0.3 })));
      mg.add(new THREE.Mesh(sHalf, new THREE.MeshStandardMaterial({ color: 0x3b82f6, metalness: 0.4, roughness: 0.3 })));
      return mg;
    }

    const zMagCtr = (M.z_magnet_bot ?? -4.2) + 1.25;
    const zPinionMagCtr = (M.z_pinion_mag_bot ?? -6.8) + 1.25;
    const as2Drop = M.as5600_2_spacer_h ?? 2.0;
    const zPcbCtr = -(M.base_thick ?? 4.0) - 4.2;
    const zChipCtr = (M.z_ic_top ?? -6.2) - 0.6;

    // Magnet #1 inside bottom of center shaft pin (rotates WITH prismTablePivot at exact 2.0 mm above AS5600 #1!)
    const mag1 = makeDiametricMagnet();
    mag1.position.set(0, 0, zMagCtr);
    hwPrism.add(mag1);

    // Magnet #2 inside bottom of hex-nut glue-in cap 08b (rotates 3:1 WITH armPinionPivot at 1.4 mm above spaced AS5600 #2!)
    const hwArmPinion = new THREE.Group();
    armPinionPivot.add(hwArmPinion);
    const mag2 = makeDiametricMagnet();
    mag2.position.set(0, 0, zPinionMagCtr);
    hwArmPinion.add(mag2);

    // Stationary White AS5600 #1 (center, flush) and AS5600 #2 (under arm pinion, spaced down 2.0 mm by Part 8c!)
    [ [0, 0, 0, 0], [M.enc_shaft[0], M.enc_shaft[1], Math.PI / 2, -as2Drop] ].forEach(([x, y, rz, dz]) => {
      const grp = new THREE.Group();
      grp.position.set(x, y, dz);
      grp.rotation.z = rz;
      // White 23.2 x 22.7 mm AS5600 PCB
      const pcb = new THREE.Mesh(new THREE.BoxGeometry(23.2, 22.7, 1.6), new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.45 }));
      pcb.position.z = zPcbCtr;
      grp.add(pcb);
      // Black square AS5600 SOIC-8 Hall IC chip on TOP face (2.0 mm below red/blue diametric magnet!)
      const chip = new THREE.Mesh(new THREE.BoxGeometry(5.0, 5.0, 1.2), new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.3 }));
      chip.position.z = zChipCtr;
      grp.add(chip);
      // Straight male pin headers soldered facing DOWNWARD through the two bottom cradle slots + female DuPont housings!
      const pinMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.9, roughness: 0.2 });
      const dupontMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.5 });
      [ [-6.8, 3], [6.8, 4] ].forEach(([px, count]) => {
        const blk = new THREE.Mesh(new THREE.BoxGeometry(2.6, count * 2.54, 12.0), dupontMat);
        blk.position.set(px, 0, zPcbCtr - 7.8);
        grp.add(blk);
        for (let k = 0; k < count; k++) {
          const py = (k - (count - 1) / 2) * 2.54;
          const pin = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.65, 9.0), pinMat);
          pin.position.set(px, py, zPcbCtr - 4.5);
          grp.add(pin);
        }
      });
      hwFixed.add(grp);
    });

    // 5. KY-008 Brass Laser Head + White Pinhole Card
    {
      const barrel = new THREE.Mesh(new THREE.CylinderGeometry(3.25, 3.25, 16, 20), new THREE.MeshStandardMaterial({ color: 0xeab308, metalness: 0.8, roughness: 0.25 }));
      barrel.rotation.z = Math.PI / 2;
      barrel.position.set(M.laser_x + 2, 0, M.z_beam);
      hwFixed.add(barrel);

      const card = new THREE.Mesh(new THREE.BoxGeometry(1.0, 14, 14), new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.9 }));
      card.position.set(M.laser_x + 8.0, 0, M.z_beam);
      hwFixed.add(card);
    }

    // --- NON-PRINTED EXTERNAL ELECTRONICS BENCH & LIVE WIRING HARNESS (Visual Only!) ---
    // Placed neatly at the back-left of the unified baseplate on the lab desk (Z = deskZ)
    const wiringBench = new THREE.Group();
    scene.add(wiringBench);

    function makeLabelSprite(text, bgHex = '#1e293b', fgHex = '#f8fafc') {
      const c = document.createElement('canvas');
      c.width = 256; c.height = 56;
      const g = c.getContext('2d');
      g.fillStyle = bgHex;
      g.beginPath(); g.roundRect(4, 4, 248, 48, 10); g.fill();
      g.strokeStyle = 'rgba(255,255,255,0.22)'; g.lineWidth = 2; g.stroke();
      g.fillStyle = fgHex;
      g.font = 'bold 22px -apple-system, BlinkMacSystemFont, sans-serif';
      g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(text, 128, 29);
      const tex = new THREE.CanvasTexture(c);
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true }));
      sp.scale.set(42, 9.2, 1);
      return sp;
    }

    function addTube(parent, pts, colorHex, radius = 1.0) {
      const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)));
      const geom = new THREE.TubeGeometry(curve, 24, radius, 7, false);
      const mat = new THREE.MeshStandardMaterial({ color: colorHex, roughness: 0.55 });
      const m = new THREE.Mesh(geom, mat);
      parent.add(m);
      return m;
    }

    // Bench layout coordinates (all resting at deskZ = -19 mm, left/rear of baseplate X < -105 mm)
    const bbPos = [-142, 12, deskZ];       // 400-pt Breadboard (83 x 55 x 9 mm)
    const unoPos = [-148, -62, deskZ];     // Arduino Uno R3 (69 x 53 x 12 mm)
    const ulnPos = [-132, 68, deskZ];      // ULN2003 Stepper Driver (35 x 32 mm)
    const buckPos = [-182, 68, deskZ];     // LM2596 5V Buck Converter (43 x 21 mm)
    const batPos = [-218, 12, deskZ];      // 2x 18650 Dual Battery Holder (77 x 41 x 21 mm)

    // 1. 400-pt Mini Breadboard + LM358 DIP-8 + Buzzer + JST-XH 2.54mm Headers
    {
      const bb = new THREE.Mesh(new THREE.BoxGeometry(55, 83, 9), new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.6 }));
      bb.position.set(bbPos[0], bbPos[1], deskZ + 4.5);
      wiringBench.add(bb);
      // Red/Blue power rails
      const rRail = new THREE.Mesh(new THREE.BoxGeometry(2, 78, 0.4), new THREE.MeshBasicMaterial({ color: 0xef4444 }));
      rRail.position.set(bbPos[0] - 22, bbPos[1], deskZ + 9.2);
      const bRail = new THREE.Mesh(new THREE.BoxGeometry(2, 78, 0.4), new THREE.MeshBasicMaterial({ color: 0x3b82f6 }));
      bRail.position.set(bbPos[0] - 18, bbPos[1], deskZ + 9.2);
      wiringBench.add(rRail, bRail);
      // LM358 DIP-8 IC
      const ic = new THREE.Mesh(new THREE.BoxGeometry(8, 10, 4), new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.4 }));
      ic.position.set(bbPos[0], bbPos[1] + 6, deskZ + 11);
      wiringBench.add(ic);
      // 5V Active/Passive Buzzer (black cylinder on breadboard)
      const buzGeom = new THREE.CylinderGeometry(6, 6, 9, 20);
      buzGeom.rotateX(Math.PI / 2);
      const buz = new THREE.Mesh(buzGeom, new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.35 }));
      buz.position.set(bbPos[0], bbPos[1] - 22, deskZ + 13.5);
      wiringBench.add(buz);
      // White JST-XH 2.54mm male sockets along right edge of breadboard facing spectrometer!
      [30, 18, 6, -6, -18].forEach((dy, idx) => {
        const wLen = idx < 2 ? 12 : 7; // 4-pin for AS5600 #1/#2, 2-pin for Laser & 2x BPW34
        const jst = new THREE.Mesh(new THREE.BoxGeometry(6, wLen, 7), new THREE.MeshStandardMaterial({ color: 0xfef9c3, roughness: 0.4 }));
        jst.position.set(bbPos[0] + 22, bbPos[1] + dy, deskZ + 12.5);
        wiringBench.add(jst);
      });
      const lbl = makeLabelSprite('Breadboard · LM358 · Buzzer · JST-XH');
      lbl.scale.set(54, 10, 1);
      lbl.position.set(bbPos[0], bbPos[1], deskZ + 25);
      wiringBench.add(lbl);
    }

    // 2. Arduino Uno R3 (USB -> Laptop PC for Python Qt / Rust GPUI)
    {
      const pcb = new THREE.Mesh(new THREE.BoxGeometry(69, 53, 2), new THREE.MeshStandardMaterial({ color: 0x0e7490, roughness: 0.35 }));
      pcb.position.set(unoPos[0], unoPos[1], deskZ + 2);
      wiringBench.add(pcb);
      // Silver USB-B port facing left toward laptop
      const usb = new THREE.Mesh(new THREE.BoxGeometry(16, 12, 11), new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.85, roughness: 0.25 }));
      usb.position.set(unoPos[0] - 28, unoPos[1] + 10, deskZ + 8.5);
      wiringBench.add(usb);
      // Pin headers
      const h1 = new THREE.Mesh(new THREE.BoxGeometry(44, 3, 8), new THREE.MeshStandardMaterial({ color: 0x111827 }));
      h1.position.set(unoPos[0] + 4, unoPos[1] + 22, deskZ + 7);
      const h2 = h1.clone(); h2.position.y = unoPos[1] - 22;
      wiringBench.add(h1, h2);
      const lbl = makeLabelSprite('Arduino Uno (USB → PC)', '#0e7490');
      lbl.position.set(unoPos[0], unoPos[1], deskZ + 21);
      wiringBench.add(lbl);
    }

    // 3. ULN2003 + LM2596 + 2x 18650 (only needed in Stepper mode! Hidden in Manual USB-Only mode!)
    const stepperWiringGroup = new THREE.Group();
    wiringBench.add(stepperWiringGroup);

    // 3a. ULN2003 Stepper Driver Board (with white JST-XH 5P socket)
    {
      const pcb = new THREE.Mesh(new THREE.BoxGeometry(35, 32, 2), new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.4 }));
      pcb.position.set(ulnPos[0], ulnPos[1], deskZ + 2);
      stepperWiringGroup.add(pcb);
      const jst5 = new THREE.Mesh(new THREE.BoxGeometry(6, 15, 7), new THREE.MeshStandardMaterial({ color: 0xfef9c3 }));
      jst5.position.set(ulnPos[0] + 13, ulnPos[1], deskZ + 6.5);
      stepperWiringGroup.add(jst5);
      const lbl = makeLabelSprite('ULN2003 Driver', '#15803d');
      lbl.scale.set(34, 8, 1);
      lbl.position.set(ulnPos[0], ulnPos[1], deskZ + 17);
      stepperWiringGroup.add(lbl);
    }

    // 4. LM2596 5V Buck Converter (7.4-8.4V -> 5.0V for Stepper Only!)
    {
      const pcb = new THREE.Mesh(new THREE.BoxGeometry(42, 22, 2), new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.4 }));
      pcb.position.set(buckPos[0], buckPos[1], deskZ + 2);
      stepperWiringGroup.add(pcb);
      const ind = new THREE.Mesh(new THREE.BoxGeometry(11, 11, 7), new THREE.MeshStandardMaterial({ color: 0x1e293b }));
      ind.position.set(buckPos[0] - 4, buckPos[1], deskZ + 6.5);
      stepperWiringGroup.add(ind);
      const lbl = makeLabelSprite('LM2596 5V Buck', '#1d4ed8');
      lbl.scale.set(34, 8, 1);
      lbl.position.set(buckPos[0], buckPos[1], deskZ + 17);
      stepperWiringGroup.add(lbl);
    }

    // 5. 2x 18650 Dual Li-Ion Battery Casing (7.4V - 8.4V)
    {
      const caseBox = new THREE.Mesh(new THREE.BoxGeometry(42, 77, 16), new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.7 }));
      caseBox.position.set(batPos[0], batPos[1], deskZ + 8);
      stepperWiringGroup.add(caseBox);
      [-10, 10].forEach((dx) => {
        const cellG = new THREE.CylinderGeometry(9, 9, 65, 20);
        const cell = new THREE.Mesh(cellG, new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.3, metalness: 0.2 }));
        cell.position.set(batPos[0] + dx, batPos[1], deskZ + 12);
        stepperWiringGroup.add(cell);
      });
      const lbl = makeLabelSprite('2× 18650 (7.4–8.4V)', '#0369a1');
      lbl.scale.set(42, 8.5, 1);
      lbl.position.set(batPos[0], batPos[1], deskZ + 28);
      stepperWiringGroup.add(lbl);
    }

    // --- Static 3D Wiring Harnesses (Under-Base Routing -> Rear-Left Exit -> JST-XH!) ---
    const exitPt = [-88, 30, -10]; // Rear-left baseplate cable exit!
    // 28BYJ-48 JST-XH 5P ribbon -> ULN2003 (stepper mode only)
    addTube(stepperWiringGroup, [
      [M.stepper_body[0] - 10, M.stepper_body[1] + 10, -4],
      [-86, 62, -10],
      [ulnPos[0] + 13, ulnPos[1], deskZ + 8],
    ], 0x38bdf8, 1.8);

    // AS5600 #1 (Center I2C 4-wire) -> plugs straight onto downward male pins underneath cradle -> Breadboard JST 4P
    addTube(wiringBench, [
      [6.8, 0, zPcbCtr - 14],
      [-28, 10, deskZ + 5],
      [-86, 26, deskZ + 6],
      [bbPos[0] + 22, bbPos[1] + 30, deskZ + 13],
    ], 0xa855f7, 1.3);

    // AS5600 #2 (Arm Encoder 3-wire) -> plugs straight onto downward male pins underneath cradle #2 -> Breadboard JST 4P
    addTube(wiringBench, [
      [M.enc_shaft[0], M.enc_shaft[1] - 6.8, zPcbCtr - 14],
      [-65, -40, deskZ + 5],
      [-92, 10, deskZ + 6],
      [bbPos[0] + 22, bbPos[1] + 18, deskZ + 13],
    ], 0xec4899, 1.2);

    // KY-008 Laser 2-wire -> drops through new baseplate hole at (-86.5, 0) -> under base -> Breadboard JST 2P
    addTube(wiringBench, [
      [M.laser_x - 10, 0, M.z_beam - 2],
      [M.laser_x - 10.5, 0, -10],
      [-88, 14, -12],
      [bbPos[0] + 22, bbPos[1] + 6, deskZ + 13],
    ], 0xef4444, 1.0);

    // 2x 18650 -> LM2596 Buck (Red +7.4V, Black GND) -> ULN2003 (5V) + Common GND to Breadboard (stepper mode only)
    addTube(stepperWiringGroup, [[batPos[0] + 6, batPos[1] + 38, deskZ + 12], [buckPos[0] - 18, buckPos[1], deskZ + 6]], 0xdc2626, 1.3);
    addTube(stepperWiringGroup, [[batPos[0] - 6, batPos[1] + 38, deskZ + 12], [buckPos[0] - 18, buckPos[1] - 5, deskZ + 5]], 0x334155, 1.3);
    addTube(stepperWiringGroup, [[buckPos[0] + 20, buckPos[1] + 3, deskZ + 6], [ulnPos[0] - 15, ulnPos[1] + 3, deskZ + 6]], 0xf97316, 1.2);
    addTube(stepperWiringGroup, [[buckPos[0] + 20, buckPos[1] - 4, deskZ + 5], [ulnPos[0] - 15, ulnPos[1] - 4, deskZ + 5], [bbPos[0] - 18, bbPos[1] + 34, deskZ + 10]], 0x475569, 1.1);

    // Breadboard <-> Arduino Uno jumper bundle (A0, A1, A2, A4/A5, D6, D7, 5V, GND) & ULN2003 D8-D11
    addTube(wiringBench, [[bbPos[0], bbPos[1] - 38, deskZ + 11], [unoPos[0] + 8, unoPos[1] + 22, deskZ + 11]], 0xfacc15, 2.0);
    addTube(stepperWiringGroup, [[ulnPos[0] - 6, ulnPos[1] - 14, deskZ + 6], [-110, -10, deskZ + 10], [unoPos[0] + 20, unoPos[1] + 22, deskZ + 11]], 0x22c55e, 1.5);

    // Dynamic flexing wires for BPW34 #1 (OUTWARD from Arm Head spout) and BPW34 #2 (OUTWARD from Diffuser Box spout!)
    let dynWireArm = null;
    let dynWireSensorR = null;
    function updateDynamicWires(iRad, armRad) {
      if (dynWireArm) { wiringBench.remove(dynWireArm); dynWireArm.geometry.dispose(); }
      if (dynWireSensorR) { wiringBench.remove(dynWireSensorR); dynWireSensorR.geometry.dispose(); }

      // BPW34 #1 wire: Exits straight OUTWARD from rear spout on Arm Slit Head (+X), loops cleanly outside desk -> Breadboard!
      const rotArm = (x, y, z) => [x * Math.cos(-armRad) - y * Math.sin(-armRad), x * Math.sin(-armRad) + y * Math.cos(-armRad), z];
      dynWireArm = addTube(wiringBench, [
        rotArm(108, 0, 29.5),
        rotArm(126, 0, 14),
        [75, -112, deskZ + 3],
        [-30, -116, deskZ + 3],
        [-105, -72, deskZ + 6],
        [bbPos[0] + 22, bbPos[1] - 6, deskZ + 13],
      ], 0x14b8a6, 1.0);

      // BPW34 #2 wire: Exits straight OUTWARD from rear spout on Sensor R Diffuser Box (never touches gear teeth!) -> loose outer loop -> Breadboard!
      const tx = Math.sqrt(3) / 2, ty = 0.5, nx = 0.5, ny = -Math.sqrt(3) / 2;
      const rxSpout = 27 * tx + 24 * nx, rySpout = -20 + 27 * ty + 24 * ny;
      const rxOut   = 27 * tx + 44 * nx, ryOut   = -20 + 27 * ty + 44 * ny;
      const rotTbl = (x, y, z) => [x * Math.cos(-iRad) - y * Math.sin(-iRad), x * Math.sin(-iRad) + y * Math.cos(-iRad), z];
      dynWireSensorR = addTube(wiringBench, [
        rotTbl(rxSpout, rySpout, M.table_deck_z + 7),
        rotTbl(rxOut, ryOut, M.table_deck_z + 4),
        [-20, -108, deskZ + 8],
        [-98, -42, deskZ + 8],
        [bbPos[0] + 22, bbPos[1] - 18, deskZ + 13],
      ], 0xf59e0b, 1.0);
    }

    // --- Live 3D Red Laser Ray Trace (at exact Z_BEAM = 34.0 mm) ---
    const laserGroup = new THREE.Group();
    scene.add(laserGroup);

    function makeRayCyl(colorHex, radius) {
      const g = new THREE.CylinderGeometry(radius, radius, 1, 10);
      const m = new THREE.MeshBasicMaterial({ color: colorHex, transparent: true, opacity: 0.95 });
      return new THREE.Mesh(g, m);
    }
    const rayIn = makeRayCyl(0xff2e2e, 0.75);
    const rayInt = makeRayCyl(0xff2e2e, 0.7);
    const rayExit = makeRayCyl(0xff2e2e, 0.75);
    const rayRefl = makeRayCyl(0xff7a1a, 0.7);
    const rayBack = makeRayCyl(0x22c55e, 0.55);
    laserGroup.add(rayIn, rayInt, rayExit, rayRefl, rayBack);

    function positionRaySegment(mesh, p1, p2, visible, opacity = 0.95) {
      mesh.visible = visible;
      if (!visible) return;
      const v1 = new THREE.Vector3(...p1);
      const v2 = new THREE.Vector3(...p2);
      const diff = v2.clone().sub(v1);
      const len = diff.length();
      if (len < 0.01) { mesh.visible = false; return; }
      mesh.scale.set(1, len, 1);
      mesh.position.copy(v1).add(v2).multiplyScalar(0.5);
      mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), diff.normalize());
      mesh.material.opacity = opacity;
    }

    // --- Physics Ray Tracer ---
    function fresnelR(n1, n2, th) {
      const s = (n1 / n2) * Math.sin(th);
      if (s >= 1) return 1;
      const ci = Math.cos(th), ct = Math.sqrt(Math.max(0, 1 - s * s));
      const rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct);
      const rp = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci);
      return 0.5 * (rs * rs + rp * rp);
    }

    function updateKinematicsAndRays() {
      const iDeg = state.iDeg;
      const iRad = iDeg * DEG;
      const r1Rad = Math.asin(Math.sin(iRad) / N_GLASS);
      const r1Deg = r1Rad * RAD;
      const r2Deg = 60 - r1Deg;
      const r2Rad = r2Deg * DEG;
      const sinE = N_GLASS * Math.sin(r2Rad);
      const isTIR = sinE >= 1 - 1e-9;

      let devDeg = null, R2 = 1, T2 = 0;
      if (!isTIR && iDeg > 0.4) {
        const eDeg = Math.asin(sinE) * RAD;
        devDeg = iDeg + eDeg - 60;
        R2 = fresnelR(N_GLASS, 1, r2Rad);
        T2 = 1 - R2;
      }
      const T1 = 1 - fresnelR(1, N_GLASS, iRad);
      const T3 = 1 - fresnelR(N_GLASS, 1, r1Rad);
      const intR = iDeg < 0.4 ? 0 : T1 * R2 * T3;
      const intT = iDeg < 0.4 ? 0 : T1 * T2;

      if (state.autoTrack && devDeg !== null) {
        state.armDeg = Math.min(64, Math.max(0, devDeg));
        el.slArm.value = state.armDeg.toFixed(1);
        el.valArm.textContent = `${state.armDeg.toFixed(1)}°`;
      }

      // Rotate kinematic assemblies (3:1 gear ratios!)
      prismTablePivot.rotation.z = -iRad;
      stepperPinionPivot.rotation.z = +iRad * 3.0; // counter-rotates 3:1!
      detectorArmPivot.rotation.z = -state.armDeg * DEG;
      armPinionPivot.rotation.z = +state.armDeg * DEG * 3.0; // counter-rotates 3:1!
      if (wiringBench.visible) updateDynamicWires(iRad, state.armDeg * DEG);

      // Exploded view offsets
      const ex = state.explode / 100.0;
      partEntries.forEach(({ spec, mesh }) => {
        const [exX, exY, exZ] = spec.explode;
        mesh.position.set(exX * ex, exY * ex, exZ * ex);
      });
      hwPrism.position.set(0, 0, 36 * ex);
      mag1.position.set(0, 0, zMagCtr - 24 * ex); // stays tucked inside 02b_center_shaft_pin (+12*ex net!)
      hwArmPinion.position.set(-16 * ex, -20 * ex, -18 * ex); // stays tucked inside 08b_pinion_bottom_shaft!
      hwArm.position.set(18 * ex, -10 * ex, 10 * ex);

      // Update 3D laser beam segments at Z_BEAM
      const z = M.z_beam;
      const localToWorld = (lx, ly) => {
        const c = Math.cos(iRad), s = Math.sin(iRad);
        return [lx * c + ly * s, -lx * s + ly * c, z];
      };

      const showRays = state.showLaser && ex < 0.05;
      laserGroup.visible = showRays;
      if (showRays) {
        positionRaySegment(rayIn, [M.laser_x + 8, 0, z], [0, 0, z], true, 1.0);

        const s = M.prism_side, hTri = Math.sqrt(3) / 2 * s;
        const tAC = hTri / (Math.cos(r1Rad) + Math.sqrt(3) * Math.sin(r1Rad));
        const p2Loc = [tAC * Math.cos(r1Rad), tAC * Math.sin(r1Rad)];
        const p2W = localToWorld(p2Loc[0], p2Loc[1]);
        positionRaySegment(rayInt, [0, 0, z], p2W, true, 0.95);

        // Back-reflection when near i = 0
        positionRaySegment(rayBack, [0, 0, z], [M.laser_x + 8, 0, z], iDeg <= 0.8, 0.9);

        // Reflected beam to Sensor R diffuser box
        if (iDeg > 0.4) {
          const reflA = (-60 - r1Deg) * DEG;
          const rdx = Math.cos(reflA), rdy = Math.sin(reflA);
          const tBC = (hTri - (p2Loc[0] - Math.sqrt(3) * p2Loc[1])) / (rdx - Math.sqrt(3) * rdy);
          if (tBC > 0) {
            const p3Loc = [p2Loc[0] + tBC * rdx, p2Loc[1] + tBC * rdy];
            const outA = (-60 - iDeg) * DEG;
            const p4Loc = [p3Loc[0] + 4.0 * Math.cos(outA), p3Loc[1] + 4.0 * Math.sin(outA)];
            positionRaySegment(rayRefl, p2W, localToWorld(p4Loc[0], p4Loc[1]), true, 0.2 + 0.8 * (isTIR ? 1 : intR));
          }
        } else {
          rayRefl.visible = false;
        }

        // Exit transmitted beam toward arm slit
        if (!isTIR && devDeg !== null) {
          const dx = Math.cos(-devDeg * DEG), dy = Math.sin(-devDeg * DEG);
          const len = 92;
          positionRaySegment(rayExit, p2W, [p2W[0] + dx * len, p2W[1] + dy * len, z], true, 0.25 + 0.75 * intT);
        } else {
          rayExit.visible = false;
        }
      }

      // HUD telemetry
      el.hudDev.textContent = devDeg !== null ? `d = ${devDeg.toFixed(1)}°` : 'd = TIR';
      el.hudR.textContent = `Sensor R: ${Math.round(intR * 100)}%`;
      if (iDeg <= 0.8) {
        el.hudStatus.textContent = 'Normal Zero Lock (Pinhole ✓)';
        el.hudStatus.style.color = '#10b981';
      } else if (isTIR) {
        el.hudStatus.textContent = 'Total Internal Reflection → Sensor R';
        el.hudStatus.style.color = '#f59e0b';
      } else if (Math.abs(iDeg - 48.6) < 0.8) {
        el.hudStatus.textContent = 'Minimum Deviation (D = 37.2°)';
        el.hudStatus.style.color = '#10b981';
      } else {
        el.hudStatus.textContent = 'Transmitted Exit Beam → Arm Slit';
        el.hudStatus.style.color = '#3b82f6';
      }
    }

    // --- Custom Zero-Dependency Smooth Spherical Orbit + Pan + Zoom Camera ---
    const camState = { theta: -0.78, phi: 0.92, radius: 340, target: new THREE.Vector3(6, -8, 12) };
    function applyCamera() {
      const sinP = Math.sin(camState.phi);
      camera.position.set(
        camState.target.x + camState.radius * sinP * Math.cos(camState.theta),
        camState.target.y + camState.radius * sinP * Math.sin(camState.theta),
        camState.target.z + camState.radius * Math.cos(camState.phi)
      );
      camera.lookAt(camState.target);
    }

    let dragMode = null, prevX = 0, prevY = 0;
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener('pointerdown', (e) => {
      dragMode = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
      prevX = e.clientX; prevY = e.clientY;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!dragMode) return;
      const dx = e.clientX - prevX, dy = e.clientY - prevY;
      prevX = e.clientX; prevY = e.clientY;
      if (dragMode === 'orbit') {
        camState.theta -= dx * 0.008;
        camState.phi = Math.max(0.08, Math.min(Math.PI - 0.08, camState.phi - dy * 0.008));
      } else {
        const right = new THREE.Vector3().crossVectors(camera.getWorldDirection(new THREE.Vector3()), camera.up).normalize();
        const up = new THREE.Vector3().crossVectors(right, camera.getWorldDirection(new THREE.Vector3())).normalize();
        const scale = camState.radius * 0.0014;
        camState.target.addScaledVector(right, -dx * scale).addScaledVector(up, dy * scale);
      }
      applyCamera();
    });
    canvas.addEventListener('pointerup', () => { dragMode = null; });
    canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      camState.radius = Math.max(90, Math.min(850, camState.radius * (1 + e.deltaY * 0.001)));
      applyCamera();
    }, { passive: false });

    // Click-to-select 3D part raycaster
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();
    let downX = 0, downY = 0;
    canvas.addEventListener('pointerdown', (e) => { downX = e.clientX; downY = e.clientY; });
    canvas.addEventListener('pointerup', (e) => {
      if (Math.hypot(e.clientX - downX, e.clientY - downY) > 5) return;
      const rect = canvas.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(mouse, camera);
      const hits = raycaster.intersectObjects(clickableMeshes.filter((m) => m.visible));
      if (hits.length > 0) selectPart(hits[0].object.userData.partId);
    });

    // --- UI State & Part List ---
    const STEPPER_ONLY_IDS = new Set(['04_stepper_pinion', '11_stepper_under_cradle']);
    const state = { driveMode: 'stepper', variant: 'topopt', selectedId: null, explode: 0, iDeg: 48.6, armDeg: 37.2, autoTrack: true, showLaser: true, animating: false, lastT: 0 };
    const el = {
      btnModeStepper: document.getElementById('btnModeStepper'), btnModeManual: document.getElementById('btnModeManual'),
      btnVarTopOpt: document.getElementById('btnVarTopOpt'), btnVarStd: document.getElementById('btnVarStd'),
      lblPrismAngle: document.getElementById('lblPrismAngle'), lblWiring: document.getElementById('lblWiring'),
      hudMode: document.getElementById('hudMode'),
      slExplode: document.getElementById('slExplode'), valExplode: document.getElementById('valExplode'),
      slI: document.getElementById('slI'), valI: document.getElementById('valI'),
      slArm: document.getElementById('slArm'), valArm: document.getElementById('valArm'),
      chkTrack: document.getElementById('chkTrack'), chkHardware: document.getElementById('chkHardware'),
      chkWiring: document.getElementById('chkWiring'),
      chkLaser: document.getElementById('chkLaser'), partList: document.getElementById('partList'),
      inspector: document.getElementById('inspector'), hudStatus: document.getElementById('hudStatus'),
      hudDev: document.getElementById('hudDev'), hudR: document.getElementById('hudR'),
      btnAnim: document.getElementById('btnAnim'),
    };

    function partVolLabel(s) {
      if (state.variant === 'topopt' && s.volume_topopt_cm3 != null) {
        return `${s.volume_topopt_cm3} cm³ (TopOpt −${s.saved_pct}%)`;
      }
      return `${s.volume_cm3} cm³`;
    }

    function selectPart(pid) {
      state.selectedId = pid;
      partEntries.forEach(({ spec, mat }) => {
        const isSel = spec.id === pid;
        mat.emissive.setHex(isSel ? 0x1d4ed8 : 0x000000);
        mat.emissiveIntensity = isSel ? 0.55 : 0;
      });
      document.querySelectorAll('.part-item').forEach((n) => n.classList.toggle('selected', n.dataset.id === pid));
      const found = partEntries.find((e) => e.spec.id === pid);
      if (found) {
        const s = found.spec;
        const folder = state.variant === 'topopt' ? 'cad/stl_topopt/' : 'cad/stl/';
        const skipNote = (state.driveMode === 'manual' && found.stepperOnly) ? ' · <b>Not needed in Manual mode!</b>' : '';
        el.inspector.innerHTML = `<strong>${s.label} (Qty: ${s.qty} · ${s.bbox_mm.join(' × ')} mm · ${partVolLabel(s)})</strong><span>${s.notes} · File: <code>${folder}${s.id}.stl</code>${skipNote}</span>`;
      }
    }

    partEntries.forEach((entry) => {
      const { spec, mesh } = entry;
      entry.stepperOnly = STEPPER_ONLY_IDS.has(spec.id);
      entry.userVisible = true;
      const row = document.createElement('div');
      row.className = 'part-item';
      row.dataset.id = spec.id;
      row.innerHTML = `
        <input type="checkbox" checked />
        <span class="swatch" style="background:${spec.color}"></span>
        <div class="part-meta">
          <div class="part-name">${spec.label}</div>
          <div class="part-dim mono"></div>
        </div>`;
      entry.rowEl = row;
      entry.dimEl = row.querySelector('.part-dim');
      entry.cbEl = row.querySelector('input');
      entry.cbEl.addEventListener('click', (e) => {
        e.stopPropagation();
        entry.userVisible = entry.cbEl.checked;
        mesh.visible = entry.userVisible && !(state.driveMode === 'manual' && entry.stepperOnly);
      });
      row.addEventListener('click', () => selectPart(spec.id));
      el.partList.appendChild(row);
    });

    function refreshPartRows() {
      const isManual = state.driveMode === 'manual';
      partEntries.forEach((entry) => {
        const { spec, mesh, geomStd, geomTopOpt, dimEl, rowEl, cbEl, stepperOnly } = entry;
        mesh.geometry = (state.variant === 'topopt' && geomTopOpt) ? geomTopOpt : geomStd;
        const omitted = isManual && stepperOnly;
        mesh.visible = entry.userVisible && !omitted;
        cbEl.checked = entry.userVisible && !omitted;
        cbEl.disabled = omitted;
        rowEl.classList.toggle('muted-part', omitted);
        const badge = (state.variant === 'topopt' && spec.saved_pct) ? ` · TopOpt −${spec.saved_pct}%` : '';
        const modeTag = omitted ? ' · Skipped (Manual)' : '';
        dimEl.textContent = `${spec.bbox_mm[0]}×${spec.bbox_mm[1]}×${spec.bbox_mm[2]} mm · ×${spec.qty}${badge}${modeTag}`;
      });
    }

    function setDriveMode(mode) {
      state.driveMode = mode;
      const isStepper = mode === 'stepper';
      el.btnModeStepper.classList.toggle('active', isStepper);
      el.btnModeManual.classList.toggle('active', !isStepper);
      stepperHwGroup.visible = isStepper;
      stepperWiringGroup.visible = isStepper;
      el.lblPrismAngle.innerHTML = isStepper
        ? 'Prism Table Angle <strong>i</strong> (3:1 Stepper)'
        : 'Prism Table Angle <strong>i</strong> (Hand-Turned Rim)';
      el.lblWiring.textContent = isStepper
        ? 'Show wiring, Uno & 18650 bench'
        : 'Show wiring & Uno (USB-only bench)';
      el.hudMode.textContent = isStepper ? 'Stepper · 28BYJ-48' : 'Manual · USB-Only';
      el.hudMode.classList.toggle('manual', !isStepper);
      refreshPartRows();
      if (state.selectedId) {
        selectPart(state.selectedId);
      } else {
        el.inspector.innerHTML = isStepper
          ? '<strong>Stepper Mode (28BYJ-48 + ULN2003 + 2× 18650)</strong><span>Automated 3:1 prism sweep (0.029°/half-step) + AS5600 #1 angle feedback. All 12 printed STLs installed.</span>'
          : '<strong>Manual Mode (No Stepper · USB-Only Power!)</strong><span>Drops 28BYJ-48, ULN2003, LM2596, 2× 18650, Part 04 &amp; Part 11. Rotate the 48T prism rim freely by hand on dual 608ZZ bearings while AS5600 #1 reads i at 0.088°!</span>';
      }
    }

    function setVariant(v) {
      state.variant = v;
      el.btnVarTopOpt.classList.toggle('active', v === 'topopt');
      el.btnVarStd.classList.toggle('active', v === 'standard');
      refreshPartRows();
      if (state.selectedId) selectPart(state.selectedId);
      else {
        el.inspector.innerHTML = v === 'topopt'
          ? '<strong>Viewing SIMP Topology-Optimized Kit (cad/stl_topopt/)</strong><span>Smooth FEA organic trusses + 55° diamond stems · ~124 g PLA at 15% infill · 0 supports · drop-in compatible with cad/stl/.</span>'
          : '<strong>Viewing Standard Kit (cad/stl/)</strong><span>All 12 STL parts are watertight, fit Ender-6 &amp; Anet A8 (max 196×180 mm), and print flat with zero supports.</span>';
      }
    }
    el.btnModeStepper.addEventListener('click', () => setDriveMode('stepper'));
    el.btnModeManual.addEventListener('click', () => setDriveMode('manual'));
    el.btnVarTopOpt.addEventListener('click', () => setVariant('topopt'));
    el.btnVarStd.addEventListener('click', () => setVariant('standard'));
    setDriveMode('stepper');
    setVariant('topopt');

    el.slExplode.addEventListener('input', (e) => { state.explode = +e.target.value; el.valExplode.textContent = `${state.explode}%`; updateKinematicsAndRays(); });
    el.slI.addEventListener('input', (e) => { state.animating = false; el.btnAnim.textContent = '▶ Sweep'; state.iDeg = +e.target.value; el.valI.textContent = `${state.iDeg.toFixed(1)}°`; updateKinematicsAndRays(); });
    el.slArm.addEventListener('input', (e) => { state.autoTrack = false; el.chkTrack.checked = false; state.armDeg = +e.target.value; el.valArm.textContent = `${state.armDeg.toFixed(1)}°`; updateKinematicsAndRays(); });
    el.chkTrack.addEventListener('change', (e) => { state.autoTrack = e.target.checked; updateKinematicsAndRays(); });
    el.chkHardware.addEventListener('change', (e) => { hwFixed.visible = hwPrism.visible = hwArm.visible = hwArmPinion.visible = e.target.checked; });
    el.chkWiring.addEventListener('change', (e) => { wiringBench.visible = e.target.checked; if (e.target.checked) updateKinematicsAndRays(); });
    el.chkLaser.addEventListener('change', (e) => { state.showLaser = e.target.checked; updateKinematicsAndRays(); });

    document.getElementById('camIso').addEventListener('click', () => { camState.theta = -0.78; camState.phi = 0.92; camState.radius = 390; camState.target.set(-30, -8, 10); applyCamera(); });
    document.getElementById('camTop').addEventListener('click', () => { camState.theta = -Math.PI / 2; camState.phi = 0.08; camState.radius = 440; camState.target.set(-38, -6, 8); applyCamera(); });
    document.getElementById('camSide').addEventListener('click', () => { camState.theta = -Math.PI / 2; camState.phi = 1.48; camState.radius = 330; camState.target.set(0, 0, 12); applyCamera(); });
    document.getElementById('camUnder').addEventListener('click', () => { camState.theta = -0.75; camState.phi = 2.38; camState.radius = 350; camState.target.set(-20, -4, -10); applyCamera(); });
    document.getElementById('camEnc').addEventListener('click', () => { camState.theta = -2.35; camState.phi = 1.72; camState.radius = 95; camState.target.set(-10, -14, -6); applyCamera(); });
    document.getElementById('camWiring').addEventListener('click', () => { camState.theta = -2.25; camState.phi = 0.85; camState.radius = 340; camState.target.set(-125, 4, -2); applyCamera(); });

    const setI = (val) => { state.animating = false; el.btnAnim.textContent = '▶ Sweep'; state.iDeg = val; el.slI.value = val; el.valI.textContent = `${val.toFixed(1)}°`; updateKinematicsAndRays(); };
    document.getElementById('presetZero').addEventListener('click', () => setI(0));
    document.getElementById('presetCrit').addEventListener('click', () => setI(27.9));
    document.getElementById('presetMinD').addEventListener('click', () => setI(48.6));

    el.btnAnim.addEventListener('click', () => {
      state.animating = !state.animating;
      el.btnAnim.textContent = state.animating ? '⏸ Pause' : '▶ Sweep';
      if (state.animating && state.iDeg >= 74) state.iDeg = 0;
      state.lastT = performance.now();
    });

    function resize() {
      const p = canvas.parentElement;
      const w = p.clientWidth, h = p.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    window.addEventListener('resize', resize);
    resize();
    applyCamera();
    updateKinematicsAndRays();

    function animate(now) {
      requestAnimationFrame(animate);
      if (state.animating) {
        const dt = Math.min(0.05, (now - state.lastT) / 1000);
        state.lastT = now;
        state.iDeg += dt * 11;
        if (state.iDeg >= 75) { state.iDeg = 75; state.animating = false; el.btnAnim.textContent = '▶ Sweep'; }
        el.slI.value = state.iDeg.toFixed(1);
        el.valI.textContent = `${state.iDeg.toFixed(1)}°`;
        updateKinematicsAndRays();
      }
      renderer.render(scene, camera);
    }
    requestAnimationFrame(animate);
  </script>
</body>
</html>
"""


def main():
    bundle = json.loads(BUNDLE_PATH.read_text())
    if TOPOPT_BUNDLE_PATH.exists():
        topopt = json.loads(TOPOPT_BUNDLE_PATH.read_text())
        merged = 0
        for p in bundle["parts"]:
            if p["id"] in topopt:
                t = topopt[p["id"]]
                p["mesh_topopt"] = t["mesh"]
                p["volume_topopt_cm3"] = t["volume_cm3"]
                p["saved_pct"] = t["saved_pct"]
                merged += 1
        print(f"Merged {merged} SIMP topology-optimized meshes from {TOPOPT_BUNDLE_PATH.name}")
    bundle_text = json.dumps(bundle, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__CAD_JSON__", bundle_text)
    OUT_HTML.write_text(html)
    print(f"Generated interactive Three.js 3D CAD viewer: {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
