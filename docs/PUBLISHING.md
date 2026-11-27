# Publishing this repository

Suggested repository name: **carbon-freezing-chamber**. The folder is ready for a first commit. The package deliberately omits `.git` history and account credentials.

## Import with Git or GitHub Desktop

Create an **empty** GitHub repository and choose its visibility. Do not initialize it with another README, license or gitignore; those files are already here. Follow GitHub's [local-code import instructions](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github), or use [GitHub Desktop](https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-an-existing-project-to-github-using-github-desktop).

In the extracted `carbon-freezing-chamber-v0.2.1` folder (you may rename it):

```bash
python3 scripts/verify_repository.py
git init -b main
git add .
git commit -m "Release CFC-375 R2 illustrated assembly under MIT"
git remote add origin REMOTE-URL
git push -u origin main
```

Replace `REMOTE-URL` with the URL copied from your new repository. Use your normal Git identity and authentication.

The full guide is about 73 MiB. Use Git or GitHub Desktop for this complete package: GitHub's browser upload limit is 25 MiB per file, while regular Git warns above 50 MiB and blocks files larger than 100 MiB. Every included repository file is below 100 MiB; Git LFS is not required for the supplied snapshot. See [GitHub's current size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

Commit the extracted files, **not the repository ZIP itself**. Release archives belong in GitHub Releases and are excluded from the source checkout.

## Initial release

The supplied repository version is **0.2.1**; the physical design revision is **R2**. After reviewing the first pushed commit:

```bash
git tag -a v0.2.1 -m "CFC-375 R2 illustrated assembly"
git push origin v0.2.1
python3 scripts/package_release.py --output ../dist
```

Create a GitHub release for `v0.2.1`, mark it as a **pre-release** while the physical prototype remains unvalidated, and paste [the prepared release notes](releases/v0.2.1.md). Attach the generated repository ZIP, STL ZIP and checksum/manifest files. The full build-plan PDF can also be attached directly for easy download.

The repository includes a read-only checks workflow. It does not automatically publish a release or run a printer.

## Browsing the design on GitHub

- [PARTS.md](PARTS.md) links every STL and matching STEP file. GitHub can display STL files in its interactive 3D viewer; the individual files here are well below its documented 10 MB preview limit.
- [GALLERY.md](GALLERY.md) shows the exploded plates and reference views directly.
- CSV parts, fastener and lighting tables can be browsed as tables.
- Download the PDF to use its 92 internal navigation links; GitHub's PDF preview does not preserve those links.

These viewer behaviors are described in [GitHub's non-code file documentation](https://docs.github.com/en/repositories/working-with-files/using-files/working-with-non-code-files).
