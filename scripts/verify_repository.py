#!/usr/bin/env python3
"""Validate the released repository using only Python's standard library.

This binds the committed fabrication files to their retained export evidence.
It does not rebuild CAD, slice a print, test the machine, or certify safety.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MAX_GIT_FILE_BYTES = 100 * 1024 * 1024
EXCLUDED_COMPONENTS = {'.git', '__pycache__', '.pytest_cache', '.mypy_cache',
                       '.ruff_cache', '.venv', 'venv', 'node_modules',
                       'build', 'dist', 'tmp', '.idea'}
TEXT_SUFFIXES = {'.py', '.md', '.txt', '.json', '.yml', '.yaml', '.sh', '.toml',
                 '.ini', '.cfg', '.csv', '.svg', '.html', '.xml'}
SECRET_PATTERNS = {
    'GitHub classic token': re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,255}\b'),
    'GitHub fine-grained token': re.compile(r'\bgithub_pat_[A-Za-z0-9_]{60,255}\b'),
    'AWS access key ID': re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b'),
    'private key header': re.compile(r'-----BEGIN(?: [A-Z0-9]+)? PRIVATE KEY-----'),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def excluded(relative: Path) -> bool:
    name = relative.name
    posix = relative.as_posix()
    render_intermediate = (
        posix == 'previews/scene_meshes.json.gz'
        or posix == 'previews/animation_frames' or posix.startswith('previews/animation_frames/')
        or posix == 'previews/catalog/review' or posix.startswith('previews/catalog/review/')
        or (relative.parent.as_posix() in {'previews/catalog', 'previews/exploded'}
            and ('review' in name or name.endswith('_raw.png'))
            and name.endswith(('.png', '.jpg', '.jpeg'))))
    return (any(p in EXCLUDED_COMPONENTS for p in relative.parts)
            or posix == 'RELEASE-MANIFEST.json'
            or name in {'.DS_Store', 'Thumbs.db'}
            or name.endswith(('.pyc', '.pyo', '.zip', '.blend', '.blend1'))
            or name.startswith('.env') and name not in {'.env.example', '.env.sample'}
            or render_intermediate)


def repository_files(root: Path) -> tuple[list[Path], list[str]]:
    """Use Git's candidate file set when present; work from extracted ZIPs too."""
    tracked_excluded: list[str] = []
    if (root/'.git').exists():
        tracked = subprocess.run(['git', 'ls-files', '-z'], cwd=root,
                                 capture_output=True, check=True).stdout
        tracked_names = [Path(s.decode('utf-8')) for s in tracked.split(b'\0') if s]
        tracked_excluded = [p.as_posix() for p in tracked_names if excluded(p)]
        result = subprocess.run(['git', 'ls-files', '--cached', '--others',
                                 '--exclude-standard', '-z'], cwd=root,
                                capture_output=True, check=True).stdout
        candidates = {Path(s.decode('utf-8')) for s in result.split(b'\0') if s}
    else:
        candidates = {p.relative_to(root) for p in root.rglob('*') if p.is_file() or p.is_symlink()}
    files = sorted((root/p for p in candidates if not excluded(p)),
                   key=lambda p: p.relative_to(root).as_posix())
    return files, tracked_excluded


def safe_local(root: Path, value: str) -> Path:
    p = Path(value)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('Expected a repository-relative path: '+value)
    resolved = (root/p).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('Path leaves the repository: '+value)
    return resolved


def markdown_targets(text: str) -> list[str]:
    # Exclude fenced examples, then collect ordinary Markdown and HTML links.
    text = re.sub(r'^\s*(`{3,}|~{3,}).*?^\s*\1\s*$', '', text,
                  flags=re.MULTILINE | re.DOTALL)
    targets = re.findall(r'!?\[[^\]\n]*\]\(([^\n)]+)\)', text)
    targets += re.findall(r'\b(?:src|href)\s*=\s*["\']([^"\']+)["\']', text)
    targets += re.findall(r'^\s*\[[^\]]+\]:\s*(\S+)', text, flags=re.MULTILINE)
    cleaned = []
    for value in targets:
        value = value.strip()
        if value.startswith('<') and '>' in value:
            value = value[1:value.index('>')]
        else:
            value = re.split(r'\s+["\']', value, maxsplit=1)[0]
        cleaned.append(value)
    return cleaned


def check_repository(root: Path = ROOT) -> dict:
    root = root.resolve()
    errors: list[str] = []
    facts: dict = {}
    files, forbidden_tracked = repository_files(root)
    errors += ['Excluded/generated file is tracked: '+p for p in forbidden_tracked]
    required = ['README.md', 'LICENSE', 'VERSION', 'parts.json', 'release.json',
                'source/assembly_sequence.json', 'setup/assembly-order.csv',
                'verification/assembly_export_report.json']
    for path in required:
        if not (root/path).is_file():
            errors.append('Missing required file: '+path)
    if errors:
        return {'status': 'fail', 'errors': errors, 'facts': facts}

    def read(path):
        return json.loads((root/path).read_text(encoding='utf-8'))

    version = (root/'VERSION').read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?', version):
        errors.append('VERSION must contain one semantic version, without a v prefix.')
    release = read('release.json')
    facts.update(version=version, geometry_revision=release.get('revision'),
                 release_status=release.get('status'))
    if release.get('revision') != 'R2':
        errors.append('This repository package expects geometry revision R2.')
    if release.get('status') != 'concept':
        errors.append('R2 must retain concept status until its physical checks are completed.')

    parts = read('parts.json')
    by_name = {p['name']: p for p in parts}
    if len(parts) != 75 or len(by_name) != 75:
        errors.append('Expected 75 distinct printable part designs.')
    for suffix, folder, field in [('stl', 'fabrication/stl', 'stl'), ('step', 'cad/step', 'step')]:
        actual = {p.relative_to(root).as_posix() for p in (root/folder).glob('*.'+suffix)}
        expected = {p[field] for p in parts}
        if actual != expected:
            errors.append(f'{suffix.upper()} inventory differs from parts.json: missing={sorted(expected-actual)}, extra={sorted(actual-expected)}')

    quantity = sum(int(p['qty']) for p in parts)
    placed = sum(len(p.get('placements', [])) for p in parts)
    facts.update(part_designs=len(parts), planned_printed_pieces=quantity, fixed_cad_instances=placed)
    if quantity != 214 or placed != 179:
        errors.append('R2 quantity totals must be 214 planned pieces and 179 fixed CAD placements.')
    sequence = read('source/assembly_sequence.json')
    ordered = sequence['parts']
    if [p['callout'] for p in ordered] != [f'A{i:02d}' for i in range(1, 76)]:
        errors.append('Assembly sequence must contain A01-A75 exactly once, in order.')
    if len(ordered) != 75 or {p['name'] for p in ordered} != set(by_name):
        errors.append('Assembly sequence does not cover exactly the printable inventory.')
    phase_ids = {p['id'] for p in sequence['phases']}
    if len(phase_ids) != 12 or any(p['phase'] not in phase_ids for p in ordered):
        errors.append('Assembly sequence has missing or invalid phase assignments.')

    exports = read('verification/assembly_export_report.json')
    export_rows = {item['path']: item for item in exports['files']}
    export_count = 0
    for part in parts:
        for key in ['stl', 'step']:
            rel = part[key]
            path = safe_local(root, rel)
            evidence = export_rows.get(rel)
            if not evidence:
                errors.append('No retained export evidence for '+rel)
                continue
            if not path.is_file() or sha256(path) != evidence['sha256']:
                errors.append('Fabrication file does not match retained export hash: '+rel)
            elif path.stat().st_size != evidence['bytes']:
                errors.append('Fabrication file size differs from export evidence: '+rel)
            else:
                export_count += 1
    facts['fabrication_hashes_verified'] = export_count
    if export_count != 150:
        errors.append('All 150 STL/STEP files must match their retained export evidence.')

    with (root/'setup/assembly-order.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 75:
        errors.append('Assembly CSV must have 75 data rows.')
    for item, row in zip(ordered, rows):
        part = by_name[item['name']]
        expected = {'assembly_id': item['callout'], 'phase': item['phase'],
                    'stl': Path(part['stl']).name, 'print_qty': str(part['qty']),
                    'cad_placements': str(len(part.get('placements', []))),
                    'stl_sha256': export_rows[part['stl']]['sha256']}
        for key, value in expected.items():
            if row.get(key) != value:
                errors.append(f'Assembly CSV mismatch for {item["callout"]}, column {key}.')
        if not row.get('guide_page', '').isdigit():
            errors.append('Missing guide page for '+item['callout'])

    # A fresh repository manifest is optional; the older fabrication package
    # manifest is historical. Actual fabrication evidence above is controlling.
    facts['historical_manifest_policy'] = 'Older R2 package manifest is not a current repository manifest; validate current STL/STEP files against export reports.'
    license_text = (root/'LICENSE').read_text(encoding='utf-8')
    if not license_text.startswith('MIT License') or 'Permission is hereby granted' not in license_text:
        errors.append('LICENSE must contain the MIT license text.')

    local_links = 0
    large_files = []
    text_files = 0
    for path in files:
        rel = path.relative_to(root)
        if path.is_symlink():
            errors.append('Symlink is not allowed in this portable source package: '+rel.as_posix())
            continue
        size = path.stat().st_size
        if size >= MAX_GIT_FILE_BYTES:
            errors.append('File reaches the 100 MiB Git blob ceiling: '+rel.as_posix())
        elif size >= 50 * 1024 * 1024:
            large_files.append({'path': rel.as_posix(), 'bytes': size})
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {'LICENSE', 'VERSION', '.gitignore', '.gitattributes'}:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            errors.append('Expected UTF-8 text: '+rel.as_posix())
            continue
        text_files += 1
        for kind, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                errors.append('Possible '+kind+' in '+rel.as_posix()+' (value suppressed).')
        if path.suffix.lower() not in {'.md', '.html'}:
            continue
        for target in markdown_targets(text):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            decoded = unquote(parsed.path)
            linked = (root/decoded.lstrip('/')) if decoded.startswith('/') else path.parent/decoded
            if not linked.resolve().is_relative_to(root):
                errors.append('Local documentation link leaves repository: '+rel.as_posix()+' -> '+target)
            elif not linked.exists():
                errors.append('Broken local documentation link: '+rel.as_posix()+' -> '+target)
            elif excluded(linked.resolve().relative_to(root)):
                errors.append('Local documentation link points to an excluded release file: '+rel.as_posix()+' -> '+target)
            else:
                local_links += 1
    facts.update(repository_files=len(files), local_document_links_verified=local_links,
                 text_files_scanned_for_common_credentials=text_files,
                 files_between_50_and_100_MiB=large_files)
    return {'status': 'pass' if not errors else 'fail', 'errors': errors, 'facts': facts,
            'scope': 'Portable repository inventory, retained STL/STEP hashes, assembly mapping, local documentation links, common credential patterns and Git file-size checks. No CAD rebuild, slicer or physical machine test.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--json', type=Path, help='Also write the result to this path (use outside the checkout).')
    args = parser.parse_args()
    try:
        report = check_repository(args.root)
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        report = {'status': 'fail', 'errors': [str(error)], 'facts': {}}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if report['status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
