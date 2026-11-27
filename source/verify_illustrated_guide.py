#!/usr/bin/env python3
"""Check the actual illustrated PDF, source identities and part-page coverage.

This verifies document consistency, not physical assembly or printer settings.
Final page rendering and human visual inspection are recorded separately.
"""
from pathlib import Path
import hashlib
import json

import fitz
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads((ROOT/p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    manifest = read('verification/illustrated_guide_pages.json')
    sequence = read('source/assembly_sequence.json')
    parts = {p['name']: p for p in read('parts.json')}
    views = read('previews/catalog/catalog_views.json')
    exploded = read('verification/exploded_view_coverage.json')
    pdf = ROOT/manifest['pdf']
    assert sha(pdf) == manifest['pdf_sha256']
    for p, h in manifest['source_sha256'].items():
        assert sha(ROOT/p) == h, 'Changed document input: '+p
    doc = fitz.open(pdf)
    reader = PdfReader(pdf)
    assert len(doc) == manifest['page_count'] == len(reader.pages)
    assert manifest['stl_designs'] == len(parts) == 75
    assert [p['callout'] for p in sequence['parts']] == [f'A{i:02d}' for i in range(1, 76)]
    rows = manifest['part_pages']
    assert len(rows) == 75
    assert {r['stl'] for r in rows} == {Path(p['stl']).name for p in parts.values()}
    pages = []
    for item, row in zip(sequence['parts'], rows):
        p = parts[item['name']]
        assert row['assembly_id'] == item['callout']
        assert row['stl_sha256'] == sha(ROOT/p['stl'])
        assert row['print_qty'] == p['qty']
        assert row['cad_placements'] == len(p.get('placements', []))
        text = doc[row['guide_page']-1].get_text()
        assert item['callout'] in text
        assert row['stl'] in text, 'Wrong filename on page '+str(row['guide_page'])
        image_count = len(reader.pages[row['guide_page']-1].images)
        assert image_count == 2, (row['stl'], image_count)
        pages.append({'callout': item['callout'], 'stl': row['stl'],
                      'page': row['guide_page'], 'images': image_count, 'status': 'pass'})
    checked_images = 0
    for item in views['parts']:
        assert sha(ROOT/item['stl']) == item['stl_sha256']
        for view in item['views'].values():
            assert sha(ROOT/view['path']) == view['image_sha256']
            checked_images += 1
    assert checked_images == 150
    assert exploded['status'] == 'pass'
    assert exploded['detail_unique_designs'] == 75
    assert exploded['overall_placed_instance_count'] == 179
    outside = []
    # Explicit /Dest arrays are authoritative. Some MuPDF builds expose /Fit
    # destinations as LINK_NAMED with a string page number, not LINK_GOTO.
    # Resolve PDF page references directly instead of dropping valid links.
    page_ids = {page.indirect_reference.idnum: i for i, page in enumerate(reader.pages)}
    actual_links = []
    for number, page in enumerate(doc, 1):
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    x0, y0, x1, y1 = span['bbox']
                    if x0 < -.5 or y0 < -.5 or x1 > page.rect.width+.5 or y1 > page.rect.height+.5:
                        outside.append({'page': number, 'text': span['text'], 'box': list(span['bbox'])})
        for ref in reader.pages[number-1].get('/Annots', []):
            annotation = ref.get_object()
            if annotation.get('/Subtype') != '/Link' or '/Dest' not in annotation:
                continue
            destination = annotation['/Dest']
            target = page_ids[destination[0].idnum]
            assert 0 <= target < len(doc)
            actual_links.append({'from': number-1, 'to': target,
                                 'rect': [float(x) for x in annotation['/Rect']]})
    assert not outside, outside
    expected_links = manifest['internal_links']
    assert len(actual_links) == len(expected_links) == 92
    for actual, expected in zip(actual_links, expected_links):
        assert actual['from'] == expected['from'] and actual['to'] == expected['to']
        assert all(abs(x-y) < .001 for x, y in zip(actual['rect'], expected['rect']))
    report = {'status': 'pass', 'revision': 'R2', 'edition': 'Illustrated assembly',
              'pdf': manifest['pdf'], 'pdf_sha256': sha(pdf), 'page_count': len(doc),
              'part_page_count': len(pages), 'part_pages': pages,
              'individual_image_hashes_checked': checked_images,
              'exploded_unique_designs': 75, 'overview_fixed_instances': 179,
              'planned_print_quantity': sum(p['qty'] for p in parts.values()),
              'valid_internal_links': len(actual_links), 'text_outside_page': outside,
              'scope': 'Actual PDF coverage, two images per STL page, filename/page mapping, '
                       'quantity consistency, source/image identities, internal links and text bounds. '
                       'No physical build, slice or powered test performed.',
              'visual_review': 'See document_review.json for final rendered-page inspection.'}
    (ROOT/'verification/illustrated_guide_checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'part_pages'}, indent=2))


if __name__ == '__main__':
    main()
