"""Add working internal links to every row of the Formlabs PDF contents."""
from pathlib import Path
import re
import shutil
import sys

import pdfplumber
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NullObject, NumberObject

PDF_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('documentos/Manual_Formlabs_Form_4_Guia_Resumida.pdf')
MARKER = '/FormlabsContentsLinksVersion'


def sections(reader):
    result = {}
    for item in reader.outline:
        if isinstance(item, dict) and (match := re.match(r'^(\d+)\.\s', item.title)):
            result[int(match.group(1))] = (reader.get_destination_page_number(item), float(item.get('/Top') or 756), item.title)
    assert sorted(result) == list(range(1, 32)), 'Expected 31 section bookmarks'
    return result


def internal_links(reader):
    return [a.get_object() for a in reader.pages[1].get('/Annots', []) if a.get_object().get('/Dest') is not None]


def verify(reader, targets):
    links = sorted(internal_links(reader), key=lambda a: -float(a['/Rect'][3]))
    assert len(links) == 31, f'Expected 31 contents links; found {len(links)}'
    for number, annotation in enumerate(links, 1):
        dest = annotation['/Dest']
        target_page, top, title = targets[number]
        assert reader.get_page_number(dest[0].get_object()) == target_page, title
        assert dest[1] == '/XYZ' and abs(float(dest[3]) - top) < 0.01, title
        heading_text = ' '.join(reader.pages[target_page].extract_text().split())
        assert ' '.join(title.split()) in heading_text, f'Heading not found: {title}'
    return links


def refresh_site():
    site_pdf = Path('_site/documentos') / PDF_PATH.name
    if Path('_site').is_dir() and site_pdf.resolve() != PDF_PATH.resolve():
        site_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PDF_PATH, site_pdf)


reader = PdfReader(PDF_PATH)
targets = sections(reader)
if (reader.metadata or {}).get(MARKER) == '1':
    verify(reader, targets)
    refresh_site()
    print('Verified: all 31 contents links already point to the correct sections.')
    raise SystemExit(0)

rows = {}
with pdfplumber.open(PDF_PATH) as pdf:
    page = pdf.pages[1]
    for word in (words := page.extract_words()):
        if re.fullmatch(r'\d+\.', word['text']) and word['x0'] < 70:
            number = int(word['text'][:-1])
            line = [w for w in words if abs(w['top'] - word['top']) < 2]
            assert int(line[-1]['text']) == targets[number][0] + 1, f'Wrong printed page: {number}'
            rows[number] = [min(w['x0'] for w in line) - 2, page.height - max(w['bottom'] for w in line) - 2,
                            page.width - 34, page.height - min(w['top'] for w in line) + 2]
assert sorted(rows) == list(range(1, 32)), 'Expected 31 visible contents rows'

writer = PdfWriter(clone_from=reader)
for number in range(1, 32):
    target_page, top, _ = targets[number]
    annotation = DictionaryObject({
        NameObject('/Type'): NameObject('/Annot'),
        NameObject('/Subtype'): NameObject('/Link'),
        NameObject('/Rect'): ArrayObject([FloatObject(v) for v in rows[number]]),
        NameObject('/Border'): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(0)]),
        NameObject('/H'): NameObject('/I'),
        NameObject('/Dest'): ArrayObject([writer.pages[target_page].indirect_reference, NameObject('/XYZ'),
                                         NullObject(), FloatObject(top), NullObject()]),
    })
    writer.add_annotation(page_number=1, annotation=annotation)
writer.add_metadata({MARKER: '1'})
temporary = PDF_PATH.with_suffix('.repaired.pdf')
writer.write(temporary)
fixed = PdfReader(temporary)
verify(fixed, targets)
assert len(fixed.pages) == len(reader.pages) == 63
assert len(fixed.outline) == len(reader.outline)
for before, after in zip(reader.pages, fixed.pages):
    assert before.get_contents().get_data() == after.get_contents().get_data(), 'Visible content changed'
    old_external = [a.get_object()['/A'].get('/URI') for a in before.get('/Annots', []) if a.get_object().get('/A', {}).get('/S') == '/URI']
    new_external = [a.get_object()['/A'].get('/URI') for a in after.get('/Annots', []) if a.get_object().get('/A', {}).get('/S') == '/URI']
    assert old_external == new_external, 'Existing external links changed'
reader.stream.close()
fixed.stream.close()
temporary.replace(PDF_PATH)
refresh_site()
print('Repaired and verified 31 contents links; preserved all 63 pages and existing web links.')

