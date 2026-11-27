CFC-375 CARBON-FREEZING CHAMBER
Revision R2 - 26 November 2026 - millimeters
Prepared for Mike Parks

REPOSITORY EDITION
This file retains the earlier R2 design overview. Start with README.md for
the v0.2.1 MIT repository, current assembly navigation and publishing steps.
manifest.json is the historical R2 package inventory; RELEASE-MANIFEST.json
inside each new release ZIP records that archive's current payload.

START HERE
ILLUSTRATED ASSEMBLY EDITION: the build plan now has 112 pages, 12 exploded illustrations and one full page for each of the 75 STL designs.
Follow assembly callouts A01-A75; filename prefixes are not assembly order.
The page index and PDF bookmarks jump to each part. setup/assembly-order.csv
maps exact STL filenames to quantities, assembly phases and guide pages.
The R2 CAD, STL and STEP geometry is unchanged by this documentation update.

Read drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf for the complete
illustrated plan. The Dimensioned-Reference PDF contains six reference sheets.
This revision replaces the R1 scenic architecture using inspected film stills
and Lucasfilm set photographs. References and observation limits are in the
guide and references/film_sources.json. Official reference images are linked,
not included as authored project assets.

WHAT CHANGED FOR R2
- 120 mm circular clear pit with a 148 mm outer-diameter dark collar.
- Three concentric bands of narrow radial grille slots: radii 77-99, 105-129,
  and 135-159. Four backing quarters carry raised translucent slot keys.
- Broad circular hood: nominal 320 mm OD, 322 mm decorative beads, 260 mm ID.
  Hanging housings, hose loops, hollow pipe supports and removable static claw.
- Rear illuminated stair rises 90 mm over 120 mm run to a rear balcony.
  The balcony has lit fascia and triple horizontal rails, plus supported legs.
- Amber floor/stair lighting with restrained blue background washes.
- Former square luminous towers, simple gantry and long front stair removed.
The four pipe supports, all dimensions and reduced layout are design choices,
not measured film-set dimensions. The carbonite relief remains an original
simplified sculpture, not an exact portrait or scan.

RELEASE STATUS: CONCEPT / PROTOTYPE
Actual CAD exports and selected assembly clearances have been checked. Physical
printing, slicing, actual toy fit, mechanical stiffness, wiring, LED optics,
firmware and powered operation have not been tested. No controller firmware,
Bambu Studio project or sliced printer job is supplied.

PRINCIPAL DIMENSIONS
Installed envelope: 400 W x 477 D x 440 H mm including feet and scenic claw.
Stage 400 x 360; structural plinth 380 x 340; deck top z210 and underside z202.
Table plane z-8; table-to-stage 218 mm. Rear feet extend toy to y297.
Pit 120 mm ID; tray 84 x 74; nominal tray-corner radial clearance 4.03 mm.
Figure allowance 60 W x 44 D x 112 H mm above tray; nominal 3.75 in = 95.25 mm.
Carbonite block 56 W x 112 H x 16 D mm. Largest distinct part 202.0 mm.
Coordinates use +X right, +Y rear, +Z up. The XY origin is the pit center; z0 is
the underside of the base plate, above its feet. Always import STLs as mm.

AUTOMATED EFFECT
The unchanged rear-guided elevator lowers Han 135 mm onto an open-backed dock,
then lowers 15 mm farther to disengage the pickup. The two-position shuttle
indexes 110 mm, and the elevator raises the upright carbonite tray. Both
payloads remain upright. Only one axis may move at a time. A separate physical
Z-clear switch permits shuttle motion only with the pickup fully disengaged.
The overhead claw is STATIC scenery and does not lift the slab.

The clear pit guard remains part of the operating assembly. The 1.5 mm lid
sheet reaches z349.5; the claw's lowest point z354 leaves 4.5 mm nominal gap.
Remove the claw before lifting the guard lid. Presentation renders remove
the guard to explain the scenery; operate only after guarded commissioning.

PRINT ORDER AND COMPATIBILITY
First print 00_dock_fit_coupon, 00_bearing_fit_coupon, 40_han_figure_tray and the
carbonite block. Measure the actual toy and hardware. Then build the mechanism
before committing to scenery. FDM is the chosen route; PETG for load-bearing
parts and PLA/PETG for scenery are starting choices, not validated profiles.
Use the actual filament/printer setup and inspect supports in your slicer.

The R2 deck quadrants REPLACE the R1 deck. The grille diffuser quarters have
1.2 mm backing plus 6.2 mm keys: 7.4 mm overall. Keys 2.6 mm wide fit slots 3.2 mm
wide with 0.3 mm nominal side clearance; tops are 0.6 mm below the deck.
Print flat backing down, keys up; dry-fit before small adhesive dots. Keep
paint off key/slot interfaces. Do not stack the R2 deck over an R1 deck.
references/R1-to-R2-parts.csv compares actual STL bytes for reuse decisions.
Unchanged mechanical geometry is preserved; revised quantities/placements
are controlled by R2 parts.csv and the guide.

FILES
fabrication/stl/   75 distinct checked STL designs, quantities in parts.csv
cad/step/          Matching exact STEP models
cad/*assembly.step Whole assembly reference, standing-Han position
source/            Editable CadQuery feature model, exports, verification and PDF scripts
drawings/          Illustrated build plan and six dimensioned reference sheets
electronics/       BOM, pin map, wiring diagram and lighting/motion specification
setup/             Print setup, fastener schedule and physical acceptance checklist
previews/          CAD renders, exploded plates, 150 individual part views and animation
references/        Film observations, official URLs and R1-to-R2 STL change map
verification/      Actual exported-file and exact-solid assembly evidence
manifest.json      Package file hashes generated by the packaging helper

LIGHTING AND ELECTRONICS
43 pixels: 24 floor, 7 hood, 6 stair, 4 balcony, 2 blue background. Power budget
retains 48 pixels. Use the supplied UNO R4 Minima / two DRV8825 module plan,
external 12 V supply and separate regulated 5 V branch. The floor cups are
18 x 26 x 10 mm overall, at z192-202. Open standoffs provide approximately 7 mm
LED-face-to-backing mixing distance, depending on the actual strip. Pixel
brightness, uniformity and heat require an optical trial; render glow is
idealized. Wire positions and proposed addresses are in lighting-layout-R2.csv.
Actual support and console wire feedthroughs are already included in R2 CAD.

REQUIRED PHYSICAL FINISHING
Use flush lower hard-stop and yoke-to-nut-adapter screw heads, verify the four
nut-flange fasteners project no more than 2.5 mm below the adapter, and retain
the upper 608 bearing outer race with suitable washers. Match the actual
controls and DC connector to a removable fascia. Cut clear guard sheets to
measured assembled slots. Check scenic screw grips, rear-leg foot recesses,
adhesive retention, wire strain relief and tower/hood stiffness after printing.
Do not assume the lead screw holds when power is lost. Use the manual parking
prop only for a stationary unpowered display and remove it before motion.

ACTUAL DIGITAL CHECKS
75 valid positive single-solid designs; every supplied STL/STEP reopened.
179 placed printed instances: no detected volumetric overlaps in the
tested default assembly. Nine sampled motion poses passed, including the
maximum intended figure and simplified hardware. Focused scenic interface
probes check nominal bolt passage and key clearances separately. These are
discrete geometric checks, not continuous simulation or physical qualification.

REGENERATION
Install source/requirements.txt and run:
  python source/model.py
  python source/verify_mechanism.py
  python source/verify_scenery_interfaces.py
  python source/render_preview.py --samples 64
  python electronics/draw-wiring.py
  python source/render_part_catalog.py
  python source/render_exploded.py
  python source/make_guide.py
Render and visually inspect every PDF page, then finalize/package the revision.
The Python feature definitions are authoritative; parameters.json is the
coordinated dimension record. Editing only JSON does not rebuild every feature.
Preserve the previous revision and actual prototype measurements.
