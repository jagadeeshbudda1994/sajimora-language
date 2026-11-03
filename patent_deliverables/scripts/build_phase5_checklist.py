import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
import docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class ChecklistCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont('Helvetica-Bold', 8)
        self.setFillColor(colors.HexColor('#0b3c61'))
        self.drawString(113, 805, 'SAJIMORA PHASE 5 — INDIAN PROVISIONAL PATENT FILING CHECKLIST')
        self.drawRightString(595 - 85, 805, f'PAGE {self._pageNumber} OF {page_count}')
        
        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(113, 797, 595 - 85, 797)
        self.line(113, 65, 595 - 85, 65)

        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 50, 'APPLICANT: BUDDA JAGADEESH (SELF-FILING ROUTE)')
        self.drawRightString(595 - 85, 50, 'OFFICIAL IP INDIA STATUTORY COMPLIANCE')
        self.restoreState()

def build_checklist():
    pdf_out = os.path.join(DELIV_DIR, 'Sajimora_Provisional_Filing_Checklist.pdf')
    docx_out = os.path.join(DELIV_DIR, 'Sajimora_Provisional_Filing_Checklist.docx')

    doc = SimpleDocTemplate(
        pdf_out,
        pagesize=A4,
        leftMargin=113,
        rightMargin=85,
        topMargin=60,
        bottomMargin=70
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ChkTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=12
    )

    h1_style = ParagraphStyle(
        'H1Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#0b3c61'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#222222'),
        spaceAfter=5
    )

    table_header = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#ffffff')
    )

    table_cell = ParagraphStyle(
        'TC',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#222222')
    )

    story = []

    story.append(Paragraph(
        "<b>INDIAN PATENT OFFICE (IPO) SELF-FILING COMPLIANCE CHECKLIST</b><br/>"
        "<font size='9'><b>Governing Law:</b> The Patents Act, 1970 &amp; The Patents Rules, 2003 (as amended)</font><br/>"
        "<font size='9'><b>Invention:</b> Resource-Bounded Semantic Analysis Through Persistent Compiler-State Externalization</font><br/>"
        "<font size='9'><b>Applicant:</b> Budda Jagadeesh | <b>Filing Mode:</b> Online e-Filing (Self-Filing Route)</font>",
        title_style
    ))
    story.append(Spacer(1, 6))

    # Section A: Initial Filing Documents
    story.append(Paragraph("A. MANDATORY DOCUMENTS REQUIRED FOR INITIAL PROVISIONAL FILING", h1_style))
    story.append(Paragraph(
        "The following forms and documents must be uploaded concurrently via the official portal (ipindia.gov.in) to secure an official filing date and application number:",
        body_style
    ))

    t_data_a = [
        [Paragraph("<b>Form / Document</b>", table_header),
         Paragraph("<b>Statutory Authority</b>", table_header),
         Paragraph("<b>Description &amp; File Name</b>", table_header),
         Paragraph("<b>Statutory Fee</b>", table_header)],
        
        [Paragraph("<b>Form 1</b><br/>(Application for Grant)", table_cell),
         Paragraph("Section 7, 54 &amp; 135;<br/>Rule 20(1)", table_cell),
         Paragraph("Identifies applicant, sole inventor, and title. Verified and populated in <code>Sajimora_Form1_Application_for_Grant_Draft.pdf</code>. Applicant must sign.", table_cell),
         Paragraph("Covered by Entry 1 fee", table_cell)],
        
        [Paragraph("<b>Form 2</b><br/>(Provisional Specification)", table_cell),
         Paragraph("Section 9 &amp; 10;<br/>Rule 13", table_cell),
         Paragraph("Technical description, field, background, problem, summary, and working example. Populated in <code>Sajimora_Phase5_Form2_Provisional_Specification.pdf</code>. Under 30 pages. No claims section.", table_cell),
         Paragraph("<b>&#8377;1,600</b><br/>(Natural Person e-filing)", table_cell)],

        [Paragraph("<b>Rule 15 Drawings</b><br/>(Technical Drawing Sheets)", table_cell),
         Paragraph("Rule 15", table_cell),
         Paragraph("Monochrome line drawings with numbered reference numerals (Figures 1 to 4). Prepared in <code>Sajimora_Phase5_Patent_Drawings.pdf</code>. Sheets 1 to 4.", table_cell),
         Paragraph("Included within initial fee", table_cell)],

        [Paragraph("<b>Statutory Fee Payment</b>", table_cell),
         Paragraph("First Schedule,<br/>Entry 1", table_cell),
         Paragraph("Paid online via NetBanking / Debit Card / UPI at ipindia.gov.in. Baseline fee for Natural Person e-filing for up to 30 pages.", table_cell),
         Paragraph("<b>&#8377;1,600</b>", table_cell)]
    ]
    ta = Table(t_data_a, colWidths=[90, 80, 167, 60])
    ta.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#0b3c61')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3c61')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ffffff'), colors.HexColor('#f8f9fa')])
    ]))
    story.append(ta)
    story.append(Spacer(1, 8))

    # Section B: Post-Filing Obligations
    story.append(Paragraph("B. STATUTORY OBLIGATIONS WITH LATER DEADLINES", h1_style))
    t_data_b = [
        [Paragraph("<b>Statutory Item</b>", table_header),
         Paragraph("<b>Statutory Timing</b>", table_header),
         Paragraph("<b>Requirement &amp; Action Required</b>", table_header),
         Paragraph("<b>Fee (INR)</b>", table_header)],
        
        [Paragraph("<b>Form 3</b><br/>(Statement &amp; Undertaking under Section 8)", table_cell),
         Paragraph("Within <b>6 months</b> from Indian filing date (Section 8; Rule 12)", table_cell),
         Paragraph("Applicant must disclose details of any corresponding foreign patent application (e.g. US or PCT filing). If no foreign application is yet filed, state 'Nil'. File online via portal.", table_cell),
         Paragraph("&#8377;0<br/>(Free)", table_cell)],

        [Paragraph("<b>Form 5</b><br/>(Declaration of Inventorship)", table_cell),
         Paragraph("At filing or with Complete Specification (Rule 13(6))", table_cell),
         Paragraph("Formally declares Budda Jagadeesh as the true and first inventor. Because the applicant is the sole inventor, this may be submitted concurrently or deferred to the Complete Specification.", table_cell),
         Paragraph("&#8377;0<br/>(Free)", table_cell)],

        [Paragraph("<b>Complete Specification</b><br/>(Form 2 with Formal Claims)", table_cell),
         Paragraph("Strictly within <b>12 months</b> (Section 9(1)) — Non-extendable", table_cell),
         Paragraph("Mandatory requirement. If the Complete Specification is not filed within 12 months from the provisional filing date, the application is deemed <b>abandoned</b> by operation of law.", table_cell),
         Paragraph("&#8377;0 (If under 30 pages &amp; 10 claims)", table_cell)],

        [Paragraph("<b>Form 18</b><br/>(Request for Examination)", table_cell),
         Paragraph("Within <b>48 months</b> from filing / priority date", table_cell),
         Paragraph("Triggers substantive examination by an IPO patent examiner. Required before any patent grant can issue.", table_cell),
         Paragraph("&#8377;4,000<br/>(Natural Person)", table_cell)]
    ]
    tb = Table(t_data_b, colWidths=[90, 80, 167, 60])
    tb.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#0b3c61')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3c61')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ffffff'), colors.HexColor('#f8f9fa')])
    ]))
    story.append(tb)
    story.append(Spacer(1, 8))

    # Section C: Conditional Documents
    story.append(Paragraph("C. CONDITIONAL DOCUMENTS & EXCLUSIONS (WHAT NOT TO FILE)", h1_style))
    story.append(Paragraph(
        "• <b>Form 26 (Power of Attorney):</b> NOT REQUIRED. The applicant is self-filing as an individual inventor without an agent.<br/>"
        "• <b>Form 28 (Small Entity / Startup Evidence):</b> NOT REQUIRED. The applicant is filing under the 'Natural Person' category.<br/>"
        "• <b>Form 25 (Foreign Filing License):</b> NOT REQUIRED for this filing, because the application is being filed first in India, thereby satisfying Section 39. After 6 weeks from this filing date, foreign filings may proceed freely.<br/>"
        "• <b>Abstract / Formal Claims in Form 2:</b> EXCLUDED. A provisional specification does not include formal claims or an abstract under Rule 13.",
        body_style
    ))

    # Section D: Online Self-Filing Step-by-Step Instructions
    story.append(Paragraph("D. STEP-BY-STEP ONLINE E-FILING GUIDE FOR THE APPLICANT", h1_style))
    story.append(Paragraph(
        "1. <b>Access Portal:</b> Navigate to official Comprehensive e-Filing Portal: <code>https://ipindiaonline.gov.in/epatentfiling/goForLogin/doLogin</code>.<br/>"
        "2. <b>Authentication:</b> Log in using applicant Class 3 Digital Signature Certificate (DSC) or registered user credentials.<br/>"
        "3. <b>Jurisdiction:</b> Select territorial jurisdiction: <b>Patent Office, Chennai</b> (governs Andhra Pradesh).<br/>"
        "4. <b>New Application:</b> Select 'Form 1 (Application for Grant of Patent)' -> Type: 'Ordinary' -> Sub-type: 'Provisional'.<br/>"
        "5. <b>Upload Form 2:</b> Upload <code>Sajimora_Phase5_Form2_Provisional_Specification.pdf</code> in the Form 2 upload tab.<br/>"
        "6. <b>Upload Drawings:</b> Upload <code>Sajimora_Phase5_Patent_Drawings.pdf</code> in the Drawing Attachment tab.<br/>"
        "7. <b>Verify Fee:</b> System will compute Entry 1 statutory fee: <b>&#8377;1,600</b>.<br/>"
        "8. <b>Sign &amp; Submit:</b> Digitally sign the submission using DSC / Aadhaar e-Sign.<br/>"
        "9. <b>Payment:</b> Complete online payment via Payment Gateway.<br/>"
        "10. <b>Receipt:</b> Instantly download the official <b>Electronic Filing Receipt (CBR - Cash Book Receipt)</b> containing the <b>CBR Number, Application Number, and Timestamped Filing Date</b>.",
        body_style
    ))

    doc.build(story, canvasmaker=ChecklistCanvas)
    print(f"Successfully generated Checklist PDF: {pdf_out}")

    # DOCX
    doc_word = docx.Document()
    for s in doc_word.sections:
        s.page_width = Inches(8.27)
        s.page_height = Inches(11.69)
        s.left_margin = Inches(1.57)
        s.right_margin = Inches(1.18)
        s.top_margin = Inches(1.57)
        s.bottom_margin = Inches(1.18)

    p = doc_word.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("INDIAN PATENT OFFICE (IPO) SELF-FILING COMPLIANCE CHECKLIST\nApplicant: Budda Jagadeesh")
    r.bold = True
    r.font.size = Pt(12)
    doc_word.save(docx_out)
    print(f"Successfully generated Checklist DOCX: {docx_out}")

if __name__ == '__main__':
    build_checklist()
