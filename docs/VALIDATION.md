# Validation scope

## Current repository checks

Run `python3 scripts/verify_repository.py`. The standard-library check verifies:

- Exactly 75 STL designs and 75 matching individual STEP files.
- The actual fabrication bytes against retained export hashes and sizes.
- A01–A75 coverage, twelve phases, 214 planned pieces and 179 fixed placements.
- Agreement between the assembly sequence and the assembly-order CSV.
- Local Markdown/HTML image and file links.
- Repository hygiene, obvious credential patterns and the GitHub single-file size ceiling.

These checks run locally and are configured in GitHub Actions. A workflow file is configuration, not evidence of a remote CI run before the repository is pushed.

The root `manifest.json` is retained from the earlier R2 design package. It is historical and does not describe the additional repository documentation or modified rendering helpers. Each newly packaged ZIP includes `RELEASE-MANIFEST.json` for its actual payload; the corresponding release has SHA-256 checksums. The fabrication checker compares current STL/STEP bytes directly with their retained export records.

## Retained R2 engineering evidence

| Record | What was checked |
|---|---|
| [Assembly export report](../verification/assembly_export_report.json) | Valid exact solids, reopened STL topology and STEP consistency; individual reports are under `verification/per_part/` |
| [Mechanism checks](../verification/mechanism_assembly_checks.json) | Default assembly and nine sampled motion poses, including intended payload/hardware envelopes |
| [Scenery interfaces](../verification/scenery_interface_checks.json) | Nominal bolt passages and selected clearances |
| [Illustrated-guide checks](../verification/illustrated_guide_checks.json) | Actual PDF, 75 individual pages, 150 reference images, quantities and 92 internal links |
| [Document review](../verification/document_review.json) | Rendered-page visual review, including corrected deck and claw assembly notes |
| [Geometry preservation](../verification/geometry_preservation.json) | R2 geometry identity through the illustrated-documentation update |
| [Tooling changes](../verification/tooling_changes.json) | Repository portability changes and their retained original sources |

The geometric checks sample positions; they are not a continuous swept-volume simulation or a test of the real mechanism. Existing images/PDFs retain their reviewed bytes. Portable tooling changes are recorded separately so old rendering hashes are not silently presented as a new generation run.

## Still to be validated physically

The release remains **concept/prototype**. Printing, support removal, exact figure fit, real fastener stacks, alignment, load stiffness, power-loss behavior, optics, thermal performance, firmware, powered motion and endurance remain to be checked. See the [commissioning acceptance checklist](../setup/commissioning-acceptance.txt).

Use actual build evidence to close those items. A successful repository check or ZIP checksum is not fabrication approval or a safety certification.
