# Development and regeneration

The released STL/STEP files can be printed or opened without installing this toolchain. Use the source when changing dimensions, inspecting a feature, or regenerating the illustrations.

## Reference environment

The existing R2 outputs were generated with Python 3.12, CadQuery 2.7.0, ezdxf 1.4.5 and Blender 4.3.2. Direct Python-package versions from the working environment are recorded in [constraints.txt](../constraints.txt). They are not a full transitive lockfile. A fresh installation on every operating system has not been tested.

Install optional Python dependencies in an isolated environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` in Command Prompt. Install Blender separately for raster previews and make its executable available on `PATH`. The part-catalog and exploded-view renderers also accept `BLENDER_EXECUTABLE` as a path to the executable; the main preview renderer uses `PATH`. Fonts are selected from available fonts with fallbacks. The reference fonts and their notices are described in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

For the optional detailed PDF checker, install `requirements-pdf-checks.txt`. This adds PyMuPDF under its own license. Poppler's `pdftoppm` is a separate executable for rendered-page review.

## Lightweight checks

```bash
python scripts/verify_repository.py
```

This check is suitable for an extracted ZIP or Git checkout. It checks released file identities, inventory, quantities, assembly mapping, documentation links and repository hygiene. It does not regenerate geometry.

## Authoritative geometry

| Source | Role |
|---|---|
| [model.py](../source/model.py) | Mechanism, chassis/deck integration, part registration and exports |
| [scenery_source.py](../source/scenery_source.py) | Hood, piers, rear stairs, walkway and scenic details |
| [parameters.json](../source/parameters.json) | Coordinated dimension record; not every feature is driven by this JSON |
| [assembly_sequence.json](../source/assembly_sequence.json) | A01–A75 assembly notes and phases |
| [parts.json](../parts.json) | Generated quantities, local/world bounds and placements |

Coordinates are millimeters: +X right, +Y rear, +Z up. The XY origin is the pit center; z0 is the underside of the base. Preserve interface relationships when editing: the docking rim, pickup recess/pins, clear pit, Z-release position and X index must remain coordinated.

Work on a branch or a copy: regeneration overwrites generated outputs. From the repository root:

```bash
python source/model.py
python source/verify_mechanism.py
python source/verify_scenery_interfaces.py
```

The model generator produces the individual STL/STEP files and assembly reference. Export reports and sampled interference checks do not establish physical print fit, stiffness or motor performance. A meaningful geometry change needs a new design revision and updated assembly/documentation evidence.

## Artwork and guide

After CAD exports are consistent:

```bash
python source/render_preview.py --samples 64
python source/render_part_catalog.py
python source/render_exploded.py
python electronics/draw-wiring.py
python source/make_guide.py
python source/verify_illustrated_guide.py
```

The main preview renderer needs Blender; the guide requires the generated part and exploded-view metadata. Review every rendered guide page with Poppler or another PDF renderer before updating the release record. For example:

```bash
mkdir -p build/pdf-review
pdftoppm -r 110 -png drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf build/pdf-review/guide
```

The guide includes a 112-page reference edition in this release. Changes to wording or geometry can change pagination; regenerate the index and validate its actual destinations rather than editing page numbers by hand.

## Evidence and portable-tooling changes

The artwork in this repository is the reviewed R2 artwork. A small number of rendering scripts were subsequently made portable for repository use; their exact prior source is retained in [verification/tooling_baseline/](../verification/tooling_baseline/), and the changes are recorded in [tooling_changes.json](../verification/tooling_changes.json). Older rendering reports describe the generator that produced the existing artwork. They are not claims that the new tool wrappers generated those same bytes.

CAD model sources, all 75 STL and 75 STEP exports, released illustrations and PDFs are preserved by this packaging step. [VALIDATION.md](VALIDATION.md) explains which checks are current and which are retained design evidence. Existing per-part export hashes remain the source of truth for the unchanged fabrication files.

The original `source/finalize_release.py` consolidates a design release only after current geometric and document reviews exist. It is not a substitute for those reviews. Repository ZIPs use the separate `scripts/package_release.py` flow below. A new CAD revision requires updating the R2-specific checks and records intentionally.

## Build release files

```bash
python scripts/package_release.py --output ../dist
```

This produces a source/repository ZIP, an STL-only ZIP, manifests and SHA-256 checksums. It does not contact GitHub. Keep release ZIPs outside the checkout; publish them as release assets when ready. See [PUBLISHING.md](PUBLISHING.md).
