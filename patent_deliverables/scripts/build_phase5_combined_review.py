import os
from pypdf import PdfWriter, PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def build_cover_sheet(output_cover_pdf):
    doc = SimpleDocTemplate(
        output_cover_pdf,
        pagesize=A4,
        leftMargin=72, rightMargin=72, topMargin=72, bottomMargin=72
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=1,
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=14
    )

    sub_style = ParagraphStyle(
        'CoverSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#1b5e20'),
        spaceAfter=20
    )

    body_style = ParagraphStyle(
        'CoverBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor('#222222'),
        spaceAfter=8
    )

    table_header = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#ffffff')
    )

    table_cell = ParagraphStyle(
        'TC',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#222222')
    )

    story = []

    story.append(Spacer(1, 20))
    story.append(Paragraph("PROJECT: SAJIMORA ARCHITECTURE 5", sub_style))
    story.append(Paragraph("INDIAN PROVISIONAL PATENT APPLICATION<br/>COMPREHENSIVE APPLICANT REVIEW PACKAGE", title_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#0b3c61'), spaceBefore=8, spaceAfter=18))

    story.append(Paragraph(
        "<b>Invention Title:</b> Resource-Bounded Semantic Analysis Through Persistent Compiler-State Externalization<br/>"
        "<b>Applicant &amp; Sole True Inventor:</b> Budda Jagadeesh<br/>"
        "<b>Jurisdiction:</b> Indian Patent Office (IPO) — Patent Office, Chennai<br/>"
        "<b>Governing Law:</b> The Patents Act, 1970 (Section 9, 10) &amp; The Patents Rules, 2003 (Rules 13, 14, 15)<br/>"
        "<b>Statutory Fee Category:</b> Natural Person (Online e-Filing Fee: &#8377;1,600)",
        body_style
    ))
    story.append(Spacer(1, 10))

    story.append(Paragraph("<b>PORTAL UPLOAD CLASSIFICATION &amp; DOCUMENT INDEX:</b>", ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=10, textColor=colors.HexColor('#0b3c61'))))
    story.append(Spacer(1, 4))

    doc_index = [
        [Paragraph("<b>Document / Section in this Package</b>", table_header),
         Paragraph("<b>Target Official File Name</b>", table_header),
         Paragraph("<b>Filing Status &amp; Action Required</b>", table_header)],
        
        [Paragraph("<b>Part I: Form 1 Draft</b><br/>(Application for Grant)", table_cell),
         Paragraph("<code>Sajimora_Form1_Application_for_Grant_Draft.pdf</code>", table_cell),
         Paragraph("<b>UPLOAD TO IPO PORTAL.</b> Review personal details, sign electronically, and submit as Form 1.", table_cell)],

        [Paragraph("<b>Part II: Form 2 Specification</b><br/>(Provisional Specification)", table_cell),
         Paragraph("<code>Sajimora_Phase5_Form2_Provisional_Specification.pdf</code>", table_cell),
         Paragraph("<b>UPLOAD TO IPO PORTAL.</b> Official Form 2 provisional specification. Strictly Phase 5 scope. Zero claims.", table_cell)],

        [Paragraph("<b>Part III: Patent Drawings</b><br/>(Sheets 1 to 4)", table_cell),
         Paragraph("<code>Sajimora_Phase5_Patent_Drawings.pdf</code>", table_cell),
         Paragraph("<b>UPLOAD TO IPO PORTAL.</b> Monochrome Rule 15 line drawings with reference numerals 100 to 460.", table_cell)],

        [Paragraph("<b>Part IV: Filing Checklist</b><br/>(Step-by-Step E-Filing Guide)", table_cell),
         Paragraph("<code>Sajimora_Provisional_Filing_Checklist.pdf</code>", table_cell),
         Paragraph("<b>APPLICANT REFERENCE ONLY.</b> Do not upload. Guide for fee payment (&#8377;1,600) and DSC signing.", table_cell)],

        [Paragraph("<b>Part V: Evidence Audit Report</b><br/>(Technical Verification Matrix)", table_cell),
         Paragraph("<code>Sajimora_Phase5_Evidence_and_Consistency_Report.pdf</code>", table_cell),
         Paragraph("<b>INTERNAL WORKING RECORD.</b> Do not upload. Verifies all assertions against Zod benchmark data.", table_cell)],

        [Paragraph("<b>Part VI: Internal Claim Strategy</b><br/>(Proposed Complete Claims)", table_cell),
         Paragraph("<code>Sajimora_Phase5_Internal_Claim_Strategy.pdf</code>", table_cell),
         Paragraph("<b>STRICTLY CONFIDENTIAL.</b> Do not upload. Outlines future claims for 12-month complete filing.", table_cell)]
    ]

    t = Table(doc_index, colWidths=[140, 160, 151])
    t.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#0b3c61')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3c61')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ffffff'), colors.HexColor('#f8f9fa')])
    ]))
    story.append(t)
    story.append(Spacer(1, 14))

    story.append(Paragraph(
        "<i>Notice: This combined document is prepared solely for convenient review by the applicant prior to online submission. "
        "During actual filing at ipindia.gov.in, each filing document must be uploaded to its corresponding tab as indicated above.</i>",
        body_style
    ))

    doc.build(story)
    print(f"Generated review cover: {output_cover_pdf}")

def merge_combined_review():
    cover_pdf = os.path.join(DELIV_DIR, 'temp_review_cover.pdf')
    build_cover_sheet(cover_pdf)

    combined_out = os.path.join(DELIV_DIR, 'Sajimora_Phase5_Combined_Review_Copy.pdf')

    files_to_merge = [
        cover_pdf,
        os.path.join(DELIV_DIR, 'Sajimora_Form1_Application_for_Grant_Draft.pdf'),
        os.path.join(DELIV_DIR, 'Sajimora_Phase5_Form2_Provisional_Specification.pdf'),
        os.path.join(DELIV_DIR, 'Sajimora_Phase5_Patent_Drawings.pdf'),
        os.path.join(DELIV_DIR, 'Sajimora_Provisional_Filing_Checklist.pdf'),
        os.path.join(DELIV_DIR, 'Sajimora_Phase5_Evidence_and_Consistency_Report.pdf'),
        os.path.join(DELIV_DIR, 'Sajimora_Phase5_Internal_Claim_Strategy.pdf')
    ]

    writer = PdfWriter()
    for f in files_to_merge:
        if os.path.exists(f):
            reader = PdfReader(f)
            for page in reader.pages:
                writer.add_page(page)
        else:
            print(f"Warning: File not found: {f}")

    with open(combined_out, 'wb') as f_out:
        writer.write(f_out)

    if os.path.exists(cover_pdf):
        os.remove(cover_pdf)

    print(f"Successfully generated Combined Review Copy PDF: {combined_out}")

if __name__ == '__main__':
    merge_combined_review()
