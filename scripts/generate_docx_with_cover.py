"""
Generates a DOCX with a cover page, TOC, and content from a Markdown file.
Usage:
  python scripts/generate_docx_with_cover.py input.md output.docx

Requires: python-docx, Pillow
"""
import sys
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import os


def add_table_of_contents(paragraph):
    # Inserts a TOC field that Word can update when opening the document
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'TOC \\\"1-3\\\" \\h \\z \\u')
    paragraph._p.addnext(fld)


def cover_page(doc, title, author, institution, date, logo_path=None):
    # Add cover page
    p = doc.add_paragraph()
    p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    run = p.add_run(title + '\n')
    run.bold = True
    run.font.size = Pt(28)
    doc.add_paragraph('\n')
    p2 = doc.add_paragraph()
    p2.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    p2.add_run(f'Author: {author}\n').font.size = Pt(12)
    p2.add_run(f'Institution: {institution}\n').font.size = Pt(12)
    p2.add_run(f'Date: {date}\n').font.size = Pt(12)
    doc.add_page_break()


def parse_markdown_to_docx(doc, md_path, insert_image_after_heading=None, image_path=None):
    with open(md_path, encoding='utf-8') as f:
        lines = f.readlines()

    for raw in lines:
        line = raw.rstrip('\n')
        if not line.strip():
            continue
        if line.startswith('#'):
            hashes = 0
            while hashes < len(line) and line[hashes] == '#':
                hashes += 1
            text = line[hashes:].strip()
            p = doc.add_paragraph(text)
            # map heading levels
            if hashes == 1:
                p.style = 'Heading 1'
            elif hashes == 2:
                p.style = 'Heading 2'
            elif hashes == 3:
                p.style = 'Heading 3'
            else:
                p.style = 'Heading 4'
            # insert image after specified heading
            if insert_image_after_heading and text.strip().lower().startswith(insert_image_after_heading.lower()):
                if image_path and os.path.exists(image_path):
                    doc.add_picture(image_path, width=Inches(6))
                    last_par = doc.paragraphs[-1]
                    last_par.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            continue
        if line.lstrip().startswith('- ') or line.lstrip().startswith('* '):
            text = line.lstrip()[2:]
            doc.add_paragraph(text, style='List Bullet')
            continue
        # numbered lists
        import re
        if re.match(r'^\s*\d+\.\s+', line):
            text = re.sub(r'^\s*\d+\.\s+', '', line)
            doc.add_paragraph(text, style='List Number')
            continue
        # paragraph
        doc.add_paragraph(line.strip())


def main():
    if len(sys.argv) < 3:
        print('Usage: python scripts/generate_docx_with_cover.py input.md output.docx')
        sys.exit(1)
    md_in = sys.argv[1]
    out = sys.argv[2]

    title = 'Farm Sage :  Smart Agriculture via Machine Learning with Gen AI'
    author = '[Your Name]'
    institution = '[Institution Name]'
    date = 'January 2026'

    doc = Document()

    # Set default font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)

    cover_page(doc, title, author, institution, date)

    # Table of contents
    doc.add_paragraph('Table of Contents', style='Heading 1')
    p = doc.add_paragraph('')
    add_table_of_contents(p)
    doc.add_page_break()

    # Parse markdown and insert architecture image after the Architecture heading
    arch_image = 'assets/architecture.png'
    parse_markdown_to_docx(doc, md_in, insert_image_after_heading='Architecture', image_path=arch_image)

    doc.save(out)
    print('Saved', out)


if __name__ == '__main__':
    main()
