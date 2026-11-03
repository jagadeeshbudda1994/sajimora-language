import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class InternalCanvas(canvas.Canvas):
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
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        self.setFont('Helvetica-Bold', 8)
        self.setFillColor(colors.HexColor('#b71c1c'))
        self.drawString(113, 805, 'CONFIDENTIAL — INTERNAL APPLICANT CLAIM STRATEGY (NOT FOR PROVISIONAL FILING)')
        self.drawRightString(595 - 85, 805, f'PAGE {self._pageNumber} OF {page_count}')
        
        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(113, 797, 595 - 85, 797)
        self.line(113, 65, 595 - 85, 65)

        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 50, 'SAJIMORA ARCHITECTURE 5 — FUTURE COMPLETE SPECIFICATION CLAIM STRATEGY')
        self.drawRightString(595 - 85, 50, 'APPLICANT: BUDDA JAGADEESH')
        self.restoreState()

def build_claim_strategy():
    pdf_out = os.path.join(DELIV_DIR, 'Sajimora_Phase5_Internal_Claim_Strategy.pdf')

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
        'StrategyTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#b71c1c'),
        spaceAfter=10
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

    claim_num_style = ParagraphStyle(
        'ClaimNum',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#111111'),
        spaceBefore=6,
        spaceAfter=2,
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

    story = []

    story.append(Paragraph(
        "<b>INTERNAL CLAIM FORMULATION STRATEGY DOCUMENT</b><br/>"
        "<font size='9'><b>PROPOSED CLAIMS FOR FUTURE COMPLETE SPECIFICATION (UNDER SECTION 10(4)(c))</b></font><br/>"
        "<font size='8' color='#b71c1c'><b>WARNING: STRICTLY FOR INTERNAL LEGAL &amp; TECHNICAL PLANNING. DO NOT UPLOAD WITH PROVISIONAL FORM 2.</b></font>",
        title_style
    ))
    story.append(Spacer(1, 4))

    # Explanatory Memo
    story.append(Paragraph(
        "<b>LEGAL CONTEXT &amp; PURPOSE:</b><br/>"
        "Under Section 10(4)(c) of the Patents Act, 1970, a Provisional Specification filed on Form 2 does <i>not</i> contain a claims section. "
        "Formal claims are submitted exclusively with the Complete Specification (due within 12 months of the provisional filing date). "
        "This internal strategy document outlines the proposed claim hierarchy developed from the Phase 5 technical disclosure, ensuring that "
        "the provisional filing establishes adequate <i>written description support</i> and <i>priority entitlement</i> for all future claims.",
        body_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#0b3c61'), spaceBefore=4, spaceAfter=8))

    story.append(Paragraph("I. PROPOSED METHOD CLAIMS (INVENTIVE CORE)", h1_style))

    # Claim 1
    story.append(Paragraph("<b>Claim 1 (Independent Method Claim):</b>", claim_num_style))
    story.append(Paragraph(
        "A computer-implemented method for resource-bounded semantic analysis across software repository revisions, comprising:<br/>"
        "(a) in a first compiler execution context, instantiating a compiler program to parse source code files of a software repository revision "
        "and constructing an in-memory compiler object graph comprising abstract syntax tree nodes and a type checker;<br/>"
        "(b) extracting, via a selective semantic extractor, a query-sufficient set of inert semantic records comprising entity declaration contracts, "
        "normalized type representation structures, and consumer usage occurrences;<br/>"
        "(c) validating that said semantic records exclude active compiler object handles using a compiler-isolation guard, and materializing said records "
        "into an indexed persistent relational store on disk;<br/>"
        "(d) severing application-held references to said compiler program and type checker in the first compiler execution context, and terminating "
        "the first compiler execution context to release all allocated compiler memory to an operating system; and<br/>"
        "(e) in an independent subsequent analysis context executing within a separate operating-system process, opening said persistent relational store "
        "and evaluating semantic obligations across repository revisions by retrieving required semantic records via indexed relational queries without "
        "reconstructing the compiler program or type checker in the subsequent analysis context.",
        body_style
    ))

    # Claim 2
    story.append(Paragraph("<b>Claim 2 (Compiler Object Isolation Guard):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, wherein validating that said semantic records exclude active compiler object handles comprises recursively inspecting "
        "target record properties and raising an unrecoverable leak exception upon detecting any function, symbol, or method identifier selected from "
        "the group consisting of: <i>getSourceFile</i>, <i>getSourceFiles</i>, <i>getTypeChecker</i>, <i>getSymbol</i>, <i>getTypeAtLocation</i>, "
        "<i>getDeclarations</i>, <i>getProperties</i>, <i>getReturnType</i>, and <i>flowNode</i>.",
        body_style
    ))

    # Claim 3
    story.append(Paragraph("<b>Claim 3 (Persistent Relational Store Configuration):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, wherein the persistent relational store is an embedded SQLite database configured with Write-Ahead Logging "
        "(<i>PRAGMA journal_mode = WAL</i>), in-memory temporary storage (<i>PRAGMA temp_store = MEMORY</i>), and foreign key constraints enabled "
        "(<i>PRAGMA foreign_keys = ON</i>), and wherein the subsequent analysis context accesses the database in a read-only mode.",
        body_style
    ))

    # Claim 4
    story.append(Paragraph("<b>Claim 4 (Reference Severing and Context Disposal):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, wherein severing application-held references comprises nullifying program and checker pointer references and "
        "clearing internal source file and program mapping caches within an analysis context interface prior to process termination.",
        body_style
    ))

    # Claim 5
    story.append(Paragraph("<b>Claim 5 (Zero-Operation Invariants in Warm Query Path):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, wherein evaluating semantic obligations in the subsequent analysis context enforces an architectural execution path "
        "characterized by zero Git repository validations, zero repository snapshot materializations, zero compiler program builds, zero type checker "
        "instantiations, and zero syntax tree traversals.",
        body_style
    ))

    # Claim 6
    story.append(Paragraph("<b>Claim 6 (Authoritative Completeness Certificate Gate):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, further comprising querying pre-computed authoritative completeness certificates from said persistent relational store "
        "for a predetermined set of semantic closures, and failing closed with an explicit missing-certificate abort error upon determining that any "
        "closure certificate is absent.",
        body_style
    ))

    # Claim 7
    story.append(Paragraph("<b>Claim 7 (Multi-Query Hot Page Cache Operation):</b>", claim_num_style))
    story.append(Paragraph(
        "The method of claim 1, further comprising executing a plurality of successive semantic queries sequentially within said subsequent analysis context, "
        "wherein operating-system and database page caches retain relational index pages in memory, progressively reducing query latency across successive "
        "queries while maintaining process Resident Set Size within a bounded, non-accumulating range.",
        body_style
    ))

    story.append(Paragraph("II. PROPOSED SYSTEM CLAIMS", h1_style))
    story.append(Paragraph("<b>Claim 8 (Independent System Claim):</b>", claim_num_style))
    story.append(Paragraph(
        "A semantic analysis computing system for resource-bounded verification across repository revisions, comprising:<br/>"
        "• one or more hardware processors; and<br/>"
        "• a memory system storing instructions that, when executed by the one or more hardware processors, instantiate:<br/>"
        "  (i) an ingestion execution context configured to construct a compiler program for a repository revision, extract inert semantic contract records, "
        "validate the exclusion of live compiler handles via a leak guard, commit the records to a persistent disk database, sever compiler references, "
        "and terminate to release allocated memory to an operating system; and<br/>"
        "  (ii) an independent subsequent analysis engine configured to execute in a separate process, open the persistent database, and evaluate "
        "semantic compatibility obligations by querying pre-extracted records without reconstructing the compiler program.",
        body_style
    ))

    story.append(Paragraph("III. PROPOSED COMPUTER-READABLE MEDIUM CLAIMS", h1_style))
    story.append(Paragraph("<b>Claim 9 (Non-Transitory Computer-Readable Medium):</b>", claim_num_style))
    story.append(Paragraph(
        "A non-transitory computer-readable storage medium comprising instructions that, when executed by a computer processor, cause the processor to "
        "perform the method of any one of claims 1 to 7.",
        body_style
    ))

    doc.build(story, canvasmaker=InternalCanvas)
    print(f"Successfully generated Claim Strategy PDF: {pdf_out}")

if __name__ == '__main__':
    build_claim_strategy()
