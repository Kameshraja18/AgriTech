"""
Simple Markdown to DOCX converter.
Usage:
    python scripts/convert_md_to_docx.py input.md output.docx

This script performs a basic conversion: headings, paragraphs, and bulleted lists.
It requires the `python-docx` package.
"""
import sys
from docx import Document
from docx.shared import Pt

HEADING_MAPPING = {
    1: 'Heading 1',
    2: 'Heading 2',
    3: 'Heading 3'
}


def add_paragraph_as_heading(doc, text, level):
    p = doc.add_paragraph()
    run = p.add_run(text)
    if level in HEADING_MAPPING:
        p.style = HEADING_MAPPING[level]
    else:
        run.bold = True
        run.font.size = Pt(14 - level)


def add_paragraph(doc, text):
    p = doc.add_paragraph()
    p.add_run(text)


def add_list_item(doc, text):
    p = doc.add_paragraph(text, style='List Bullet')


def convert(md_path, docx_path):
    doc = Document()

    with open(md_path, encoding='utf-8') as f:
        lines = f.readlines()

    in_list = False
    for raw in lines:
        line = raw.rstrip('\n')
        if not line.strip():
            in_list = False
            continue
        # heading
        if line.startswith('#'):
            hashes = 0
            while hashes < len(line) and line[hashes] == '#':
                hashes += 1
            text = line[hashes:].strip()
            add_paragraph_as_heading(doc, text, hashes)
            continue
        # bullet list
        if line.lstrip().startswith('- ' ) or line.lstrip().startswith('* '):
            text = line.lstrip()[2:]
            add_list_item(doc, text)
            in_list = True
            continue
        # numbered list
        if line.lstrip()[0:2].isdigit() and line.lstrip()[2:4] == '. ':
            # fallback to normal paragraph
            add_paragraph(doc, line.strip())
            continue
        # paragraph
        add_paragraph(doc, line.strip())

    doc.save(docx_path)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: python scripts/convert_md_to_docx.py input.md output.docx')
        sys.exit(1)
    md_path = sys.argv[1]
    docx_path = sys.argv[2]
    convert(md_path, docx_path)
    print(f'Converted {md_path} -> {docx_path}')
