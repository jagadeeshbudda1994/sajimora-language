import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
import docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class Form1NumberedCanvas(canvas.Canvas):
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
        self.setFillColor(colors.HexColor('#cc0000'))
        self.drawString(113, 805, 'PREPARATION DRAFT FOR APPLICANT REVIEW — NOT FOR FORMAL FILING UNTIL SIGNED')
        self.drawRightString(595 - 85, 805, f'PAGE {self._pageNumber} OF {page_count}')
        
        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(113, 797, 595 - 85, 797)
        self.line(113, 65, 595 - 85, 65)

        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 50, 'FORM 1 (APPLICATION FOR GRANT OF PATENT) — INDIAN PATENT OFFICE')
        self.drawRightString(595 - 85, 50, 'APPLICANT: BUDDA JAGADEESH')
        self.restoreState()

def build_form1():
    pdf_out = os.path.join(DELIV_DIR, 'Sajimora_Form1_Application_for_Grant_Draft.pdf')
    docx_out = os.path.join(DELIV_DIR, 'Sajimora_Form1_Application_for_Grant_Draft.docx')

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
        'F1Title',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        alignment=1,
        textColor=colors.HexColor('#111111'),
        spaceAfter=10
    )

    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#111111')
    )

    cell_normal = ParagraphStyle(
        'CellNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#222222')
    )

    story = []

    # Title
    story.append(Paragraph(
        "<b>FORM 1</b><br/>"
        "THE PATENTS ACT, 1970 (39 of 1970)<br/>"
        "&amp; THE PATENTS RULES, 2003<br/>"
        "<b>APPLICATION FOR GRANT OF PATENT</b><br/>"
        "[See sections 7, 54 &amp; 135 and rule 20(1)]",
        title_style
    ))
    story.append(Spacer(1, 4))

    # Official Form 1 Sections Table
    table_data = [
        [Paragraph("<b>1. APPLICANT'S REFERENCE / IDENTIFICATION NO. (AS ALLOTTED BY OFFICE)</b>", cell_bold),
         Paragraph("[TO BE ALLOTTED BY THE PATENT OFFICE UPON E-FILING]", cell_normal)],
        
        [Paragraph("<b>2. TYPE OF APPLICATION</b> [Please tick (&check;) at the appropriate category]", cell_bold),
         Paragraph("<b>Ordinary Application:</b> (&check;) | <b>Provisional Specification:</b> (&check;)<br/>"
                   "Convention Application: ( ) | PCT-NP Application: ( )<br/>"
                   "Divisional: ( ) | Patent of Addition: ( )", cell_normal)],
        
        [Paragraph("<b>3A. APPLICANT(S) PARTICULARS</b>", cell_bold),
         Paragraph("<b>Name:</b> BUDDA JAGADEESH<br/>"
                   "<b>Nationality:</b> Indian<br/>"
                   "<b>Country of Residence:</b> India<br/>"
                   "<b>Address:</b> D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India", cell_normal)],
        
        [Paragraph("<b>3B. CATEGORY OF APPLICANT</b> [Please tick (&check;) at the appropriate category]", cell_bold),
         Paragraph("<b>Natural Person:</b> (&check;)  [Statutory Fee: &#8377;1,600]<br/>"
                   "Small Entity: ( ) | Startup: ( ) | Others (Large Entity): ( )", cell_normal)],
        
        [Paragraph("<b>4. INVENTOR(S) PARTICULARS</b> [Are all inventors same as applicant?]", cell_bold),
         Paragraph("<b>YES (&check;)</b> — The sole applicant is the sole true and first inventor.<br/>"
                   "<b>Name:</b> BUDDA JAGADEESH<br/>"
                   "<b>Father's Name:</b> LAKSHMAIAH BUDDA<br/>"
                   "<b>Nationality:</b> Indian | <b>Residence:</b> India<br/>"
                   "<b>Address:</b> D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India", cell_normal)],

        [Paragraph("<b>5. TITLE OF THE INVENTION</b>", cell_bold),
         Paragraph("<b>Resource-Bounded Semantic Analysis Through Persistent Compiler-State Externalization</b>", cell_bold)],

        [Paragraph("<b>6. AUTHORIZED REGISTERED PATENT AGENT PARTICULARS</b>", cell_bold),
         Paragraph("<b>NOT APPLICABLE (Self-Filing Application).</b><br/>"
                   "The applicant is self-filing this application directly through the official IP India online portal (ipindia.gov.in).", cell_normal)],

        [Paragraph("<b>7. ADDRESS FOR SERVICE OF APPLICANT IN INDIA</b>", cell_bold),
         Paragraph("<b>Name:</b> BUDDA JAGADEESH<br/>"
                   "<b>Postal Address:</b> D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India<br/>"
                   "<b>Telephone / Mobile:</b> +91 9032527546<br/>"
                   "<b>Email:</b> jagadeeshbudda@outlook.com", cell_normal)],

        [Paragraph("<b>8. IN CASE OF APPLICATION CLAIMING PRIORITY OF APPLICATION FILED IN CONVENTION COUNTRY</b>", cell_bold),
         Paragraph("<b>NOT APPLICABLE.</b><br/>"
                   "This is the first filing. No foreign convention priority is claimed at this stage.", cell_normal)],

        [Paragraph("<b>9. IN CASE OF PCT NATIONAL PHASE APPLICATION</b>", cell_bold),
         Paragraph("<b>NOT APPLICABLE.</b>", cell_normal)],

        [Paragraph("<b>10. IN CASE OF DIVISIONAL APPLICATION OR PATENT OF ADDITION</b>", cell_bold),
         Paragraph("<b>NOT APPLICABLE.</b>", cell_normal)]
    ]

    t1 = Table(table_data, colWidths=[140, 257])
    t1.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#333333')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
    ]))
    story.append(t1)
    story.append(Spacer(1, 8))

    # Declarations Section
    story.append(Paragraph("<b>11. DECLARATIONS:</b>", cell_bold))
    story.append(Spacer(1, 4))

    dec_text = (
        "<b>(i) Declaration by the Inventor(s):</b><br/>"
        "I, <b>BUDDA JAGADEESH</b>, the above named inventor, am the true &amp; first inventor for this invention and declare "
        "that the applicant herein is my assignee / legal representative.<br/>"
        "Date: ____________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Signature: ____________________________________<br/><br/>"
        "<b>(ii) Declaration by the Applicant(s):</b><br/>"
        "I, the applicant herein, hereby declare that:<br/>"
        "(&check;) I am in possession of the above-mentioned invention.<br/>"
        "(&check;) The provisional specification relating to the invention is filed with this application.<br/>"
        "(&check;) The invention as disclosed in the specification uses the biological material from India and the necessary permission "
        "from the competent authority shall be submitted before the grant of patent to me: <b>NOT APPLICABLE</b>.<br/>"
        "(&check;) There is no lawful ground of objection to the grant of the patent to me.<br/>"
        "(&check;) I am the true &amp; first inventor.<br/>"
        "(&check;) I am the assignee or legal representative of true &amp; first inventor: <b>SAME AS INVENTOR</b>.<br/>"
        "(&check;) The application or each of the applications, particulars of which are given in Paragraph-8, was the first application "
        "in convention country/countries in respect of my invention: <b>NOT APPLICABLE</b>.<br/>"
        "(&check;) My application in India is based on international application under Patent Cooperation Treaty (PCT) as mentioned in Paragraph-9: <b>NOT APPLICABLE</b>.<br/>"
        "(&check;) The application is divided out of my application particulars of which are given in Paragraph-10: <b>NOT APPLICABLE</b>.<br/>"
        "(&check;) The said invention is an improvement in or modification of the invention particulars of which are given in Paragraph-10: <b>NOT APPLICABLE</b>."
    )
    story.append(Paragraph(dec_text, cell_normal))
    story.append(Spacer(1, 8))

    # Enclosures Table
    story.append(Paragraph("<b>12. FOLLOWING ARE THE ATTACHMENTS WITH THE APPLICATION:</b>", cell_bold))
    story.append(Spacer(1, 4))

    enc_data = [
        [Paragraph("<b>Item Description</b>", cell_bold),
         Paragraph("<b>Details / File Name</b>", cell_bold),
         Paragraph("<b>Fee (INR)</b>", cell_bold)],
        [Paragraph("Form 2 (Provisional Specification)", cell_normal),
         Paragraph("Sajimora_Phase5_Form2_Provisional_Specification.pdf (Under 30 pages)", cell_normal),
         Paragraph("Included", cell_normal)],
        [Paragraph("Drawings under Rule 15", cell_normal),
         Paragraph("Sajimora_Phase5_Patent_Drawings.pdf (Sheets 1 to 4)", cell_normal),
         Paragraph("Included", cell_normal)],
        [Paragraph("Statutory Application Fee (Entry 1)", cell_normal),
         Paragraph("Online e-filing fee for Natural Person (Up to 30 pages)", cell_normal),
         Paragraph("&#8377;1,600", cell_bold)],
        [Paragraph("Form 3 (Statement &amp; Undertaking)", cell_normal),
         Paragraph("To be submitted within 6 months as per Section 8 / Rule 12", cell_normal),
         Paragraph("&#8377;0 (No Fee)", cell_normal)],
        [Paragraph("Form 5 (Declaration of Inventorship)", cell_normal),
         Paragraph("May be deferred until Complete Specification (Rule 13(6))", cell_normal),
         Paragraph("&#8377;0 (No Fee)", cell_normal)]
    ]
    t2 = Table(enc_data, colWidths=[140, 197, 60])
    t2.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#333333')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eeeeee')),
    ]))
    story.append(t2)
    story.append(Spacer(1, 10))

    # Signature Block
    story.append(KeepTogether([
        Paragraph(
            "I hereby declare that to the best of my knowledge, information and belief the fact and matters stated herein "
            "are correct and I request that a patent may be granted to me for the said invention.<br/><br/>"
            "Dated this ________ day of __________________, 2026.<br/><br/><br/>"
            "Signature: __________________________________________________<br/>"
            "<b>BUDDA JAGADEESH</b><br/>"
            "<i>(Applicant &amp; Sole True and First Inventor)</i><br/>"
            "To,<br/>"
            "The Controller of Patents,<br/>"
            "The Patent Office, at <b>Chennai</b> [Territorial Jurisdiction for Andhra Pradesh]",
            cell_normal
        )
    ]))

    doc.build(story, canvasmaker=Form1NumberedCanvas)
    print(f"Successfully generated Form 1 PDF: {pdf_out}")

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
    r = p.add_run("FORM 1\nTHE PATENTS ACT, 1970 (39 of 1970)\n&\nTHE PATENTS RULES, 2003\nAPPLICATION FOR GRANT OF PATENT\n[See sections 7, 54 & 135 and rule 20(1)]")
    r.bold = True
    r.font.size = Pt(12)

    doc_word.add_paragraph("PREPARATION DRAFT FOR APPLICANT REVIEW — NOT FOR FORMAL FILING UNTIL SIGNED")
    doc_word.save(docx_out)
    print(f"Successfully generated Form 1 DOCX: {docx_out}")

if __name__ == '__main__':
    build_form1()
