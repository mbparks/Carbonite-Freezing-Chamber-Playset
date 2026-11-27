#!/usr/bin/env python3
"""Build the R2 illustrated assembly edition from the unchanged fabrication files.

Run after render_part_catalog.py and render_exploded.py.  This is documentation:
it never exports or modifies the CAD, STEP or STL geometry.  The final document
contains the exploded plates, every STL in first-use assembly order, and the
existing technical plan. All page references and bookmarks are generated.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

import make_guide as core

ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor('#23333e')
MUTED = colors.HexColor('#526371')
AMBER = colors.HexColor('#cf7a25')
TEAL = colors.HexColor('#347b83')
LIGHT = colors.HexColor('#edf1f3')
PALE = colors.HexColor('#f4f6f7')
WHITE = colors.white
PORTRAIT = (612, 792)
LANDSCAPE = (792, 612)


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fmt(value):
    return f'{float(value):.1f}'.rstrip('0').rstrip('.')


def path_for(value, folder):
    p = Path(value)
    if p.is_absolute():
        return p
    if (ROOT / p).is_file():
        return ROOT / p
    return ROOT / folder / p


def part_names(plate):
    result = []
    for item in plate.get('parts', []):
        n = item if isinstance(item, str) else item.get('name') or item.get('part_name')
        if n and n not in result:
            result.append(n)
    return result


class Pages:
    def __init__(self, destination):
        self.c = canvas.Canvas(str(destination), pagesize=PORTRAIT, pageCompression=1)
        self.c.setTitle('CFC-375 R2 - Illustrated assembly build plan')
        self.c.setAuthor('Prepared for Mike Parks')
        self.number = 0
        self.records = []
        self.links = []
        self.boxes = []

    def page(self, key, title, size=PORTRAIT):
        if self.number:
            self.c.showPage()
        self.number += 1
        self.c.setPageSize(size)
        self.w, self.h = size
        self.records.append({'page': self.number, 'key': key, 'title': title,
                             'size_points': list(size)})
        self.c.setFillColor(WHITE)
        self.c.rect(0, 0, self.w, self.h, fill=1, stroke=0)

    def label(self, text, x, y, size=9, color=INK, bold=False):
        self.c.setFillColor(color)
        self.c.setFont('CFCSans-Bold' if bold else 'CFCSans', size)
        self.c.drawString(x, y, text)

    def paragraph(self, text, x, y, w, size=9.3, leading=12.5, color=INK):
        style = ParagraphStyle('local', fontName='CFCSans', fontSize=size,
                               leading=leading, textColor=color,
                               spaceBefore=0, spaceAfter=0, splitLongWords=True)
        p = Paragraph(text, style)
        _, h = p.wrap(w, 1000)
        p.drawOn(self.c, x, y-h)
        self.boxes.append({'page': self.number, 'box': [x, y-h, x+w, y],
                           'text': text, 'font_size': size})
        if y-h < 45:
            raise ValueError(f'Text crosses footer on page {self.number}: {text[:80]}')
        return y-h

    def image(self, path, x, y, w, h):
        with PILImage.open(path) as im:
            iw, ih = im.size
        ratio = min(w/iw, h/ih)
        rw, rh = iw*ratio, ih*ratio
        self.c.drawImage(str(path), x+(w-rw)/2, y+(h-rh)/2,
                         width=rw, height=rh, mask='auto')

    def title(self, kicker, title, subtitle=None):
        self.label(kicker.upper(), 42, self.h-36, 8.5, AMBER, True)
        self.paragraph('<b>'+escape(title)+'</b>', 42, self.h-52, self.w-84,
                       22, 26)
        if subtitle:
            self.paragraph(subtitle, 42, self.h-89, self.w-84, 9, 12, MUTED)

    def finish(self):
        self.c.save()


def draw_cover(pages, total_pages, plate_count):
    p = pages
    p.page('cover', 'Carbon-freezing chamber')
    p.label('CFC-375  /  GEOMETRY R2', 42, 756, 9, AMBER, True)
    p.paragraph('<b>Carbon-freezing<br/>chamber</b>', 42, 735, 528, 31, 34)
    p.label('ILLUSTRATED ASSEMBLY EDITION', 42, 651, 11, TEAL, True)
    p.paragraph('A motor-ready playset for 3.75-inch Star Wars action figures',
                42, 631, 528, 11, 15)
    p.image(ROOT/'previews/chamber_carbonite.png', 55, 246, 502, 372)
    p.c.setFillColor(LIGHT)
    p.c.roundRect(42, 194, 528, 44, 4, fill=1, stroke=0)
    for x, big, small in [(56, '75', 'individual STL pages'),
                          (218, str(plate_count), 'exploded illustrations'),
                          (397, str(total_pages), 'pages in this guide')]:
        p.label(big, x, 210, 20, INK, True)
        p.label(small, x+40, 215, 8.2, MUTED)
    p.paragraph('Start with the exploded views, then follow A01-A75 in assembly '
                'order. Every part page gives its exact file, quantity, reference '
                'views, mating parts and print orientation. The technical plan '
                'follows the illustrated sequence.', 42, 177, 528, 10.1, 14)
    p.paragraph('<b>Prototype design.</b> The illustrations are derived from the '
                'supplied R2 geometry. Printed fits, the actual toy, support '
                'removal, wiring, firmware and powered operation still require '
                'commissioning. No firmware or sliced printer job is supplied.',
                42, 110, 528, 8.6, 11.5, MUTED)


def draw_navigation(p, sequence, parts, plate_count, index_start, parts_start,
                    reference_start, total_pages):
    p.page('navigation', 'How to use this edition')
    p.title('Read before assembly', 'How to use this edition')
    y = 690
    sections = [
        ('Assembly route', 'Twelve phases, with the access checks before closure.', 3),
        ('Exploded assembly', 'Overall view, followed by enlarged subassemblies.', 4),
        ('STL-to-page index', 'Match A-numbers, exact filenames, quantities and pages.', index_start),
        ('Individual STL instructions', 'One printable design per page, A01 through A75.', parts_start),
        ('Technical plan and sources', 'Dimensions, hardware, lighting, motion and commissioning.', reference_start),
    ]
    for title, desc, target in sections:
        p.c.setFillColor(PALE)
        p.c.roundRect(42, y-49, 528, 49, 4, fill=1, stroke=0)
        p.label(title, 54, y-19, 11, INK, True)
        p.label(desc, 54, y-36, 8.7, MUTED)
        p.label(f'p. {target}', 519, y-26, 10, AMBER, True)
        p.links.append({'from': p.number-1, 'to': target-1,
                        'rect': [42, y-49, 570, y]})
        y -= 59
    y -= 6
    y = p.paragraph('<b>Follow A01-A75, not the numeric filename prefixes.</b> '
                    'The filenames remain the R2 fabrication filenames. A-numbers '
                    'are this edition\'s first-use assembly sequence. A reusable '
                    'part appears once in the catalog; its page explains later uses.',
                    42, y, 528, 10, 13.5)-13
    y = p.paragraph('<b>Read quantities correctly.</b> There are 75 distinct STL '
                    'designs and 214 planned printed pieces. The assembled CAD '
                    'contains 179 fixed placements. The remaining 35 are fit '
                    'coupons, the parking prop and fittings whose final positions '
                    'depend on actual switches and wiring. A zero in the CAD '
                    'column does not mean a fitting should be omitted.',
                    42, y, 528, 9.5, 13)-13
    y = p.paragraph('<b>Exploded views show relationships.</b> Parts are separated '
                    'and moved for visibility. Explosion distances are not dimensions '
                    'or an insertion path. Small repeated parts may share a callout. '
                    'Purchased hardware shown in gray is reference context; use the '
                    'hardware schedule for the actual fasteners and bought parts.',
                    42, y, 528, 9.5, 13)-13
    y = p.paragraph('<b>Image orientation is separate from print orientation.</b> '
                    'The two catalog views identify the geometry. Read the explicit '
                    'print note before slicing. Bounding sizes are in millimeters '
                    'along the supplied STL X/Y/Z axes. All illustrations are NTS; '
                    'do not scale a picture to manufacture a part.',
                    42, y, 528, 9.5, 13)-13
    p.paragraph('<b>Before building:</b> review the hardware, access, electrical '
                'interlocks and acceptance sections in the technical reference. '
                'Those chapters are organized by topic; the A-number pages give '
                'the access-aware assembly order.', 42, y, 528, 9.5, 13)


def draw_route(p, sequence, part_page):
    p.page('route', 'Assembly route')
    p.title('First-use order', 'Assembly route',
            'Preassemble the underside wiring before the deck closes the base. '
            'Fit the clear guard before any powered commissioning.')
    y = 675
    for phase in sequence['phases']:
        entries = [a for a in sequence['parts'] if a['phase'] == phase['id']]
        if not entries:
            continue
        h = 46
        p.c.setFillColor(LIGHT if int(str(phase['id']).strip('Pp')) % 2 else PALE)
        p.c.rect(42, y-h, 528, h, fill=1, stroke=0)
        p.label(str(phase['id']).zfill(2), 52, y-20, 13, AMBER, True)
        p.label(phase['title'], 84, y-16, 10.2, INK, True)
        p.paragraph(escape(phase['summary']), 84, y-22, 400, 7.8, 9.7, MUTED)
        start, end = entries[0], entries[-1]
        p.label(f'{start["callout"]}-{end["callout"]}', 496, y-17, 7.9, TEAL, True)
        p.label(f'p. {part_page[start["name"]]}', 510, y-33, 8.5, MUTED)
        p.links.append({'from': p.number-1, 'to': part_page[start['name']]-1,
                        'rect': [42, y-h, 570, y]})
        y -= h+3
    p.paragraph('Keep the front and rear service panels removable. Where the '
                'individual instruction says "stage" or "bench assemble," '
                'prepare that subassembly now and install it at the stated '
                'later phase. A print quantity may include later uses.',
                42, y-5, 528, 9.2, 12.2, MUTED)


def draw_exploded(p, plate, number, entries, part_page):
    orientation = plate.get('orientation', 'landscape')
    size = PORTRAIT if orientation == 'portrait' else LANDSCAPE
    key = plate.get('id', f'E{number:02d}')
    p.page(key, plate['title'], size)
    p.title(f'Exploded view E{number:02d}', plate['title'])
    img = path_for(plate.get('filename') or plate.get('path'), 'previews/exploded')
    if orientation == 'portrait':
        p.image(img, 31, 116, 550, 576)
        caption_top = 106
    else:
        p.image(img, 26, 113, 740, 410)
        caption_top = 105
    text = plate.get('caption', '')
    if not text:
        text = 'Actual R2 printable geometry, separated for visibility. NTS. Standard fasteners are not individually exploded.'
    y = p.paragraph(escape(text), 42, caption_top, p.w-84, 8.2, 10.5, MUTED)
    if not plate.get('legend_embedded', False):
        names = [n for n in part_names(plate) if n in entries]
        calls = ', '.join(entries[n]['callout'] for n in names)
        if calls and len(names) < 35:
            p.paragraph('Part pages: '+escape(calls)+'. Use the STL index for page numbers.',
                        42, y-7, p.w-84, 7.7, 9.6, MUTED)
    p.records[-1]['illustration'] = str(img.relative_to(ROOT))
    p.records[-1]['part_names'] = part_names(plate)


def draw_index(p, sequence, parts, part_page, index_chunks):
    for k, chunk in enumerate(index_chunks):
        p.page(f'index_{k+1}', f'STL index {k+1}')
        p.title('Exact filenames / assembly order', f'STL index {k+1} of {len(index_chunks)}',
                'A = assembly callout. Qty = planned print count. CAD = fixed placements '
                'in the assembled model. All files are in fabrication/stl/.')
        y = 666
        widths = [36, 368, 32, 32, 40]
        starts = [42, 78, 446, 478, 510]
        p.c.setFillColor(INK)
        p.c.rect(42, y-22, 528, 22, fill=1, stroke=0)
        for x, title in zip(starts, ['ID', 'STL filename', 'Qty', 'CAD', 'Page']):
            p.label(title, x+5, y-15, 8, WHITE, True)
        y -= 22
        for i, item in enumerate(chunk):
            data = parts[item['name']]
            h = 19.2
            p.c.setFillColor(PALE if i % 2 else WHITE)
            p.c.rect(42, y-h, 528, h, fill=1, stroke=0)
            p.label(item['callout'], 47, y-13, 8.1, AMBER, True)
            p.label(item['name']+'.stl', 83, y-13, 7.1, INK)
            p.label(str(data['qty']), 451, y-13, 8.1)
            p.label(str(len(data.get('placements', []))), 483, y-13, 8.1)
            p.label(str(part_page[item['name']]), 519, y-13, 8.1, TEAL, True)
            p.links.append({'from': p.number-1, 'to': part_page[item['name']]-1,
                            'rect': [42, y-h, 570, y]})
            y -= h
        p.paragraph('Each filename appears exactly once in this illustrated catalog. '
                    'The original R2 STL files and their dimensions are unchanged.',
                    42, y-19, 528, 8.8, 12, MUTED)


def draw_part(p, item, data, view, phase, exploded_pages, next_item):
    callout = item['callout']
    p.page(callout, item['title'])
    p.label(f'PHASE {str(phase["id"]).zfill(2)}  /  '+phase['title'].upper(),
            42, 756, 8.5, TEAL, True)
    p.c.setFillColor(AMBER)
    p.c.roundRect(42, 710, 53, 32, 4, fill=1, stroke=0)
    p.label(callout, 48, 719, 17, WHITE, True)
    title_size = 20
    while core.pdfmetrics.stringWidth(item['title'], 'CFCSans-Bold', title_size) > 464:
        title_size -= .5
    p.label(item['title'], 107, 719, title_size, INK, True)
    p.label(item['name']+'.stl', 42, 695, 9, MUTED)

    p.c.setFillColor(LIGHT)
    p.c.roundRect(42, 641, 528, 42, 4, fill=1, stroke=0)
    metrics = [(54, 'PRINT QUANTITY', str(data['qty'])),
               (180, 'CAD PLACEMENTS', str(len(data.get('placements', [])))),
               (330, 'STL X / Y / Z ENVELOPE, mm', ' x '.join(fmt(v) for v in data['bounds_mm']))]
    for x, label, val in metrics:
        p.label(label, x, 669, 7.0, MUTED, True)
        p.label(val, x, 650, 12.5, INK, True)

    iso = view['views']['iso']
    detail = view['views']['detail']
    for x, w, v in [(42, 340, iso), (394, 176, detail)]:
        p.c.setFillColor(PALE)
        p.c.roundRect(x, 369, w, 258, 4, fill=1, stroke=0)
        label = 'Oblique reference' if v is iso else v.get('label', 'Detail reference')
        p.paragraph(escape(label), x+11, 617, w-22, 8.1, 10.3, MUTED)
        p.image(path_for(v['path'], 'previews/catalog'), x+7, 381, w-14, 212)
    p.label('NTS / DO NOT SCALE DRAWING', 42, 357, 7, MUTED)

    sections = [('Assembly action', item['action']),
                ('Mating parts / attachment', item['interface']),
                ('Print orientation / material', data['orientation']+'. '+data['material']+'.')]
    extra = []
    if item.get('caution'):
        extra.append(item['caution'])
    if item.get('later_use'):
        extra.append(item['later_use'])
    if extra:
        sections.append(('Check / later use', ' '.join(extra)))

    def estimate(size):
        leading = size*1.32
        return sum(Paragraph(escape(t), ParagraphStyle('e', fontName='CFCSans',
                     fontSize=size, leading=leading)).wrap(528, 1000)[1]+25
                     for _, t in sections)
    body_size = 9.3
    while estimate(body_size) > 261 and body_size > 8.5:
        body_size -= .2
    y = 340
    for label, text in sections:
        p.label(label.upper(), 42, y-8, 8, AMBER, True)
        y = p.paragraph(escape(text), 42, y-16, 528,
                        body_size, body_size*1.32)-9
    if y < 66:
        raise ValueError(f'Part instructions too tall: {callout}, bottom={y:.1f}')
    related = exploded_pages.get(item['name'], [])
    related_text = 'Exploded view'+('s' if len(related) > 1 else '')+': '+', '.join(f'p. {x}' for x in related)
    p.label(related_text if related else 'Loose reference fitting: see exploded accessories sheet.',
            42, 52, 7.8, TEAL)
    if next_item:
        p.c.setFillColor(MUTED)
        p.c.setFont('CFCSans', 7.8)
        p.c.drawRightString(570, 52, 'Next: '+next_item['callout'])
    p.records[-1].update({'stl': data['stl'], 'stl_sha256': sha(ROOT/data['stl']),
                           'callout': callout, 'phase': phase['id'],
                           'qty': data['qty'], 'cad_placements': len(data.get('placements', [])),
                           'views': [iso['path'], detail['path']]})


def footer_pdf(width, height, page, total):
    output = io.BytesIO()
    c = canvas.Canvas(output, pagesize=(width, height))
    # Opaque strip replaces the previous technical chapter's page number.
    c.setFillColor(WHITE)
    c.rect(0, 0, width, 38, fill=1, stroke=0)
    c.setStrokeColor(AMBER)
    c.setLineWidth(.7)
    c.line(42, 34, width-42, 34)
    c.setFont('CFCSans', 7)
    c.setFillColor(MUTED)
    c.drawString(42, 23, 'CFC-375 / R2 / ILLUSTRATED ASSEMBLY / PROTOTYPE / 26 NOV 2026')
    c.drawRightString(width-42, 23, f'{page} / {total}')
    c.save()
    output.seek(0)
    return PdfReader(output).pages[0]


def build_illustrated_guide():
    parts_list = read('parts.json')
    parts = {p['name']: p for p in parts_list}
    sequence = read('source/assembly_sequence.json')
    items = sequence['parts']
    assert len(items) == len(parts) == 75
    assert {a['name'] for a in items} == set(parts)
    assert [a['callout'] for a in items] == [f'A{i:02d}' for i in range(1, 76)]
    phases = {x['id']: x for x in sequence['phases']}
    views = {p['name']: p for p in read('previews/catalog/catalog_views.json')['parts']}
    plate_data = read('previews/exploded/plates.json')
    plates = plate_data['plates'] if isinstance(plate_data, dict) else plate_data
    assert all(sha(ROOT/parts[n]['stl']) == views[n]['stl_sha256'] for n in parts)
    entries = {i['name']: i for i in items}
    index_chunks = [items[i:i+25] for i in range(0, len(items), 25)]
    index_start = 4+len(plates)
    parts_start = index_start+len(index_chunks)
    part_page = {item['name']: parts_start+i for i, item in enumerate(items)}
    reference_start = parts_start+len(items)
    exploded_pages = {}
    for i, plate in enumerate(plates):
        # Overall coverage belongs in the overview report; use the enlarged
        # sheets as per-part page references, for practical legibility.
        if i == 0:
            continue
        for n in part_names(plate):
            exploded_pages.setdefault(n, []).append(4+i)
    assert set(exploded_pages) == set(parts), 'Every STL needs a detail-plate reference'

    destination = ROOT/'drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf'
    with tempfile.TemporaryDirectory(prefix='cfc-guide-') as scratch:
        scratch = Path(scratch)
        technical = scratch/'technical.pdf'
        core.make_guide(technical, include_printable_appendix=False)
        tech_reader = PdfReader(technical)
        total_pages = reference_start-1+len(tech_reader.pages)-1
        front = scratch/'illustrated.pdf'
        p = Pages(front)
        draw_cover(p, total_pages, len(plates))
        draw_navigation(p, sequence, parts, len(plates), index_start, parts_start,
                        reference_start, total_pages)
        draw_route(p, sequence, part_page)
        for i, plate in enumerate(plates):
            draw_exploded(p, plate, i+1, entries, part_page)
        draw_index(p, sequence, parts, part_page, index_chunks)
        for i, item in enumerate(items):
            draw_part(p, item, parts[item['name']], views[item['name']],
                      phases[item['phase']], exploded_pages,
                      items[i+1] if i+1 < len(items) else None)
        p.finish()
        assert p.number == reference_start-1
        writer = PdfWriter()
        front_reader = PdfReader(front)
        for page in front_reader.pages:
            writer.add_page(page)
        technical_records = []
        for i, page in enumerate(tech_reader.pages[1:]):
            title = (page.extract_text().splitlines()[2:3] or ['Technical reference'])[0]
            num = reference_start+i
            writer.add_page(page)
            technical_records.append({'page': num, 'key': f'reference_{i+1}',
                                      'title': title, 'size_points': list(PORTRAIT)})
        assert len(writer.pages) == total_pages
        for i, page in enumerate(writer.pages):
            page.merge_page(footer_pdf(float(page.mediabox.width), float(page.mediabox.height), i+1, total_pages))
        for link in p.links:
            writer.add_annotation(link['from'], Link(rect=link['rect'], target_page_index=link['to']))
        writer.add_outline_item('Start here', 1)
        exploded_outline = writer.add_outline_item('Exploded assembly views', 3)
        for i, plate in enumerate(plates):
            writer.add_outline_item(f'E{i+1:02d} / '+plate['title'], 3+i, parent=exploded_outline)
        writer.add_outline_item('STL filename index', index_start-1)
        order_outline = writer.add_outline_item('Individual STLs in assembly order', parts_start-1)
        for phase in sequence['phases']:
            chunk = [item for item in items if item['phase'] == phase['id']]
            parent = writer.add_outline_item('Phase '+str(phase['id']).zfill(2)+' / '+phase['title'],
                                             part_page[chunk[0]['name']]-1, parent=order_outline)
            for item in chunk:
                writer.add_outline_item(item['callout']+' / '+item['title'],
                                        part_page[item['name']]-1, parent=parent)
        reference_outline = writer.add_outline_item('Technical plan and sources', reference_start-1)
        for rec in technical_records:
            writer.add_outline_item(rec['title'], rec['page']-1, parent=reference_outline)
        writer.add_metadata({'/Title': 'Carbon-freezing chamber - R2 illustrated assembly build plan',
                             '/Author': 'Prepared for Mike Parks',
                             '/Subject': 'Exploded assembly, 75 individual STL pages, electronics and commissioning',
                             '/Keywords': 'CFC-375 R2 STL exploded assembly 3.75 inch carbon freezing'})
        with destination.open('wb') as out:
            writer.write(out)

    page_records = p.records+technical_records
    index_rows = []
    for item in items:
        data = parts[item['name']]
        index_rows.append({'assembly_id': item['callout'], 'phase': item['phase'],
                           'phase_title': phases[item['phase']]['title'], 'stl': Path(data['stl']).name,
                           'print_qty': data['qty'], 'cad_placements': len(data.get('placements', [])),
                           'guide_page': part_page[item['name']],
                           'exploded_pages': ';'.join(map(str, exploded_pages[item['name']])),
                           'stl_sha256': sha(ROOT/data['stl'])})
    with (ROOT/'setup/assembly-order.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(index_rows[0]))
        w.writeheader()
        w.writerows(index_rows)
    report = {'revision': 'R2', 'document_edition': 'Illustrated assembly',
               'pdf': str(destination.relative_to(ROOT)), 'pdf_sha256': sha(destination),
               'page_count': total_pages, 'stl_designs': len(items),
               'print_quantity': sum(p['qty'] for p in parts_list),
               'fixed_cad_instances': sum(len(p.get('placements', [])) for p in parts_list),
               'illustration_count': len(plates), 'individual_part_pages': len(items),
               'individual_views': len(items)*2, 'pages': page_records,
               'part_pages': index_rows, 'text_layout_boxes': p.boxes,
               'internal_links': p.links,
               'source_sha256': {name: sha(ROOT/name) for name in [
                   'source/make_guide.py', 'source/make_illustrated_guide.py',
                   'source/assembly_sequence.json', 'previews/catalog/catalog_views.json',
                   'previews/exploded/plates.json']},
               'geometry_change': 'none; supplied STL hashes matched rendered source hashes',
               'visual_review': 'pending final PDF rendering and inspection'}
    (ROOT/'verification/illustrated_guide_pages.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ['page_count', 'stl_designs', 'illustration_count',
                                            'individual_part_pages', 'individual_views', 'pdf_sha256']}, indent=2))
    return destination


if __name__ == '__main__':
    build_illustrated_guide()
