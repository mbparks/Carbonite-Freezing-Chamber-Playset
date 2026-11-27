# Third-party notices

## Project license

The root [MIT License](LICENSE) covers the project's original contributions, including the source, designed CAD geometry and exports, authored documentation, diagrams and rendered illustrations. Preserve the copyright and permission notice when redistributing those contributions.

## Star Wars references

This independent fan project depicts a chamber inspired by *The Empire Strikes Back*. Star Wars, Han Solo, related characters, names and marks belong to their respective owners. No Lucasfilm or Disney endorsement is claimed. The project's MIT license does not grant rights to those third-party properties.

Official film/set photographs and hardware documentation are cited in [the reference register](references/film_sources.json), [electrical sources](electronics/sources.csv), and the build guide. Film photographs are not included in the repository. Linked materials keep their own terms; the project does not relicense them.

## External software

CadQuery/OCP, ezdxf, NumPy, ReportLab, Pillow, pypdf, optional PyMuPDF, Blender and Poppler are external tools or dependencies. Their package code and binaries are not bundled here. Installations retain their respective licenses; the root MIT file does not replace them.

The optional detailed PDF checker imports PyMuPDF, which the reference environment identifies as AGPL-3.0 or commercially licensed. It is declared separately in `requirements-pdf-checks.txt`. The default repository/CI checks use only Python's standard library.

`source/cad_bundle.py` is project tooling carried forward from the author's build-part workflow. It imports external CAD libraries; it does not contain a vendored copy of CadQuery, OCP or ezdxf.

## Fonts in existing artwork

The supplied build/dimension PDFs embed Liberation Sans subsets. The supplied wiring PDF embeds Open Sans subsets. Raster labels were rendered using DejaVu Sans. Font notices are retained separately:

- [Liberation Fonts: SIL Open Font License 1.1](LICENSES/Liberation-Fonts-OFL-1.1.txt).
- [Open Sans: Apache License 2.0](LICENSES/Open-Sans-Apache-2.0.txt).
- [DejaVu Fonts notice](LICENSES/DejaVu-Fonts.txt).

These are notices for the font versions used to produce the included outputs. No standalone font files are distributed. The original document text and diagrams use the project's MIT license; embedded font software keeps its own terms. Portable rendering may select another installed font; retain its applicable notices if distributing new embedded font subsets.

## License reference

The standard MIT text follows the [Open Source Initiative's MIT License](https://opensource.org/license/mit). Project notices do not add restrictions to that text or remove third-party terms.
