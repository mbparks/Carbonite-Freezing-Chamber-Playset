#!/usr/bin/env python3
"""Create portable source and STL release ZIPs without publishing anything.

Archives use fixed metadata and sorted paths. Outputs default to ../dist,
outside the checkout; .git and generated build files are never packaged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from verify_repository import ROOT, check_repository, repository_files, sha256

ARCHIVE_DATE = (2026, 11, 26, 0, 0, 0)


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True)+'\n').encode('utf-8')


def zip_entry(archive, name, contents):
    info = zipfile.ZipInfo(name, date_time=ARCHIVE_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = (0o100644 << 16)
    archive.writestr(info, contents, compresslevel=6)


def make_archive(destination, prefix, rows, extra_files):
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=6, allowZip64=True) as archive:
        for rel, path in rows:
            zip_entry(archive, prefix+'/'+rel, path.read_bytes())
        for name, data in sorted(extra_files.items()):
            zip_entry(archive, prefix+'/'+name, data)
    with zipfile.ZipFile(destination) as archive:
        failure = archive.testzip()
        if failure:
            raise RuntimeError('ZIP CRC failure: '+failure)
        manifest_path = prefix+'/RELEASE-MANIFEST.json'
        manifest = json.loads(archive.read(manifest_path))
        expected = {prefix+'/'+row['path']: row for row in manifest['files']}
        if set(archive.namelist()) != set(expected) | {manifest_path}:
            raise RuntimeError('Archive contains missing or unlisted payload files: '+str(destination))
        for name, entry in expected.items():
            contents = archive.read(name)
            if len(contents) != entry['bytes'] or hashlib.sha256(contents).hexdigest() != entry['sha256']:
                raise RuntimeError('Archive differs from its manifest; a source file may have changed during packaging: '+name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, help='Output directory outside the repository; default ../dist.')
    args = parser.parse_args()
    root = args.root.resolve()
    output = (args.output or root.parent/'dist').resolve()
    if output == root or output.is_relative_to(root):
        parser.error('Keep release output outside the repository checkout.')
    report = check_repository(root)
    if report['status'] != 'pass':
        print(json.dumps(report, indent=2))
        return 1
    output.mkdir(parents=True, exist_ok=True)
    version = (root/'VERSION').read_text(encoding='utf-8').strip()
    prefix = 'carbon-freezing-chamber-v'+version
    source_path = output/(prefix+'-github.zip')
    stl_path = output/(prefix+'-stls.zip')
    candidates, _ = repository_files(root)
    # Release manifests describe source payload, not themselves or archives.
    rows = [(p.relative_to(root).as_posix(), p) for p in candidates
            if p.relative_to(root).as_posix() != 'RELEASE-MANIFEST.json']
    files = [{'path': rel, 'bytes': path.stat().st_size, 'sha256': sha256(path)}
             for rel, path in rows]
    manifest = {'schema_version': 1, 'project': 'CFC-375', 'version': version,
                'tag': 'v'+version, 'geometry_revision': 'R2', 'license': 'MIT',
                'status': 'concept', 'file_count': len(files), 'files': files,
                'archive_root': prefix,
                'scope': 'SHA-256 inventory of the source payload. This manifest excludes itself and the release archives.',
                'repository_check': report}
    make_archive(source_path, prefix, rows, {'RELEASE-MANIFEST.json': json_bytes(manifest)})

    parts = json.loads((root/'parts.json').read_text(encoding='utf-8'))
    stl_rows = [(p['stl'], root/p['stl']) for p in parts]
    stl_rows += [(rel, root/rel) for rel in ['LICENSE', 'parts.csv', 'setup/assembly-order.csv']]
    for notice in ['THIRD_PARTY_NOTICES.md', 'NOTICE.md']:
        if (root/notice).exists():
            stl_rows.append((notice, root/notice))
    # Preserve the complete local notice chain in the printable subset.
    for path in sorted((root/'LICENSES').glob('*.txt')):
        stl_rows.append((path.relative_to(root).as_posix(), path))
    for rel in ['references/film_sources.json', 'electronics/sources.csv']:
        if (root/rel).is_file():
            stl_rows.append((rel, root/rel))
    print_setup = root/'setup/print-setup.txt'
    if not print_setup.exists():
        options = sorted((root/'setup').glob('*print*'))
        print_setup = options[0] if options else None
    if print_setup and print_setup.is_file():
        stl_rows.append((print_setup.relative_to(root).as_posix(), print_setup))
    stl_rows.sort(key=lambda x: x[0])
    read_first = f'''CFC-375 / R2 / v{version} / STL-only release

Import STL files as millimeters. This subset contains 75 distinct designs.
Print quantities are in parts.csv; follow A01-A75 in setup/assembly-order.csv.
The main project README and 112-page illustrated guide contain assembly,
hardware, wiring, lighting, access and commissioning instructions. Download
the complete source release before building; this STL-only subset is not a
complete build manual. The design remains an unbuilt concept/prototype.

License: MIT for the project's original contributions; read LICENSE and any
included third-party notice. No action figure or controller firmware is included.
'''.encode('utf-8')
    stl_manifest = {'schema_version': 1, 'project': 'CFC-375', 'version': version,
                    'geometry_revision': 'R2', 'license': 'MIT', 'status': 'concept',
                    'stl_designs': 75, 'units': 'mm',
                    'scope': 'SHA-256 inventory of every payload file; excludes this manifest itself.',
                    'files': [{'path': rel, 'bytes': path.stat().st_size, 'sha256': sha256(path)}
                              for rel, path in stl_rows] +
                             [{'path': 'READ-FIRST.txt', 'bytes': len(read_first),
                               'sha256': hashlib.sha256(read_first).hexdigest()}]}
    make_archive(stl_path, prefix+'-stls', stl_rows,
                 {'RELEASE-MANIFEST.json': json_bytes(stl_manifest), 'READ-FIRST.txt': read_first})
    manifest_path = output/(prefix+'-manifest.json')
    manifest_path.write_bytes(json_bytes(manifest))
    sums = [(sha256(p), p.name) for p in [source_path, stl_path, manifest_path]]
    (output/'SHA256SUMS').write_text(''.join(h+'  '+name+'\n' for h, name in sums), encoding='utf-8')
    result = {'status': 'pass', 'version': version, 'geometry_revision': 'R2',
              'release_status': 'concept', 'source_files': len(files),
              'outputs': [{'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha256(p)}
                          for p in [source_path, stl_path, manifest_path, output/'SHA256SUMS']]}
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
