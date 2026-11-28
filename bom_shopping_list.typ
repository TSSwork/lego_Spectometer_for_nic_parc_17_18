#set document(
  title: "PH 3039 LEGO Mini-Spectrometer — Parts & Shopping List (BOM)",
  author: "PH 3039 Lab Project",
)

#set page(
  paper: "a4",
  margin: (x: 14mm, y: 12mm),
  numbering: "1 / 1",
  footer: context [
    #set text(size: 8pt, fill: luma(110))
    PH 3039 · Modular LEGO Mini-Spectrometer (Experiments 17 & 18)
    #h(1fr)
    Page #counter(page).display("1 / 1", both: true)
  ],
)

#set text(font: ("Liberation Sans", "DejaVu Sans"), size: 8.8pt, fill: rgb("#1e293b"))
#set par(leading: 0.55em)

// Helper styling
#let accent = rgb("#1d4ed8")
#let accent-soft = rgb("#eff6ff")
#let warn-bg = rgb("#fffbeb")
#let warn-border = rgb("#d97706")
#let border-col = rgb("#cbd5e1")
#let header-bg = rgb("#f1f5f9")

#let section-heading(title) = {
  v(8pt)
  block(
    width: 100%,
    inset: (bottom: 4pt),
    stroke: (bottom: 1.2pt + accent),
    text(size: 12pt, weight: "bold", fill: accent, title),
  )
  v(4pt)
}

#let bom-table(columns-spec, headers, ..rows) = {
  set text(size: 8.2pt)
  table(
    columns: columns-spec,
    inset: (x: 5pt, y: 3.8pt),
    stroke: 0.5pt + border-col,
    fill: (_, y) => if y == 0 { header-bg } else if calc.odd(y) { white } else { rgb("#f8fafc") },
    align: (x, _) => if x == 1 { center } else { left },
    table.header(..headers.map(h => text(weight: "bold", fill: rgb("#0f172a"), h))),
    ..rows
  )
}

// ==================== TITLE BANNER ====================
#block(
  width: 100%,
  fill: accent-soft,
  stroke: (left: 3.5pt + accent),
  radius: 4pt,
  inset: 11pt,
)[
  #text(size: 8.5pt, weight: "bold", fill: accent)[PH 3039 · EXPERIMENTS 17 & 18 · BILL OF MATERIALS]
  #v(2pt)
  #text(size: 16pt, weight: "bold", fill: rgb("#0f172a"))[Modular LEGO Mini-Spectrometer — Parts & Shopping List]
  #v(3pt)
  #text(size: 9pt, fill: rgb("#475569"))[
    Exact quantities, local Sri Lankan suppliers (*Tronic.lk*, *Duino.lk*, hardware/bookshop), fastener lengths matched to the 12-part `build123d` CAD (`cad/stl/`), and critical buying notes. Target electronics + hardware budget: *under Rs. 5,000 LKR*.
  ]
]

// ==================== 1. TRONIC.LK ORDER ====================
#section-heading("1. Order from Tronic.lk (Core Optics, Motion & Bearings)")

#bom-table(
  (2.4fr, 0.55fr, 1.35fr, 2.3fr),
  ("Component / Exact Part", "Qty", "Where / SKU", "Role & Important Buying Note"),
  [*28BYJ-48* 5V Stepper Motor + ULN2003 Driver], [*1*], [Tronic.lk (`~Rs. 480`)], [Drives 48T prism table via 3:1 gear (`0.029°`/half-step). Includes built-in JST-XH 5P plug.],
  [*AS5600* 12-bit Magnetic Encoder Module + Ø6×2.5 mm Diametric Magnet], [*2*], [Tronic.lk], [\#1 measures prism angle (I2C); \#2 measures manual arm (Analog OUT). *Power BOTH at 3.3V!*],
  [*608ZZ* Deep Groove Ball Bearing (`8×22×7 mm`)], [*2*], [Tronic.lk], [Stacked vertically inside the `15 mm` center collar (`14 mm` steel span) to eliminate prism wobble.],
  [*KY-008* 650 nm 5 mW Red Laser Module], [*1*], [Tronic.lk], [Fixed collimated light source; twist brass lens cap to focus spot cleanly.],
  [*LM358* *Bare DIP-8 IC* (NOT the blue module!)], [*1*], [Tronic.lk (DIP-8 IC)], [Dual op-amp gives *both* DC photodiode channels (`BPW34 #1 & #2`). *Do not buy MD0642 blue module!*],
  [*LM2596S* DC-DC Adjustable Buck Converter], [*1*], [Tronic.lk (`MD0042` / `MD0942`)], [Steps 2× 18650 (`7.4–8.4V`) down to `5.0V` *exclusively* for ULN2003 stepper power.],
  [*BC547* or *2N2222* NPN Transistor], [*2*], [Tronic.lk], [Switches KY-008 laser ON/OFF via Arduino `D6` for ambient-light cancellation (1 spare).],
  [*5V Buzzer* (Active or Passive)], [*1*], [Tronic.lk], [Connects to Arduino `D7` to beep on Exp 17 beam peak lock & Exp 18 sweep completion.],
  [Assorted *Resistors* (¼W): `1 kΩ`, `100 kΩ`, `220 kΩ`], [*5 ea*], [Tronic.lk / local], [`1 kΩ` laser transistor base; `100 kΩ` / `220 kΩ` photodiode amplifier gain resistors.],
  [*Capacitors*: `0.1 µF` ceramic + `470 µF` 16V electrolytic], [*2 + 1*], [Tronic.lk / local], [`0.1 µF` decouples LM358/AS5600; `470 µF` smooths stepper current spikes on 5V rail.],
  [Mini *SPST Toggle / Slide Switch*], [*1*], [Tronic.lk / local], [Master power switch on the 2× 18650 battery pack lead.],
)

// ==================== 2. DUINO.LK ORDER ====================
#section-heading("2. Order from Duino.lk (Photodiodes, JST Connectors, M3 Screws & Batteries)")

#bom-table(
  (2.4fr, 0.55fr, 1.35fr, 2.3fr),
  ("Component / Exact Part", "Qty", "Where / SKU", "Role & Important Buying Note"),
  [*BPW34* DIP-2 Silicon Photodiode], [*3*], [Duino.lk (`bpw34-dip-2`)], [2 needed (Arm slit + Sensor R diffuser box) + 1 spare. *Do NOT substitute a 5V solar panel.*],
  [*JST-XH 2-Pin* (2.54 mm) Wire + Male Header Set], [*4 sets*], [Duino.lk (`15 cm` 28AWG)], [Plug-and-play keyed connectors for: Laser, `BPW34 #1`, `BPW34 #2`, and Battery input.],
  [*JST-XH 4-Pin* (2.54 mm) Wire + Male Header Set], [*2 sets*], [Duino.lk (`15 cm` 28AWG)], [Plug-and-play connectors for `AS5600 #1` (4 wires) and `AS5600 #2` (3 wires).],
  [*DuPont Jumper Wires* (Female–Female & Male–Male, 20 cm)], [*1 strip ea*], [Duino.lk], [Female ends plug straight onto downward AS5600 male header pins underneath the cradles.],
  [*18650 3.7V* Rechargeable Li-Ion Battery], [*2*], [Duino.lk], [Fits lab's 2-cell casing (`7.4–8.4V` series) to power LM2596 buck → ULN2003 stepper.],
  [*M3 × 10 mm* Screws + M3 Hex Nuts], [*15 sets*], [Duino.lk (`ACS4061` / `CNC4789`)], [Mounts: AS5600 cradles (4), Laser block (3), Sensor R box (2), Arm slit head (2) + 4 spare.],
  [*M3 × 25 mm* Screws + M3 Hex Nuts], [*4 sets*], [Duino.lk (`ACS4061` / `CNC4789`)], [Clamps `28BYJ-48` top metal ears through baseplate into `11_stepper_under_cradle` (2 + 2 spare).],
  [*M3 × 30 mm* Screws + M3 Hex Nuts], [*6 sets*], [Duino.lk (`ACS4061` / `CNC4789`)], [Bolts the 4× `25 mm` tall corner feet (`10_base_foot`) to the `4 mm` baseplate (4 + 2 spare).],
)

// ==================== 3. LAB / HOME / BOOKSHOP ====================
#section-heading("3. Lab Equipment, Home & Local Bookshop Items (Zero / Low Cost)")

#bom-table(
  (2.2fr, 0.55fr, 1.35fr, 2.5fr),
  ("Item", "Qty", "Source", "Purpose in Assembly"),
  [*Arduino Uno R3* + USB-B Cable], [1], [Lab (already have)], [Streams Serial data to PC (Python Qt / Rust GPUI) & supplies quiet USB `5V` / `3.3V` to sensors.],
  [*400-pt Breadboard* + *2× 18650 Battery Casing*], [1 + 1], [Lab (already have)], [Holds `LM358`, resistors, buzzer, JST-XH sockets; casing holds the two 18650 cells.],
  [*40 mm Equilateral Glass Prism* (`A = 60°`)], [1], [Lab (already have)], [Drops straight into the triangular alignment pocket on `02_prism_table_gear`.],
  [*PLA 1.75 mm Filament* (`~136 g` required)], [~136 g], [Local 3D shop (`~Rs. 4,000/kg`)], [Prints all 16 pieces at `15%` infill (`0.2 mm` layer). *Tip: split one 1 kg spool across 3–4 lab groups.*],
  [*White PTFE Teflon Tape*], [1 roll], [Already at home], [Wrap 2–3 tight turns around the Ø28 mm gray collar for buttery-smooth manual arm rotation.],
  [*Plain White A4 Paper* + *Clear Sellotape*], [Scrap], [Bookshop / Home], [1 layer over Sensor R's `18 mm` slot (matte diffuser) + `1.5 mm` pinhole zeroing card on laser.],
  [*Clear Glossy Plastic File Cover* (optional)], [1], [Bookshop (`~Rs. 40`)], [Cut a `Ø28 / Ø38 mm` flat slip washer under the green arm (plus tiny smudge of Vaseline/wax).],
  [*Black Electrical Tape* + *Superglue* + *400-grit Sandpaper*], [1 ea], [Hardware shop], [Light-seals outside of Sensor R box; glues Ø6 mm magnets into shaft cups; smooths collar.],
)

// ==================== 4. CRITICAL BUYING & WIRING WARNINGS ====================
#v(6pt)
#block(
  width: 100%,
  fill: warn-bg,
  stroke: (left: 3.5pt + warn-border, rest: 0.5pt + rgb("#fde68a")),
  radius: 4pt,
  inset: 9pt,
)[
  #text(size: 9.5pt, weight: "bold", fill: rgb("#92400e"))[Critical Buying & Electrical Checklist (Avoid These 4 Common Mistakes)]
  #v(3pt)
  #set text(size: 8.6pt, fill: rgb("#451a03"))
  + *Do NOT buy the blue LM358 amplifier module (`MD0642`):* It is single-channel and AC-coupled (blocks steady DC light). Buy a single *bare `LM358` DIP-8 IC* (~Rs. 40–60) so one chip amplifies both photodiodes cleanly.
  + *Power both `AS5600` modules at `3.3V`, NOT `5V`:* Standard white `23×23 mm` `AS5600` modules ship with `R1` bridged for `3.3V`. Connect both `VCC` pins to the Arduino Uno's `3.3V` pin.
  + *Never connect `7.4–8.4V` (2× 18650) straight to `ULN2003` or tie Buck `+5V` to Arduino `+5V`:* Tune the `LM2596` output to `5.0V` with a multimeter first, feed only `ULN2003`, and tie *only `GND`* to Arduino `GND` (Arduino runs on quiet USB power).
  + *Do NOT use rubber, masking tape, or a 5V multi-cell solar panel:* Use *white PTFE Teflon tape* on the arm collar and *1× `BPW34` + white A4 paper diffuser* for Sensor R.
]

// ==================== 5. FASTENER & BUDGET SUMMARY ====================
#section-heading("4. Quick Estimated Budget Summary (LKR — Verify Current Store Prices)")

#bom-table(
  (2.8fr, 1.4fr, 2.2fr),
  ("Category", "Estimated Cost (LKR)", "Notes"),
  [Tronic.lk electronics + 2× `608ZZ` bearings + `28BYJ-48`], [~Rs. 2,300 – 3,000], [`28BYJ-48` (480) + 2× `AS5600` + 2× `608ZZ` + `KY-008` + `LM358` + `LM2596` + buzzer/passives],
  [Duino.lk photodiodes + JST-XH + M3 bolts + 2× `18650`], [~Rs. 1,400 – 1,900], [3× `BPW34` + 6× `JST-XH` sets + M3 screws/nuts (`10/25/30 mm`) + 2× `18650` cells],
  [Hardware / Bookshop consumables], [~Rs. 100 – 250], [Teflon tape already at home; sandpaper + black tape + file cover],
  [*Total Hardware & Electronics (excl. PLA spool)*], [*~Rs. 3,800 – 5,150*], [Right around the Rs. 5,000 ceiling (drop 18650s if using a spare 5V phone charger → saves ~Rs. 800!)],
  [3D Printing PLA (`~136 g` used of `1 kg` spool)], [~Rs. 545 effective], [Full 1 kg generic PLA spool is ~Rs. 4,000; 1 spool prints *7 complete spectrometers*.],
)
