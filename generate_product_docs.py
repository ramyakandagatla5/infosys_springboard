import os
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib import colors

def markdown_to_docx(md_path, docx_path):
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    doc = Document()

    # Document margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    title_p = doc.add_paragraph()
    title_run = title_p.add_run("AI Career Companion Agent\nProduct Knowledge Document")
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(30, 41, 59)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub_p = doc.add_paragraph()
    sub_run = sub_p.add_run("Official Technical Documentation & RAG Knowledge Base Specification")
    sub_run.font.size = Pt(11)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(100, 116, 139)
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()

    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue

        if line_str.startswith("# "):
            continue # already added title
        elif line_str.startswith("## "):
            h = doc.add_paragraph()
            r = h.add_run(line_str.replace("## ", ""))
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor(79, 70, 229) # indigo-600
        elif line_str.startswith("### "):
            h = doc.add_paragraph()
            r = h.add_run(line_str.replace("### ", ""))
            r.font.size = Pt(12)
            r.font.bold = True
            r.font.color.rgb = RGBColor(30, 41, 59)
        elif line_str.startswith("- ") or line_str.startswith("* "):
            bullet = doc.add_paragraph(style='List Bullet')
            # remove formatting markers
            content = line_str[2:].replace("**", "").replace("*", "")
            r = bullet.add_run(content)
            r.font.size = Pt(10)
        elif line_str.startswith("1. ") or line_str.startswith("2. ") or line_str.startswith("3. ") or line_str.startswith("4. ") or line_str.startswith("5. ") or line_str.startswith("6. ") or line_str.startswith("7. ") or line_str.startswith("8. ") or line_str.startswith("9. "):
            p = doc.add_paragraph(style='List Number')
            content = line_str[3:].replace("**", "").replace("*", "")
            r = p.add_run(content)
            r.font.size = Pt(10)
        elif line_str.startswith("|") and "---" not in line_str:
            # table row
            cells = [c.strip() for c in line_str.split("|")[1:-1]]
            p = doc.add_paragraph()
            r = p.add_run(" • " + " | ".join(cells))
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(71, 85, 105)
        elif line_str.startswith("```"):
            continue
        elif line_str == "---":
            doc.add_paragraph()
        else:
            p = doc.add_paragraph()
            content = line_str.replace("**", "").replace("*", "")
            r = p.add_run(content)
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(51, 65, 85)

    doc.save(docx_path)
    print(f"Created DOCX at: {docx_path}")

def _format_markdown_for_reportlab(text: str) -> str:
    # Escape ampersands not part of xml entities
    text = re.sub(r'&(?!(?:amp|lt|gt|quot|apos|bull);)', '&amp;', text)
    # Replace **bold** with <b>bold</b>
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Replace *italic* with <i>italic</i>
    text = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', text)
    # Replace `code` with font
    text = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', text)
    # Replace < and > that are not part of tags
    # Ensure all tags are valid XML
    return text

def markdown_to_pdf(md_path, pdf_path):
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#1E293B'),
        fontName='Helvetica-Bold',
        alignment=1, # Center
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'),
        fontName='Helvetica-Oblique',
        alignment=1,
        spaceAfter=15
    )
    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Normal'],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#4F46E5'),
        fontName='Helvetica-Bold',
        spaceBefore=12,
        spaceAfter=6
    )
    h3_style = ParagraphStyle(
        'DocH3',
        parent=styles['Normal'],
        fontSize=11,
        leading=15,
        textColor=colors.HexColor('#1E293B'),
        fontName='Helvetica-Bold',
        spaceBefore=8,
        spaceAfter=4
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155'),
        spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#334155'),
        leftIndent=15,
        spaceAfter=3
    )

    story = []
    story.append(Paragraph("AI Career Companion Agent - Product Knowledge Document", title_style))
    story.append(Paragraph("Official Technical Documentation & RAG Knowledge Base Specification", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#4F46E5'), spaceAfter=12))

    lines = text.split("\n")
    in_code_block = False

    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue
        if line_str.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        if line_str.startswith("# "):
            continue
        if line_str.startswith("## "):
            content = line_str.replace("## ", "")
            story.append(Paragraph(_format_markdown_for_reportlab(content), h2_style))
        elif line_str.startswith("### "):
            content = line_str.replace("### ", "")
            story.append(Paragraph(_format_markdown_for_reportlab(content), h3_style))
        elif line_str.startswith("- ") or line_str.startswith("* "):
            content = line_str[2:]
            story.append(Paragraph(f"&bull; {_format_markdown_for_reportlab(content)}", bullet_style))
        elif re.match(r"^\d+\.\s+", line_str):
            content = re.sub(r"^\d+\.\s+", "", line_str)
            story.append(Paragraph(f"&bull; {_format_markdown_for_reportlab(content)}", bullet_style))
        elif line_str == "---":
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#E2E8F0'), spaceAfter=6))
        elif line_str.startswith("|") and "---" not in line_str:
            cells = [c.strip() for c in line_str.split("|")[1:-1]]
            content = " | ".join(cells)
            story.append(Paragraph(_format_markdown_for_reportlab(content), bullet_style))
        else:
            story.append(Paragraph(_format_markdown_for_reportlab(line_str), body_style))

    doc.build(story)
    print(f"Created PDF at: {pdf_path}")

if __name__ == "__main__":
    md_file = "documentation/PRODUCT_KNOWLEDGE_DOCUMENT.md"
    docx_file = "documentation/PRODUCT_KNOWLEDGE_DOCUMENT.docx"
    pdf_file = "documentation/PRODUCT_KNOWLEDGE_DOCUMENT.pdf"
    markdown_to_docx(md_file, docx_file)
    markdown_to_pdf(md_file, pdf_file)
