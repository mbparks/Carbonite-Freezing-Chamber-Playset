# CFC-375 · Carbon-Freezing Chamber

A printable, motor-ready carbon-freezing chamber playset for **3.75-inch action figures**, inspired by *The Empire Strikes Back*. Designed for a concealed elevator to lower a standing figure, exchange trays below the floor, and raise an upright carbonite block through the same opening.

**By Michael B. Parks · [MIT license](LICENSE) · Repository version 0.2.1 · Geometry revision R2 · Prototype**

[![Assembled CFC-375 chamber](previews/chamber_carbonite.png)](docs/GALLERY.md)

## Start here

| I want to… | Open |
|---|---|
| Build the chamber | [112-page illustrated build plan](drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf) |
| See the assembly sequence on GitHub | [Assembly guide](docs/ASSEMBLY.md) |
| Choose and download a part | [All 75 parts in assembly order](docs/PARTS.md) |
| Inspect the exploded assembly | [Illustration gallery](docs/GALLERY.md) |
| Check dimensions | [Six dimensioned reference sheets](drawings/Carbon-Freezing-Chamber-Dimensioned-Reference-R2.pdf) |
| Buy the mechanical and electrical hardware | [Fastener schedule](setup/hardware-fastener-schedule.csv) · [Electronics BOM](electronics/electronics-bom.csv) |
| Edit or regenerate the design | [Development instructions](docs/DEVELOPMENT.md) |
| Put this folder on GitHub | [Publishing instructions](docs/PUBLISHING.md) |

Download the build-plan PDF for its clickable index and bookmarks. GitHub's own PDF preview currently ignores links inside PDFs; see its [non-code file documentation](https://docs.github.com/en/repositories/working-with-files/using-files/working-with-non-code-files).

## What is included

| Item | Supplied |
|---|---|
| Printable geometry | **75 STL designs**, with a matching exact STEP file for each |
| Assembly quantities | **214 planned printed pieces**, including fit coupons and adjustable/optional fittings |
| CAD assembly | **179 fixed printed placements**, plus simplified purchased-hardware references |
| Build documentation | **112 pages**, **12 exploded illustrations**, and one full page per STL |
| Individual illustrations | **150 views**: an oblique view and a useful secondary view of every part |
| Editable model | CadQuery feature source, parameters, assembly placements and regeneration scripts |
| Electronics | Mounting space, BOM, wiring overview, pin map, 43-pixel lighting layout and motion contract |
| Verification | STL/STEP export evidence, sampled motion checks, interface checks and document coverage records |

The 35 planned pieces without fixed CAD placements are fit coupons, a removable parking prop, and fittings positioned around the actual switches and wiring. Use the planned quantity and assembly note on each part page; a zero in the CAD-placement column does not mean a fitting should be omitted.

## Design at a glance

| Dimension or feature | R2 design |
|---|---|
| Installed printed envelope | **400 W × 477 D × 440 H mm**, including rear support feet |
| Stage | 400 × 360 mm clipped octagon |
| Pit | 120 mm clear circular opening; 148 mm outer collar |
| Machinery hood | 320 mm nominal outside diameter |
| Visible lift travel | 135 mm |
| Pickup release movement | 15 mm below the dock |
| Hidden shuttle index | 110 mm |
| Intended standing-payload envelope | Up to 60 W × 44 D × 112 H mm above its tray; check the actual figure |
| Supplied carbonite block | 56 W × 112 H × 16 D mm, stylized original relief |
| Lighting | 24 floor + 7 hood + 6 stair + 4 balcony + 2 background pixels |

The circular pit, radial illuminated grilles, broad machinery hood and raised rear walkway were developed from official film and set photographs. The dimensions, print seams and concealed mechanism are model-design choices. The [reference register](references/film_sources.json) distinguishes observed styling from those choices. Film photographs are linked as references and are not bundled.

## How the exchange works

1. Display the standing figure on the lift while the carbonite tray rests in the second dock.
2. Lower the figure 135 mm into its dock.
3. Lower the pickup another 15 mm so its locating pins and pad clear both trays.
4. Move the horizontal shuttle 110 mm to align the carbonite tray.
5. Raise the pickup, collect that tray, and reveal the upright carbonite block.

[![Cutaway of the hidden tray exchange](previews/freezing_sequence.gif)](docs/ASSEMBLY.md)

The animation removes the deck and guard to explain the mechanism; its timing is compressed. The overhead claw is static scenery. **Controller firmware is not included.** The mechanical and electrical plan defines the future control sequence and interlocks; powered operation remains a commissioning task.

## First prints

Start with [A01: docking coupon](fabrication/stl/00_dock_fit_coupon.stl), [A02: Han tray](fabrication/stl/40_han_figure_tray.stl) and [A03: bearing coupon](fabrication/stl/00_bearing_fit_coupon.stl). Confirm those fits with the real rods, bearings and figure before making the large scenery parts.

- Import STL coordinates as **millimeters**, at **100% scale**.
- Follow **A01–A75** in the illustrated guide. Numeric filename prefixes are retained design identifiers, not the assembly order.
- Read the per-part material and orientation notes. Mechanical parts start from PETG; scenery may use PLA or PETG; diffusers use translucent filament.
- Use the [print setup](setup/print-setup.txt) as a starting point and inspect the actual slicer supports and clearances.
- The longest individual source bounding-box dimension is 202 mm. Brims, supports and the selected print orientation still need to fit the actual build plate.

No sliced printer job, G-code or configured Bambu Studio project is included.

## Assembly views

[![Complete exploded printed assembly](previews/exploded/00_overall.png)](docs/GALLERY.md)

The [assembly guide](docs/ASSEMBLY.md) follows twelve phases, from fit coupons through the chassis, lift, shuttle, wiring, illuminated deck, rear walkway, hood and guard. Two access steps are explicit: temporarily remove the upper Z hardware when lowering the deck over the bare rods/posts, and capture the static claw stem laterally between the two bridge halves.

## Repository layout

| Path | Purpose |
|---|---|
| [fabrication/stl/](fabrication/stl/) | Primary files to open in a slicer |
| [cad/step/](cad/step/) | Exact individual STEP models |
| [cad/CFC_375_R2_assembly.step](cad/CFC_375_R2_assembly.step) | Whole-assembly reference |
| [drawings/](drawings/) | Illustrated guide and dimensioned reference PDFs |
| [docs/](docs/) | GitHub-readable assembly, parts, gallery and maintainer documentation |
| [source/](source/) | Parametric model, renderers, guide generators and geometric checks |
| [electronics/](electronics/) | BOM, wiring, pin map, lighting and controller implementation plan |
| [setup/](setup/) | Print settings, fasteners, assembly index and acceptance checklist |
| [previews/](previews/) | CAD renders, animation, exploded plates and part views |
| [verification/](verification/) | Recorded digital checks and provenance |
| [references/](references/) | Film/source register and the R1-to-R2 part comparison |
| [scripts/](scripts/) | Lightweight repository validation and release packaging |

## Check the repository

Python 3.12 is the reference interpreter. The lightweight check uses only the standard library:

```bash
python3 scripts/verify_repository.py
```

It checks the actual STL/STEP hashes against the retained export records, all 75 assembly entries, quantities, local documentation links, and repository file limits. The same check is configured for pushes and pull requests in [GitHub Actions](.github/workflows/checks.yml). It does not rerun CAD, slice a print or operate hardware.

For CAD regeneration, install the optional development dependencies and follow [DEVELOPMENT.md](docs/DEVELOPMENT.md). The released fabrication geometry remains R2; repository version 0.2.1 adds the MIT repository structure and portable tooling.

## Status and contributions

This is an **unbuilt prototype design**. The supplied digital checks cover model/export consistency and sampled positions. Actual print fits, overhead stiffness, the exact figure, optical uniformity, wiring, power-loss behavior, firmware and powered motion still need validation. The [commissioning checklist](setup/commissioning-acceptance.txt) records the physical work to complete.

Build reports, measured fit corrections and reproducible improvements are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md), [validation notes](docs/VALIDATION.md), and the issue templates. Report the assembly ID, STL filename, material, printer setup and measurements when proposing a fit change.

## License and attribution

Copyright © 2026 Michael B. Parks. The project's original source code, CAD/STL/STEP designs, documentation, diagrams and renders are released under the [MIT License](LICENSE).

This is an independent fan project. Star Wars names, characters and related marks belong to their respective owners; the MIT grant does not license those third-party rights or imply endorsement. Dependency and embedded-font notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
