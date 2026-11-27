# Contributing

Contributions to CFC-375 are welcome: measured print-fit reports, documentation corrections, improved light diffusion, control firmware, and mechanically compatible refinements.

## Start with the relevant evidence

Read the [assembly guide](docs/ASSEMBLY.md), the [part catalog](docs/PARTS.md), and the [validation scope](docs/VALIDATION.md). For a print-fit issue, include the A-number, exact STL filename, printer/nozzle/material, orientation, slicer settings, and measurements of both mating parts. A photograph with a ruler is useful; a dimensioned measurement is better for a critical interface.

## Work on the source

1. Create a branch for the change.
2. Edit the feature definitions in `source/model.py` or `source/scenery_source.py` when changing geometry. The parameter JSON is a coordinated dimension record; it is not a complete standalone configurator.
3. Regenerate the affected outputs and run the relevant exact-geometry/interface checks from [DEVELOPMENT.md](docs/DEVELOPMENT.md).
4. Update quantities, assembly notes, diagrams and dimensions together if the design changes.
5. Run `python3 scripts/verify_repository.py` and inspect the actual rendered drawings.

Keep a proposed geometry revision separate from an R2-compatible documentation/tooling change. Record which physical tests were actually run. Do not describe a digital collision check as a successful physical build.

## Pull requests

Explain the concrete problem, the change and resulting behavior, and the checks performed. Identify any new hardware assumption or interface change. Retain the MIT license and applicable third-party notices; contribute original material or material you are authorized to include.

Do not commit printer caches, generated release ZIPs, environment folders, passwords, personal machine paths or private access links. Release packages are built outside the checkout.

Firmware contributions should implement the documented one-axis-at-a-time sequence, independent X permission at Z-clear, deliberate homing and latched fault recovery. Include a commissioning procedure and distinguish bench simulation from hardware testing.
