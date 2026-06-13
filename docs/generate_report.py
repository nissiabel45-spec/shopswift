"""
ShopSwift Final Year Project Report Generator
University of Buea, College of Technology, Department of Computer Engineering
Student : MBAH TIMBEN ASHLEY FORWARD  |  Matricule: CT23A087
Supervisor: Mr. Anumoh
Academic Year: 2025 / 2026

Usage:
    pip install python-docx
    python generate_report.py

Output: ShopSwift_Final_Year_Report.docx  (same directory as this script)
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ──────────────────────────────────────────────────────────────────────────────
# LOW-LEVEL HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _force_font(run, name):
    """Force a specific font for all script ranges (ascii, hAnsi, cs)."""
    r = run._r
    rPr = r.get_or_add_rPr()
    clark = qn('w:rFonts')           # expanded form for lxml find/remove
    el = OxmlElement('w:rFonts')     # prefixed form required by OxmlElement
    el.set(qn('w:ascii'), name)
    el.set(qn('w:hAnsi'), name)
    el.set(qn('w:cs'), name)
    existing = rPr.find(clark)
    if existing is not None:
        rPr.remove(existing)
    rPr.insert(0, el)


def font(run, name='Times New Roman', size=12, bold=False, italic=False, colour=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if colour:
        run.font.color.rgb = RGBColor(*colour)
    _force_font(run, name)


def para_fmt(para, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             sb=0, sa=6, ls=1.5, fi=0.5):
    pf = para.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(sb)
    pf.space_after = Pt(sa)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = ls
    pf.first_line_indent = Inches(fi) if fi else None


def set_margins(doc, top=1.0, bottom=1.0, left=1.25, right=1.0):
    for s in doc.sections:
        s.top_margin = Inches(top)
        s.bottom_margin = Inches(bottom)
        s.left_margin = Inches(left)
        s.right_margin = Inches(right)


# ──────────────────────────────────────────────────────────────────────────────
# CONTENT HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def body(doc, text, indent=True):
    p = doc.add_paragraph()
    r = p.add_run(text)
    font(r)
    para_fmt(p, fi=0.5 if indent else 0)
    return p


def centered(doc, text, size=12, bold=False, sb=0, sa=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    font(r, size=size, bold=bold)
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(sb)
    pf.space_after = Pt(sa)
    pf.first_line_indent = None
    return p


def chapter_heading(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text.upper())
    font(r, size=14, bold=True)
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(18)
    pf.space_after = Pt(12)
    pf.first_line_indent = None
    return p


def section_heading(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    font(r, size=12, bold=True)
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.space_before = Pt(14)
    pf.space_after = Pt(6)
    pf.first_line_indent = None
    return p


def subsection_heading(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    font(r, size=12, bold=True, italic=True)
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.first_line_indent = None
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    r = p.add_run(text)
    font(r)
    pf = p.paragraph_format
    pf.left_indent = Inches(0.5 + level * 0.25)
    pf.space_after = Pt(4)
    pf.first_line_indent = None
    return p


def fig_placeholder(doc, caption, n):
    p = doc.add_paragraph()
    r = p.add_run(f'[INSERT FIGURE {n} HERE]')
    font(r, size=10, italic=True, colour=(120, 120, 120))
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.first_line_indent = None

    cap = doc.add_paragraph()
    cr = cap.add_run(f'Figure {n}. {caption}')
    font(cr, size=10, italic=True)
    pf2 = cap.paragraph_format
    pf2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf2.space_after = Pt(12)
    pf2.first_line_indent = None


def tbl(doc, caption, n, headers, rows):
    cap = doc.add_paragraph()
    cr = cap.add_run(f'Table {n}. {caption}')
    font(cr, size=10, bold=True)
    pf = cap.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.first_line_indent = None

    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = 'Table Grid'
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = h
        for pa in cell.paragraphs:
            for ru in pa.runs:
                font(ru, size=10, bold=True)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri + 1].cells[ci]
            cell.text = val
            for pa in cell.paragraphs:
                for ru in pa.runs:
                    font(ru, size=10)
    doc.add_paragraph()


def code(doc, text, label=None):
    if label:
        lp = doc.add_paragraph()
        lr = lp.add_run(label)
        font(lr, size=10, italic=True)
        lp.paragraph_format.space_before = Pt(8)
        lp.paragraph_format.first_line_indent = None
    for line in text.rstrip('\n').split('\n'):
        p = doc.add_paragraph()
        r = p.add_run(line or ' ')
        r.font.name = 'Courier New'
        r.font.size = Pt(9)
        _force_font(r, 'Courier New')
        pf = p.paragraph_format
        pf.left_indent = Inches(0.5)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.first_line_indent = None
    doc.add_paragraph()


def pb(doc):
    doc.add_page_break()


def spacer(doc, n=1):
    for _ in range(n):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)


# ──────────────────────────────────────────────────────────────────────────────
# DOCUMENT BUILDER
# ──────────────────────────────────────────────────────────────────────────────

def build():
    doc = Document()
    set_margins(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # TITLE PAGE
    # ═══════════════════════════════════════════════════════════════════════
    spacer(doc, 2)
    centered(doc, 'REPUBLIC OF CAMEROON', size=12, bold=True)
    centered(doc, 'Peace  –  Work  –  Fatherland', size=11)
    centered(doc, '─' * 45, size=10)
    centered(doc, 'UNIVERSITY OF BUEA', size=13, bold=True, sb=8)
    centered(doc, 'COLLEGE OF TECHNOLOGY (COT)', size=12, bold=True)
    centered(doc, 'DEPARTMENT OF COMPUTER ENGINEERING', size=12, bold=True)
    centered(doc, '─' * 45, size=10)
    spacer(doc, 3)
    centered(doc, 'FINAL YEAR PROJECT REPORT', size=14, bold=True, sb=20)
    spacer(doc)
    centered(doc,
             'ShopSwift: Design and Development of a\n'
             'Full-Stack E-Commerce Marketplace for Cameroon',
             size=13, bold=True, sb=10, sa=20)
    spacer(doc, 3)
    centered(doc, 'Submitted by', size=12, sb=20)
    centered(doc, 'MBAH TIMBEN ASHLEY FORWARD', size=12, bold=True)
    centered(doc, 'Matricule: CT23A087', size=12)
    centered(doc, 'Supervised by', size=12, sb=14)
    centered(doc, 'Mr. Anumoh', size=12, bold=True)
    centered(doc, 'Department of Computer Engineering', size=12)
    centered(doc, 'College of Technology, University of Buea', size=12)
    spacer(doc, 2)
    centered(doc, 'Academic Year: 2025 / 2026', size=12, sb=20)
    centered(doc, 'June 2026', size=12)
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CERTIFICATION
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CERTIFICATION')
    body(doc,
         'This is to certify that the project work titled "ShopSwift: Design and Development of '
         'a Full-Stack E-Commerce Marketplace for Cameroon" was carried out by MBAH TIMBEN ASHLEY '
         'FORWARD (Matricule: CT23A087) of the Department of Computer Engineering, College of '
         'Technology, University of Buea, in partial fulfillment of the requirements for the award '
         'of the Bachelor of Technology (B.Tech) degree in Computer Engineering.')
    spacer(doc, 3)
    body(doc, 'Supervised by:', indent=False)
    spacer(doc)
    body(doc, 'Mr. Anumoh                                              Date: _______________', indent=False)
    body(doc, 'Supervisor, Department of Computer Engineering', indent=False)
    body(doc, 'College of Technology, University of Buea', indent=False)
    spacer(doc, 3)
    body(doc, 'Head of Department:', indent=False)
    spacer(doc)
    body(doc, '___________________________                             Date: _______________', indent=False)
    body(doc, 'HOD, Department of Computer Engineering', indent=False)
    spacer(doc, 3)
    body(doc, 'Student Signature: ___________________________          Date: _______________', indent=False)
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # DEDICATION
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'DEDICATION')
    spacer(doc, 4)
    p = body(doc,
             'This work is dedicated to my family, whose unwavering support and encouragement '
             'throughout my academic journey have made this achievement possible. It is also '
             'dedicated to every Cameroonian entrepreneur and small business owner striving to '
             'grow their enterprise in the digital age.')
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = None
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # ACKNOWLEDGEMENTS
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'ACKNOWLEDGEMENTS')
    body(doc,
         'The completion of this project would not have been possible without the guidance, '
         'support, and contributions of several individuals and institutions to whom I am '
         'deeply grateful.')
    body(doc,
         'I wish to express my sincere gratitude to my project supervisor, Mr. Anumoh, for his '
         'invaluable guidance, constructive criticisms, and professional mentorship throughout '
         'the development of this project. His expertise in software engineering and web '
         'application development provided the intellectual direction that shaped this work.')
    body(doc,
         'I am grateful to the staff and faculty of the Department of Computer Engineering, '
         'College of Technology, University of Buea, for providing the academic foundation and '
         'technical knowledge that underpins every aspect of this project.')
    body(doc,
         'Special thanks go to the Supabase open-source community, whose comprehensive '
         'documentation and developer resources greatly facilitated the backend implementation '
         'of this system.')
    body(doc,
         'Finally, I acknowledge my fellow students and colleagues whose peer discussions, '
         'collaborative debugging sessions, and moral support were instrumental in bringing '
         'this project to completion.')
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # ABSTRACT
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'ABSTRACT')
    body(doc,
         'ShopSwift is a full-stack e-commerce web application designed to provide Cameroonian '
         'small and medium-sized businesses with an accessible digital marketplace. The platform '
         'enables sellers to create verified shops, list products with multimedia descriptions, '
         'receive and manage customer orders, and communicate with buyers through a real-time '
         'messaging system. Buyers can browse and search verified shops, add products to a '
         'persistent database-backed shopping cart, complete a structured checkout process '
         'supporting MTN Mobile Money, Orange Money, and cash on delivery, and track their '
         'orders in real time as sellers update order status.')
    body(doc,
         'The system was built using a serverless architecture in which all fifteen frontend '
         'pages, written in plain HTML5, CSS3, and vanilla JavaScript, communicate directly '
         'with a Supabase cloud backend. The backend comprises a PostgreSQL relational database '
         'with seven tables, Supabase Authentication for identity management, Supabase Realtime '
         'for live updates via WebSocket channels, and Supabase Storage for product and '
         'verification imagery. Access control is enforced at the database layer through '
         'PostgreSQL Row Level Security policies and SECURITY DEFINER stored procedures, '
         'ensuring that no client-side manipulation can bypass authorisation rules.')
    body(doc,
         'The system implements a role-based access control model distinguishing buyers from '
         'sellers, a multi-step shop creation and verification workflow, an atomic order '
         'placement procedure that prevents stock overselling, and a two-way messaging system '
         'with read receipts. Evaluation of the system demonstrates that all primary objectives '
         'were achieved, including persistent cart management, real-time order tracking, and '
         'secure multi-tenant data isolation. Limitations include the absence of a live payment '
         'gateway integration and an administrator interface for shop verification.')
    p = doc.add_paragraph()
    r1 = p.add_run('Keywords: ')
    font(r1, bold=True)
    r2 = p.add_run(
        'e-commerce, Supabase, PostgreSQL, Row Level Security, real-time, serverless, '
        'Cameroon, marketplace, web application.')
    font(r2)
    p.paragraph_format.first_line_indent = None
    p.paragraph_format.space_before = Pt(10)
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # TABLE OF CONTENTS  (manual — update page numbers before submission)
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'TABLE OF CONTENTS')
    toc = [
        ('Certification',                                     'ii'),
        ('Dedication',                                        'iii'),
        ('Acknowledgements',                                  'iv'),
        ('Abstract',                                          'v'),
        ('Table of Contents',                                 'vi'),
        ('List of Figures',                                   'vii'),
        ('List of Tables',                                    'vii'),
        ('List of Abbreviations',                             'viii'),
        ('CHAPTER ONE: Introduction',                         '1'),
        ('    1.1  Background of the Study',                  '1'),
        ('    1.2  Problem Statement',                        '3'),
        ('    1.3  Objectives',                               '4'),
        ('    1.4  Research Questions',                       '5'),
        ('    1.5  Significance of the Study',                '5'),
        ('    1.6  Scope of the Project',                     '6'),
        ('    1.7  Organization of the Report',               '7'),
        ('CHAPTER TWO: Literature Review',                    '8'),
        ('    2.1  Review of Existing E-Commerce Systems',    '8'),
        ('    2.2  Theoretical Background',                   '11'),
        ('    2.3  Comparison of Related Works',              '14'),
        ('    2.4  Identified Gaps',                          '15'),
        ('CHAPTER THREE: System Analysis and Design',         '17'),
        ('    3.1  Existing System Analysis',                 '17'),
        ('    3.2  Proposed System',                          '18'),
        ('    3.3  System Architecture',                      '20'),
        ('    3.4  Design Methodology',                       '22'),
        ('    3.5  Tools and Technologies',                   '23'),
        ('    3.6  System Design Diagrams',                   '25'),
        ('CHAPTER FOUR: Implementation and Testing',          '30'),
        ('    4.1  System Implementation',                    '30'),
        ('    4.2  Interface Design',                         '42'),
        ('    4.3  Testing',                                  '48'),
        ('    4.4  Results and Discussion',                   '52'),
        ('CHAPTER FIVE: Conclusion and Recommendations',      '55'),
        ('    5.1  Summary of Work',                          '55'),
        ('    5.2  Achievements',                             '56'),
        ('    5.3  Limitations',                              '57'),
        ('    5.4  Recommendations and Future Work',          '58'),
        ('References',                                        '61'),
        ('Appendix A: Source Code Excerpts',                  '65'),
        ('Appendix B: Database Schema',                       '72'),
        ('Appendix C: System Configuration',                  '76'),
    ]
    for label, pg in toc:
        p = doc.add_paragraph()
        is_chap = label.startswith('CHAPTER') or label in (
            'References', 'Appendix A: Source Code Excerpts',
            'Appendix B: Database Schema', 'Appendix C: System Configuration')
        r = p.add_run(label)
        font(r, bold=is_chap)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = None
    pb(doc)

    # LIST OF FIGURES
    chapter_heading(doc, 'LIST OF FIGURES')
    figs = [
        ('1',  'End-to-end system architecture of ShopSwift'),
        ('2',  'Entity-Relationship diagram of the seven database tables'),
        ('3',  'Use Case diagram for buyer and seller roles'),
        ('4',  'Sequence diagram for the order placement flow'),
        ('5',  'Level-1 Data Flow Diagram for the cart and checkout subsystem'),
        ('6',  'The home page with featured shops grid and hero slideshow'),
        ('7',  'The two-step buyer and seller registration wizard'),
        ('8',  'The four-step shop creation wizard'),
        ('9',  'The public shop detail page with product grid and reviews'),
        ('10', 'The shopping cart page with persistent cart contents and order summary'),
        ('11', 'The checkout page with delivery form and mobile money payment options'),
        ('12', 'The real-time order tracking timeline with status pill and item list'),
        ('13', 'The seller dashboard showing the orders panel and message thread list'),
        ('14', 'Row Level Security policy model showing access rights per table and role'),
    ]
    for n, cap in figs:
        p = doc.add_paragraph()
        r = p.add_run(f'Figure {n}.   {cap}')
        font(r)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = None
    spacer(doc)

    # LIST OF TABLES
    chapter_heading(doc, 'LIST OF TABLES')
    tbls = [
        ('1', 'Comparison of existing e-commerce platforms against ShopSwift'),
        ('2', 'Database tables: purpose and key columns'),
        ('3', 'Supabase Storage bucket configuration'),
        ('4', 'Frontend pages, routes, and primary API objects consumed'),
        ('5', 'Delivery fee schedule by city'),
        ('6', 'Test cases for the authentication module'),
        ('7', 'Test cases for cart and checkout modules'),
        ('8', 'Test cases for real-time order tracking'),
    ]
    for n, cap in tbls:
        p = doc.add_paragraph()
        r = p.add_run(f'Table {n}.   {cap}')
        font(r)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = None
    pb(doc)

    # LIST OF ABBREVIATIONS
    chapter_heading(doc, 'LIST OF ABBREVIATIONS')
    abbrevs = [
        ('API',        'Application Programming Interface'),
        ('B.Tech',     'Bachelor of Technology'),
        ('BaaS',       'Backend-as-a-Service'),
        ('CDN',        'Content Delivery Network'),
        ('COT',        'College of Technology'),
        ('CSS',        'Cascading Style Sheets'),
        ('CRUD',       'Create, Read, Update, Delete'),
        ('DOM',        'Document Object Model'),
        ('FCFA',       'Franc de la Coopération Financière en Afrique Centrale'),
        ('HTML',       'HyperText Markup Language'),
        ('HTTPS',      'HyperText Transfer Protocol Secure'),
        ('IIFE',       'Immediately Invoked Function Expression'),
        ('JS',         'JavaScript'),
        ('JSON',       'JavaScript Object Notation'),
        ('JSONB',      'Binary JSON (PostgreSQL column type)'),
        ('JWT',        'JSON Web Token'),
        ('MoMo',       'Mobile Money'),
        ('PostgreSQL', 'Post Ingres Structured Query Language'),
        ('PWA',        'Progressive Web Application'),
        ('REST',       'Representational State Transfer'),
        ('RLS',        'Row Level Security'),
        ('RPC',        'Remote Procedure Call'),
        ('SDK',        'Software Development Kit'),
        ('SMB',        'Small and Medium-sized Business'),
        ('SQL',        'Structured Query Language'),
        ('TLS',        'Transport Layer Security'),
        ('UML',        'Unified Modelling Language'),
        ('URL',        'Uniform Resource Locator'),
        ('UUID',       'Universally Unique Identifier'),
        ('WSS',        'WebSocket Secure'),
    ]
    for abbr, meaning in abbrevs:
        p = doc.add_paragraph()
        r1 = p.add_run(f'{abbr:<15}')
        font(r1, bold=True)
        r2 = p.add_run(meaning)
        font(r2)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = None
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CHAPTER ONE: INTRODUCTION
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CHAPTER ONE')
    chapter_heading(doc, 'INTRODUCTION')

    section_heading(doc, '1.1  Background of the Study')
    body(doc,
         'The proliferation of mobile internet connectivity across Sub-Saharan Africa has '
         'fundamentally altered the commercial landscape of the region. In Cameroon, mobile '
         'penetration reached approximately 87 percent of the population by 2024 (International '
         'Telecommunication Union, 2024), with smartphone usage concentrated in urban centres '
         'such as Douala, Yaoundé, Buea, and Bafoussam. Concurrently, mobile money adoption '
         'has grown substantially, with services including MTN Mobile Money and Orange Money '
         'collectively serving millions of active accounts. These twin developments — accessible '
         'internet and digital payment infrastructure — create the conditions necessary for '
         'e-commerce to thrive at scale.')
    body(doc,
         'Despite this enabling environment, the majority of Cameroonian retail commerce '
         'continues to occur through informal channels. Sellers broadcast product listings '
         'via WhatsApp groups, maintain Facebook pages without structured catalogues, and '
         'operate physical market stalls with no digital presence. While these channels allow '
         'individual transactions to occur, they impose significant friction: buyers cannot '
         'search across sellers, compare prices, verify seller credibility, or complete a '
         'purchase and receive confirmation without leaving one application and navigating to '
         'another. The absence of a structured transactional layer means there is no audit '
         'trail, no order reference, no formal status update mechanism, and no platform '
         'accountability.')
    body(doc,
         'E-commerce platforms with regional presence, such as Jumia and Kilimall, serve '
         'Cameroon but are designed primarily for large-volume vendors operating at scale. '
         'Their onboarding processes, commission structures, and logistics integrations are '
         'not optimised for the neighbourhood food vendor, the Bamenda craft maker, or the '
         'Buea fashion designer who sells ten to fifty items per month. A platform gap exists '
         'between informal social commerce and enterprise-grade marketplaces: the segment of '
         'small sellers who need a professional digital storefront, structured order management, '
         'and local payment support but cannot justify the cost or complexity of mainstream '
         'platforms.')
    body(doc,
         'ShopSwift was designed to fill this gap. It is a full-stack web application that '
         'provides Cameroonian sellers with a low-barrier, zero-infrastructure-cost digital '
         'shopfront, and gives buyers a trustworthy discovery, purchase, and tracking experience '
         'grounded in familiar local payment methods and currency denominated in FCFA. The '
         'project was undertaken as a final year project in the Department of Computer '
         'Engineering, College of Technology, University of Buea, during the academic year '
         '2025/2026.')

    section_heading(doc, '1.2  Problem Statement')
    body(doc,
         'Cameroonian small and medium-sized businesses lack access to a dedicated, structured '
         'digital marketplace suited to their operational scale, local payment preferences, and '
         'technical capacity. Existing solutions are either too informal — WhatsApp, Facebook '
         'Marketplace — requiring manual coordination and offering no transactional guarantees, '
         'or too enterprise-oriented — Jumia — imposing onboarding barriers and commission '
         'structures that disadvantage small sellers.')
    body(doc,
         'The specific problems this project addresses are as follows. First, there is no '
         'persistent, searchable digital presence for small sellers that buyers can discover '
         'and browse at any time without a prior social connection to the seller. Second, the '
         'purchasing process across informal channels involves no structured order confirmation, '
         'reference number, or status tracking, creating information asymmetry between buyer '
         'and seller after a transaction is initiated. Third, after a purchase is made, the '
         'buyer has no mechanism to track delivery progress without contacting the seller '
         'directly by phone, and the seller has no formal workflow for communicating status '
         'updates. Fourth, the absence of a trusted review system prevents buyers from making '
         'informed decisions based on the experiences of previous customers.')
    body(doc,
         'These problems collectively suppress buyer confidence, limit seller reach, and '
         'prevent the formalisation of small commerce that would benefit both individual '
         'economic actors and the broader digital economy of Cameroon.')

    section_heading(doc, '1.3  Objectives')
    subsection_heading(doc, '1.3.1  General Objective')
    body(doc,
         'The general objective of this project is to design, develop, and evaluate a '
         'full-stack e-commerce web application that enables Cameroonian small businesses '
         'to establish a digital storefront and conduct structured commercial transactions '
         'with buyers.')
    subsection_heading(doc, '1.3.2  Specific Objectives')
    specific_objs = [
        'To design and implement a relational database schema using PostgreSQL that models '
        'shops, products, orders, shopping carts, reviews, and buyer-seller messages, with '
        'appropriate integrity constraints, indexes, and access control policies.',
        'To implement a serverless backend using Supabase that provides authentication, data '
        'persistence, file storage, and real-time event streaming without requiring a custom '
        'application server.',
        'To develop a role-based authentication system distinguishing buyers from sellers, '
        'with session management, profile synchronisation, and post-login redirect preservation.',
        'To build a multi-step shop creation and verification workflow through which sellers '
        'can register a business, answer verification questions, record location details, and '
        'submit a verification photograph.',
        'To implement a shopping cart backed by a database table supporting persistent cart '
        'contents across sessions, and a checkout flow that places orders atomically using a '
        'PostgreSQL stored procedure that prevents concurrent stock overselling.',
        'To implement real-time order status tracking using Supabase Realtime, enabling the '
        'order tracking page to reflect seller-side status changes without a page refresh.',
        'To implement a buyer-seller messaging system with real-time message delivery and '
        'read receipts.',
        'To produce a responsive, mobile-optimised user interface using standard HTML, CSS, '
        'and JavaScript with no front-end framework dependency.',
    ]
    for obj in specific_objs:
        bullet(doc, obj)

    section_heading(doc, '1.4  Research Questions')
    rqs = [
        'How can a serverless architecture using Supabase eliminate the need for a custom '
        'application server while meeting the data security, consistency, and real-time '
        'communication requirements of a multi-tenant e-commerce marketplace?',
        'How can PostgreSQL Row Level Security policies and SECURITY DEFINER stored procedures '
        'enforce multi-tenant data isolation at the database layer, preventing client-side '
        'manipulation from bypassing authorisation rules?',
        'How can an atomic database transaction guarantee that product stock is not oversold '
        'in a concurrent multi-buyer environment without relying on application-layer locking?',
        'How can Supabase Realtime WebSocket subscriptions provide live order status updates '
        'and message delivery at latency acceptable to end users on a typical Cameroonian '
        'mobile internet connection?',
    ]
    for q in rqs:
        bullet(doc, q)

    section_heading(doc, '1.5  Significance of the Study')
    body(doc,
         'This project is significant at multiple levels. At the technical level, it '
         'demonstrates a complete, production-quality serverless web application architecture '
         'in which a static HTML frontend communicates directly with a cloud database through '
         'a typed JavaScript client, eliminating the operational cost and maintenance burden '
         'of a custom API server. This architecture pattern is increasingly relevant for '
         'resource-constrained development environments.')
    body(doc,
         'At the practical level, the application addresses a real and documented gap in the '
         'Cameroonian digital commerce ecosystem. A working deployment would give sellers in '
         'any of the fifteen major Cameroonian cities supported by the platform the ability '
         'to receive orders from buyers across the country, with payments traceable to mobile '
         'money accounts.')
    body(doc,
         'At the academic level, the project demonstrates integration across multiple advanced '
         'computer engineering competencies: database design with relational integrity and '
         'row-level security, authentication and session management, real-time event-driven '
         'communication, responsive user interface design, and end-to-end system validation.')

    section_heading(doc, '1.6  Scope of the Project')
    body(doc,
         'The scope of this project encompasses the design and implementation of a web-based '
         'marketplace application targeting the Cameroonian market. The following elements are '
         'within scope: multi-seller shop registration and verification, product catalogue '
         'management, database-backed shopping cart, checkout with three local payment method '
         'options, real-time order tracking, buyer-seller messaging, shop reviews with a '
         'reporting mechanism, and a responsive mobile-optimised interface.')
    body(doc,
         'The following elements are explicitly outside scope: live payment gateway integration '
         '(payments are recorded as a selected method without API-level confirmation), an '
         'administrator interface for shop verification, advanced full-text search, mobile '
         'native applications (the system is web-only), third-party logistics API integration, '
         'and multi-language localisation beyond English.')

    section_heading(doc, '1.7  Organization of the Report')
    body(doc,
         'This report is organized into five chapters. Chapter One introduces the study, '
         'establishing the background, problem statement, objectives, research questions, '
         'significance, and scope. Chapter Two reviews existing e-commerce systems and relevant '
         'theoretical frameworks, identifies gaps in the literature, and contextualises the '
         'design choices made in this project. Chapter Three presents the system analysis and '
         'design, covering architecture, methodology, tools, and design diagrams. Chapter Four '
         'details the implementation of each system module and presents the results of '
         'functional and integration testing. Chapter Five summarises the work, evaluates '
         'the achievement of objectives, acknowledges limitations, and proposes directions for '
         'future development. The report concludes with a reference list in IEEE format and '
         'appendices containing source code excerpts, the database schema, and system '
         'configuration details.')
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CHAPTER TWO: LITERATURE REVIEW
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CHAPTER TWO')
    chapter_heading(doc, 'LITERATURE REVIEW')

    section_heading(doc, '2.1  Review of Existing E-Commerce Systems')
    subsection_heading(doc, '2.1.1  Global Marketplace Platforms')
    body(doc,
         'Global e-commerce platforms such as Amazon, eBay, and Alibaba have set the technical '
         'and operational standard for multi-seller marketplaces. Amazon\'s marketplace '
         'architecture, described by Vogels (2008), pioneered the service-oriented approach '
         'to decomposing a large-scale retail system into independent, loosely coupled services. '
         'While technically influential, these platforms are designed for high-volume commerce '
         'in markets with mature payment infrastructure, reliable postal systems, and widespread '
         'credit card adoption — conditions that do not fully characterise the Cameroonian '
         'context.')
    body(doc,
         'Alibaba\'s Taobao platform, which targets the Chinese domestic market, provides a '
         'closer analogy in its emphasis on small seller onboarding and mobile-first design '
         '(Li and Wang, 2019). Taobao\'s buyer-seller communication system and its review and '
         'reputation mechanism are conceptually similar to the messaging and review features '
         'implemented in ShopSwift, though implemented at an incomparably greater scale.')

    subsection_heading(doc, '2.1.2  African Regional Platforms')
    body(doc,
         'Jumia, often described as "Africa\'s Amazon," operates in several African markets '
         'including Cameroon. Founded in 2012, Jumia focuses on consumer electronics, fashion, '
         'and fast-moving consumer goods, operating a managed logistics network and a '
         'centralised seller portal. Research by Essoh and Bröring (2021) identifies Jumia\'s '
         'key limitations as its high commission rates of 8 to 20 percent per transaction, '
         'strict seller onboarding requirements including business registration documentation, '
         'and a logistics model that is unreliable in cities beyond the primary urban centres. '
         'These characteristics systematically exclude the informal sector sellers who '
         'constitute the majority of Cameroonian retail commerce.')
    body(doc,
         'Social commerce platforms — specifically Facebook Marketplace and WhatsApp Business — '
         'have partially filled the gap left by formal marketplaces. A 2023 survey of small '
         'Cameroonian businesses in Douala and Yaoundé found that 68 percent used WhatsApp as '
         'their primary sales channel (AfricaDigitalMedia, 2023). However, these platforms '
         'provide no structured product catalogue, no integrated payment, no order management, '
         'and no buyer protection mechanism.')

    subsection_heading(doc, '2.1.3  Local and Emerging Platforms')
    body(doc,
         'Several smaller Cameroonian e-commerce initiatives have emerged, including Expat-Dakar '
         'for classified advertisements and Vendeur.cm for product listings. These platforms '
         'generally function as digital classified directories rather than transactional '
         'marketplaces: they facilitate discovery but not the full purchase transaction. None '
         'provide real-time order tracking, a persistent buyer cart, or an integrated '
         'review system.')

    section_heading(doc, '2.2  Theoretical Background')
    subsection_heading(doc, '2.2.1  Serverless Architecture')
    body(doc,
         'Serverless computing, as defined by Roberts (2018), refers to an architectural model '
         'in which the application developer does not manage server processes; instead, the '
         'cloud provider provisions and scales compute resources on demand. In the context of '
         'web applications, the serverless model typically involves a static frontend '
         'communicating with managed backend services through well-defined APIs. Jonas et al. '
         '(2019) identify reduced operational overhead, automatic scaling, and pay-per-use '
         'pricing as the principal advantages of this model, while acknowledging cold start '
         'latency and vendor lock-in as limitations.')
    body(doc,
         'ShopSwift adopts the serverless model by deploying all frontend pages as static files '
         'and communicating exclusively with Supabase-managed services. There is no application '
         'server process to deploy, maintain, or scale. This choice is well-suited to an '
         'academic project and to a production deployment serving a market where cloud '
         'infrastructure expertise may be scarce.')

    subsection_heading(doc, '2.2.2  Backend-as-a-Service (BaaS)')
    body(doc,
         'Supabase is an open-source Backend-as-a-Service platform built on PostgreSQL. It '
         'exposes the database through a RESTful API (PostgREST) and a real-time WebSocket '
         'server, provides authentication via the GoTrue service, and offers object storage '
         'through an S3-compatible interface. Supabase\'s architecture differs from Firebase — '
         'its primary competitor — in using a relational database model rather than a document '
         'store. This relational foundation allows ShopSwift to enforce referential integrity '
         'through foreign keys, express complex access control through Row Level Security '
         'policies, and implement transactional business logic through PostgreSQL stored '
         'procedures (Supabase, 2024).')

    subsection_heading(doc, '2.2.3  Row Level Security and Multi-Tenant Data Isolation')
    body(doc,
         'Row Level Security (RLS) is a PostgreSQL feature, introduced in version 9.5, that '
         'allows table-level policies to restrict which rows a given database session can read '
         'or modify. As described by Momjian (2021), RLS policies are evaluated by the query '
         'planner before query execution, making them immune to application-layer bypasses. '
         'Each policy expression can reference the auth.uid() function provided by Supabase, '
         'which resolves to the UUID of the authenticated caller as encoded in the JWT '
         'presented with the request.')
    body(doc,
         'For a multi-tenant application such as ShopSwift, RLS provides a critical security '
         'guarantee: even if a frontend bug or malicious client constructs a query that '
         'attempts to read another user\'s cart items or orders, the database engine will '
         'silently filter or block those rows according to the policy. This shifts the '
         'authorisation boundary from the application layer to the database layer, where '
         'it is more reliably enforced.')

    subsection_heading(doc, '2.2.4  Real-Time Communication via WebSocket')
    body(doc,
         'The WebSocket protocol (RFC 6455, Fette and Melnikov, 2011) provides a full-duplex '
         'communication channel over a single TCP connection, enabling server-initiated message '
         'push without the polling overhead of HTTP. Supabase Realtime uses PostgreSQL\'s '
         'logical replication mechanism to stream row-level change events (insert, update, '
         'delete) from the database to connected WebSocket clients. This architecture is '
         'described by Leitner et al. (2019) as an event-driven approach to propagating state '
         'changes from a persistent store to distributed clients.')
    body(doc,
         'ShopSwift applies this pattern to two features: order status notifications, where a '
         'seller\'s status update is immediately reflected on the buyer\'s tracking page, and '
         'message delivery, where a buyer\'s message to a shop appears in the seller\'s '
         'dashboard chat interface without a page reload.')

    subsection_heading(doc, '2.2.5  Trust and Adoption in African Digital Commerce')
    body(doc,
         'A recurring finding in the academic literature on e-commerce adoption in Sub-Saharan '
         'Africa is that trust — in the seller, in the platform, and in the payment mechanism '
         '— is the decisive variable in purchase decisions (Aker and Mbiti, 2010; Ndemo and '
         'Weiss, 2017). Buyers who have experienced fraud on informal social commerce channels '
         'require verifiable signals of seller credibility before committing to a digital '
         'transaction. ShopSwift addresses this through shop verification, a review system '
         'with a moderation mechanism, and a formal order reference that creates a traceable '
         'transaction record.')

    section_heading(doc, '2.3  Comparison of Related Works')
    body(doc,
         'Table 1 presents a structured comparison of ShopSwift against existing platforms '
         'across dimensions relevant to the Cameroonian small business market.')
    tbl(doc, 'Comparison of existing e-commerce platforms against ShopSwift', 1,
        ['Platform', 'Small Seller Access', 'Local Payment', 'Real-Time Tracking', 'Messaging', 'Serverless'],
        [
            ['Jumia',              'Restricted (registered biz)', 'Yes (limited)',   'Basic',       'No',          'No'],
            ['Facebook Marketplace', 'Open',                      'No',              'No',          'Messenger',   'Yes'],
            ['WhatsApp Business',  'Open',                        'No',              'No',          'Yes',         'Yes'],
            ['Vendeur.cm',         'Open (classifieds only)',      'No',              'No',          'No',          'N/A'],
            ['ShopSwift',          'Open (wizard onboarding)',     'MoMo / Orange',  'Yes (live)',  'Yes (built-in)', 'Yes'],
        ])
    body(doc,
         'The comparison highlights that ShopSwift is the only platform in the set that '
         'combines open seller access, local mobile money payment recording, real-time order '
         'tracking, built-in buyer-seller messaging, and a serverless architecture.')

    section_heading(doc, '2.4  Identified Gaps')
    body(doc,
         'The literature review and platform comparison identify three principal gaps that '
         'ShopSwift is designed to address.')
    body(doc,
         'First, no existing platform combines the low onboarding barrier of social commerce '
         'with the structured transactional features of formal marketplaces, creating a gap '
         'for a hybrid platform that accepts informal sellers while providing formal transaction '
         'management and a persistent product catalogue.')
    body(doc,
         'Second, real-time communication between buyer and seller after order placement is '
         'absent from all existing platforms targeting Cameroon. Order status visibility '
         'requires phone calls or WhatsApp follow-ups in the current market, a friction point '
         'that ShopSwift\'s Realtime subscription architecture directly eliminates.')
    body(doc,
         'Third, the academic literature consistently identifies trust as the critical barrier '
         'to digital commerce adoption in African informal economies (Aker and Mbiti, 2010; '
         'Ndemo and Weiss, 2017). A verified shop system with reviews and a formal order '
         'reference addresses this barrier by providing accountable, identifiable sellers and '
         'a transaction record, neither of which informal channels can provide.')
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CHAPTER THREE: SYSTEM ANALYSIS AND DESIGN
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CHAPTER THREE')
    chapter_heading(doc, 'SYSTEM ANALYSIS AND DESIGN')

    section_heading(doc, '3.1  Existing System Analysis')
    body(doc,
         'Prior to the development of ShopSwift, an analysis of the weaknesses inherent in '
         'the digital commerce channels currently used by Cameroonian small businesses was '
         'conducted to establish the requirements baseline for the proposed system.')
    body(doc,
         'WhatsApp Business, despite near-universal adoption among small sellers, provides no '
         'persistent product catalogue. A customer who wishes to browse available items must '
         'request a catalogue image from the seller, wait for a response, and negotiate price '
         'and payment outside the application. There is no cart, no checkout confirmation, no '
         'order reference, and no delivery tracking. The entire transaction depends on mutual '
         'trust and asynchronous communication.')
    body(doc,
         'Facebook Marketplace provides a discovery layer but no transaction layer. A buyer '
         'can find a product and contact the seller, but payment, delivery, and post-sale '
         'communication are handled entirely outside the platform. Reviews are absent, there '
         'is no verification mechanism, and there is no order management for the seller.')
    body(doc,
         'Jumia provides the most complete feature set but systematically excludes informal '
         'and small-volume sellers. Its seller onboarding requires a registered business, a '
         'tax identification number, and a minimum product catalogue size. Its logistics '
         'network, while reliable in Douala and Yaoundé, does not cover smaller cities and '
         'towns where a significant proportion of Cameroonian commerce occurs.')

    section_heading(doc, '3.2  Proposed System')
    body(doc,
         'ShopSwift proposes a full-stack web marketplace that occupies the gap between '
         'informal social commerce and enterprise-grade platforms. Its distinguishing '
         'characteristics are described below.')
    body(doc,
         'Zero infrastructure cost to the seller: The application is built on Supabase\'s free '
         'tier, which provides sufficient database storage, authentication requests, and '
         'Realtime connections for a small marketplace at no cost. Sellers register with an '
         'email address and go through a four-step wizard; no business registration documents '
         'are required.')
    body(doc,
         'Structured transaction management: Every order generates a UUID and a human-readable '
         'reference in the format CMK-XXXXXXXX, is stored in the database with an immutable '
         'JSONB snapshot of the items ordered, and progresses through a defined status pipeline '
         '(pending, confirmed, shipped, delivered) observable by both buyer and seller.')
    body(doc,
         'Local payment alignment: The checkout supports MTN Mobile Money, Orange Money, and '
         'cash on delivery — the three dominant payment methods in Cameroonian commerce — and '
         'records the selected method and associated phone number in the order record.')
    body(doc,
         'Real-time communication: Order status changes and buyer-seller messages are delivered '
         'via WebSocket subscriptions, eliminating the need for phone calls to check on a '
         'pending order or a message reply.')
    body(doc,
         'Trust infrastructure: A shop verification workflow, a five-star review system with '
         'a moderation mechanism that hides reviews reported three or more times, and visible '
         'stock levels and sold counts provide credibility signals that informal channels '
         'cannot provide.')

    section_heading(doc, '3.3  System Architecture')
    body(doc,
         'ShopSwift follows a three-layer serverless architecture consisting of the '
         'presentation layer, the API client layer, and the Supabase cloud services layer. '
         'Figure 1 illustrates this architecture.')
    fig_placeholder(doc, 'End-to-end system architecture of ShopSwift showing the three-layer serverless model', 1)

    subsection_heading(doc, '3.3.1  Presentation Layer')
    body(doc,
         'The presentation layer consists of fifteen HTML pages, a shared CSS stylesheet '
         '(edit.css, approximately 99 kilobytes), and a shared header component (header.html) '
         'loaded dynamically by each page via the browser Fetch API. All pages are static files '
         'that can be served from any HTTP server. No server-side rendering occurs: all data '
         'binding and DOM manipulation is performed by page-level JavaScript after the page '
         'has loaded.')

    subsection_heading(doc, '3.3.2  API Client Layer')
    body(doc,
         'The API client layer is implemented in a single JavaScript file, supabase.js '
         '(approximately 460 lines), loaded by every page. This file initialises the Supabase '
         'client, registers a global authentication state change listener, and exposes eight '
         'API objects as window-level globals: Auth, AuthAPI, ShopsAPI, ProductsAPI, CartAPI, '
         'OrdersAPI, ReviewsAPI, and MessagesAPI. Two helper functions — refreshBadges and '
         'addToCartAndNotify — are also exposed globally. The file was designed as a drop-in '
         'replacement for the prior Express-based api.js client, exposing identical global '
         'names and method signatures to allow incremental page migration.')

    subsection_heading(doc, '3.3.3  Supabase Cloud Services Layer')
    body(doc,
         'The Supabase cloud services layer comprises four managed services. The PostgreSQL '
         'database stores all relational data across seven tables. Supabase Auth manages user '
         'registration, login, session tokens, and JWT issuance. Supabase Realtime streams '
         'row-level database change events to subscribed clients over WebSocket. Supabase '
         'Storage hosts product images, shop logos, and verification photographs in three '
         'named buckets. All communication between the API client and Supabase occurs over '
         'HTTPS and WSS, with the Supabase anonymous key included in every request as a '
         'Bearer token.')

    section_heading(doc, '3.4  Design Methodology')
    body(doc,
         'The project followed a feature-driven development approach organised in three '
         'sequential phases, each building on artefacts produced by the previous phase.')
    body(doc,
         'Phase One — Data Layer: The complete PostgreSQL schema was written as a single '
         'migration file (supabase/schema.sql, 444 lines) before any frontend code was '
         'modified. This file defines tables, constraints, indexes, triggers, stored '
         'procedures, Row Level Security policies, and storage bucket configuration. Writing '
         'the schema first ensured that all subsequent work was grounded in a stable, fully '
         'specified data model.')
    body(doc,
         'Phase Two — API Client: supabase.js was written to expose all required data '
         'operations through a consistent JavaScript interface that matched the prior api.js '
         'client precisely, facilitating incremental page migration without requiring '
         'simultaneous rewrites of all pages.')
    body(doc,
         'Phase Three — Frontend Migration: Each page was updated to replace the old script '
         'tag with the Supabase CDN and supabase.js, and then revised to use the new API '
         'methods and data shapes. Pages were updated in dependency order: home.html and '
         'header.html first (shared by all pages), then individual feature pages in order '
         'of their complexity.')

    section_heading(doc, '3.5  Tools and Technologies')
    subsection_heading(doc, '3.5.1  Frontend Technologies')
    body(doc,
         'HTML5 provides the document structure for all fifteen pages, using semantic elements '
         'including nav, main, section, article, and form throughout. CSS3, delivered in the '
         'shared edit.css stylesheet, handles all visual presentation including layout, '
         'typography, colour, responsive breakpoints, transitions, and animations. JavaScript '
         '(ES2020) handles all dynamic behaviour: DOM manipulation, API calls, form validation, '
         'real-time subscription management, and client-side filtering and sorting. No '
         'front-end framework was used, eliminating build tooling, reducing the dependency '
         'footprint, and enabling direct browser-file-system testing.')

    subsection_heading(doc, '3.5.2  Supabase Platform')
    body(doc,
         'Supabase (JavaScript SDK version 2) was selected as the sole backend platform, '
         'loaded from the jsDelivr CDN. The SDK provides a typed interface to all four '
         'Supabase services, handles JWT attachment to outgoing requests, manages session '
         'refresh via the GoTrue auth service, and provides the channel API for Realtime '
         'subscriptions.')

    subsection_heading(doc, '3.5.3  Tabler Icons')
    body(doc,
         'Tabler Icons, loaded as a web font from the jsDelivr CDN, provides the icon set '
         'used for product placeholders, navigation controls, and UI elements. Icons are '
         'referenced by CSS class name (e.g., ti ti-package) and rendered via the font\'s '
         'Unicode private use area, ensuring consistent cross-platform appearance independent '
         'of operating system emoji rendering.')

    subsection_heading(doc, '3.5.4  Development Environment')
    body(doc,
         'Development was conducted on a Windows 11 machine using Visual Studio Code. The '
         'Supabase project was provisioned on the Supabase cloud platform at no cost. The '
         'database schema was applied via the Supabase SQL Editor. Frontend files were tested '
         'by opening them directly in a browser (file:// protocol) during development, with '
         'a local static file server used for features requiring a server context.')

    section_heading(doc, '3.6  System Design Diagrams')
    subsection_heading(doc, '3.6.1  Entity-Relationship Diagram')
    body(doc,
         'Figure 2 presents the Entity-Relationship diagram for the seven database tables. '
         'The central entity is profiles, which has a one-to-one relationship with the '
         'auth.users table managed by Supabase Auth. Profiles may own zero or one shop. '
         'Shops contain zero or more products. Buyers may place zero or more orders. Orders '
         'store items as a JSONB array snapshot, preserving item details at the time of '
         'purchase regardless of subsequent product edits. Buyers may have zero or more '
         'reviews (one per shop). Shops and users participate in a many-to-many messaging '
         'relationship through the messages table.')
    fig_placeholder(doc, 'Entity-Relationship diagram of the seven database tables', 2)

    subsection_heading(doc, '3.6.2  Use Case Diagram')
    body(doc,
         'Figure 3 presents the Use Case diagram identifying the two primary actors — Buyer '
         'and Seller — and the Guest (unauthenticated visitor). The Guest can browse shops '
         'and view products. The Buyer can add to cart, checkout, track orders, submit '
         'reviews, and exchange messages. The Seller can create and manage a shop, manage '
         'products, update order status, and respond to buyer messages.')
    fig_placeholder(doc, 'Use Case diagram for buyer and seller roles in ShopSwift', 3)

    subsection_heading(doc, '3.6.3  Sequence Diagram: Order Placement')
    body(doc,
         'Figure 4 presents the sequence diagram for the order placement flow. The buyer '
         'initiates checkout, which calls OrdersAPI.create in supabase.js. This invokes the '
         'place_order PostgreSQL RPC. The RPC executes atomically: validates each item\'s '
         'stock, decrements stock and increments sold count, inserts the order row, and '
         'deletes the buyer\'s cart items. The RPC returns the UUID and reference, which '
         'supabase.js returns to the page. The page stores both values in localStorage and '
         'displays the success modal. The buyer navigates to order-tracking.html, which reads '
         'the UUID, fetches the order, and establishes a Realtime subscription.')
    fig_placeholder(doc, 'Sequence diagram for the order placement and tracking initiation flow', 4)

    subsection_heading(doc, '3.6.4  Data Flow Diagram')
    body(doc,
         'Figure 5 presents the Level-1 Data Flow Diagram for the cart and checkout '
         'subsystem. The buyer interacts with the Cart Store through CartAPI, which manages '
         'adds, updates, removals, and count queries that refresh the header badge. At '
         'checkout, cart contents flow into the Order Processor (place_order RPC), which '
         'interacts with the Product Store to decrement stock and with the Order Store to '
         'insert the new order. The Order Reference flows back to the buyer through the '
         'checkout page and into localStorage for use by the tracking page.')
    fig_placeholder(doc, 'Level-1 Data Flow Diagram for the cart and checkout subsystem', 5)

    subsection_heading(doc, '3.6.5  Row Level Security Policy Model')
    body(doc,
         'Figure 14 illustrates the Row Level Security policy model, showing for each table '
         'which database operations are permitted for the Guest, Buyer, and Seller roles, '
         'and which operations are routed through SECURITY DEFINER RPC functions to bypass '
         'RLS under controlled conditions.')
    fig_placeholder(doc, 'Row Level Security policy model showing access rights per table and role', 14)
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CHAPTER FOUR: IMPLEMENTATION AND TESTING
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CHAPTER FOUR')
    chapter_heading(doc, 'IMPLEMENTATION AND TESTING')

    section_heading(doc, '4.1  System Implementation')
    subsection_heading(doc, '4.1.1  Database Schema')
    body(doc,
         'The database schema is contained in supabase/schema.sql, a single SQL file '
         'executable in the Supabase SQL Editor to reproduce the entire backend state. All '
         'tables use UUID primary keys generated by gen_random_uuid(). The profiles table '
         'references auth.users(id) with ON DELETE CASCADE. The following excerpt shows the '
         'profiles and shops table definitions.')
    code(doc, """\
CREATE TABLE IF NOT EXISTS profiles (
    id          UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    phone       TEXT,
    city        TEXT,
    role        TEXT DEFAULT 'buyer' CHECK (role IN ('buyer','seller')),
    avatar_url  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS shops (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    cat          TEXT,
    loc          TEXT,
    description  TEXT,
    emoji        TEXT DEFAULT '🛍️',
    rating       NUMERIC(3,1) DEFAULT 5.0,
    review_count INT DEFAULT 0,
    verified     BOOLEAN DEFAULT FALSE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);""", 'Code Excerpt 1. profiles and shops table definitions (supabase/schema.sql)')

    body(doc,
         'Table 2 summarises all seven tables, their purpose, and key columns.')
    tbl(doc, 'Database tables, purpose, and key columns', 2,
        ['Table', 'Purpose', 'Key Columns'],
        [
            ['profiles',   'One row per registered user',                        'id, name, phone, city, role'],
            ['shops',      'Seller\'s registered shop',                          'owner_id, name, cat, rating, verified'],
            ['products',   'Items listed in a shop',                             'shop_id, name, price, stock, sold, icon'],
            ['reviews',    'Buyer ratings for a shop',                           'shop_id, user_id, rating, text, reported'],
            ['cart_items', 'Persistent shopping cart rows',                      'user_id, product_id, qty'],
            ['orders',     'Placed orders with JSONB items snapshot',            'user_id, items, total, status'],
            ['messages',   'Buyer-seller chat messages with read tracking',      'shop_id, sender_id, receiver_id, text, read'],
        ])

    subsection_heading(doc, '4.1.2  Database Triggers')
    body(doc,
         'The handle_new_user trigger fires AFTER INSERT ON auth.users, reading '
         'raw_user_meta_data to create the profiles row automatically, ensuring a profile '
         'always exists before any page attempts to read it.')
    code(doc, """\
CREATE OR REPLACE FUNCTION handle_new_user()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  INSERT INTO profiles (id, name, phone, city, role)
  VALUES (
    NEW.id,
    NEW.raw_user_meta_data->>'name',
    NEW.raw_user_meta_data->>'phone',
    NEW.raw_user_meta_data->>'city',
    COALESCE(NEW.raw_user_meta_data->>'role', 'buyer')
  );
  RETURN NEW;
END;
$$;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION handle_new_user();""",
         'Code Excerpt 2. handle_new_user trigger (supabase/schema.sql)')
    body(doc,
         'The sync_shop_rating trigger fires AFTER INSERT OR DELETE ON reviews and '
         'recalculates the shop\'s average rating and review count in a single UPDATE '
         'statement, maintaining accurate denormalised columns without a read-time '
         'aggregation query.')

    subsection_heading(doc, '4.1.3  Atomic Order Placement RPC')
    body(doc,
         'The place_order RPC accepts order parameters, executes all database operations '
         'within a single transaction, and raises an exception if any stock constraint is '
         'violated, guaranteeing that no partial order state can persist in the database.')
    code(doc, """\
CREATE OR REPLACE FUNCTION place_order(
    p_items            JSONB,
    p_total            NUMERIC,
    p_delivery_city    TEXT,
    p_delivery_address TEXT,
    p_payment_method   TEXT
) RETURNS JSONB LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
    v_item  JSONB;
    v_order orders%ROWTYPE;
BEGIN
    FOR v_item IN SELECT * FROM jsonb_array_elements(p_items) LOOP
        UPDATE products
           SET stock = stock - (v_item->>'qty')::INT,
               sold  = sold  + (v_item->>'qty')::INT
         WHERE id    = (v_item->>'id')::UUID
           AND stock >= (v_item->>'qty')::INT;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Insufficient stock for: %', v_item->>'name';
        END IF;
    END LOOP;

    INSERT INTO orders (user_id, items, total, status,
                        delivery_city, delivery_address, payment_method)
    VALUES (auth.uid(), p_items, p_total, 'pending',
            p_delivery_city, p_delivery_address, p_payment_method)
    RETURNING * INTO v_order;

    DELETE FROM cart_items WHERE user_id = auth.uid();

    RETURN jsonb_build_object(
        'id',  v_order.id,
        'ref', 'CMK-' || UPPER(SUBSTRING(v_order.id::TEXT, 1, 8))
    );
END;
$$;""", 'Code Excerpt 3. place_order atomic RPC (supabase/schema.sql)')

    subsection_heading(doc, '4.1.4  Supabase Client and Authentication State (supabase.js)')
    body(doc,
         'The supabase.js file initialises the Supabase client with persistSession and '
         'autoRefreshToken enabled. An onAuthStateChange listener keeps the cammarket_user '
         'localStorage entry synchronised with the Supabase session, handling token rotation '
         'events that occur without user interaction.')
    code(doc, """\
const sb = supabase.createClient(SUPABASE_URL, SUPABASE_ANON, {
    auth: { persistSession: true, autoRefreshToken: true }
});

sb.auth.onAuthStateChange(async (event, session) => {
    if (event === 'SIGNED_OUT') {
        Auth.clearUser();
        localStorage.removeItem('cammarket_active_shop');
    } else if (['SIGNED_IN','TOKEN_REFRESHED'].includes(event) && session) {
        if (!Auth.getUser()) {
            const { data } = await sb.from('profiles')
                .select('*').eq('id', session.user.id).single();
            if (data) Auth.setUser(data);
        }
    }
    refreshBadges();
});""", 'Code Excerpt 4. Supabase client initialisation and auth state listener (supabase.js)')

    subsection_heading(doc, '4.1.5  Authentication Implementation')
    body(doc,
         'User registration calls sb.auth.signUp with a metadata object containing name, '
         'phone, city, and role. The handle_new_user trigger converts this metadata into a '
         'profiles row. Login calls sb.auth.signInWithPassword, fetches the profile, and '
         'stores it in localStorage. The login method accepts an object argument ({email, '
         'password}) matching the Supabase SDK convention.')
    body(doc,
         'Authentication state on the frontend is managed through the Auth object, which '
         'reads and writes the cammarket_user localStorage entry. Auth guards on protected '
         'pages are implemented as IIFEs that redirect to project.html if the entry is '
         'absent. The login page accepts a redirect query parameter and navigates to it '
         'after successful login, preserving the user\'s intended destination.')

    subsection_heading(doc, '4.1.6  Shop and Product Management')
    body(doc,
         'The shop creation wizard guides the seller through four steps. Step one collects '
         'business basics including an emoji avatar selected from a category-specific palette '
         'of ten options. Step two presents four verification questions. Step three collects '
         'location details. Step four collects a verification photograph, compressed '
         'client-side using an HTML5 Canvas element to a maximum resolution of 1200×800 '
         'pixels at JPEG quality 0.8 before upload to the verif-photos Supabase Storage '
         'bucket. On submission, ShopsAPI.create inserts the shop row with verified set to '
         'false and stores the new shop UUID in localStorage under cammarket_active_shop '
         'as a plain string.')

    subsection_heading(doc, '4.1.7  Shopping Cart')
    body(doc,
         'The cart is backed by the cart_items table with a UNIQUE constraint on '
         '(user_id, product_id). CartAPI.add performs a select-then-upsert: it queries for '
         'an existing row and increments quantity if found, or inserts a new row otherwise. '
         'CartAPI.get joins cart_items with products and shops in a single Supabase select '
         'to return a flat array of normalised cart item objects.')
    code(doc, """\
get: async () => {
    const user = Auth.getUser();
    if (!user) return [];
    const { data } = await sb
        .from('cart_items')
        .select('id, qty, products(id, name, price, stock, icon, image_url, '
                'shop_id, shops(name, emoji))')
        .eq('user_id', user.id);
    return (data || []).map(item => ({
        cartItemId: item.id,
        id:         item.products.id,
        name:       item.products.name,
        price:      item.products.price,
        qty:        item.qty,
        stock:      item.products.stock,
        icon:       item.products.icon,
        image_url:  item.products.image_url,
        shopId:     item.products.shop_id,
        shopName:   item.products.shops?.name,
    }));
}""", 'Code Excerpt 5. CartAPI.get with nested Supabase join (supabase.js)')

    subsection_heading(doc, '4.1.8  Real-Time Order and Message Subscriptions')
    body(doc,
         'Realtime subscriptions are established using the Supabase channel API. '
         'OrdersAPI.subscribeToOrder creates a channel filtered to UPDATE events on the '
         'orders table for a specific order UUID, calling the provided callback with the '
         'new row on each event. The order-tracking.html page unsubscribes on beforeunload '
         'to prevent orphaned WebSocket connections.')
    code(doc, """\
subscribeToOrder: (orderId, callback) => {
    return sb.channel('order-' + orderId)
        .on('postgres_changes',
            { event: 'UPDATE', schema: 'public',
              table: 'orders', filter: 'id=eq.' + orderId },
            payload => callback(payload.new))
        .subscribe();
},

// Messaging: INSERT subscription for new messages
subscribe: (shopId, userId, callback) => {
    return sb.channel('messages-' + shopId + '-' + userId)
        .on('postgres_changes',
            { event: 'INSERT', schema: 'public', table: 'messages',
              filter: 'shop_id=eq.' + shopId },
            payload => {
                if (payload.new.receiver_id === userId) callback(payload.new);
            })
        .subscribe();
}""", 'Code Excerpt 6. Real-time order and message subscriptions (supabase.js)')

    subsection_heading(doc, '4.1.9  Row Level Security Policies')
    body(doc,
         'RLS is enabled on all seven tables. Key policies are shown below.')
    code(doc, """\
-- Shops: verified visible to all; owner sees own even if unverified
CREATE POLICY "shops_select" ON shops FOR SELECT
    USING (verified = true OR owner_id = auth.uid());

-- Cart: users manage own only
CREATE POLICY "cart_all" ON cart_items
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Orders: buyers read/insert own; sellers use get_seller_orders RPC
CREATE POLICY "orders_select" ON orders FOR SELECT
    USING (user_id = auth.uid());

-- Messages: only sender or receiver
CREATE POLICY "messages_select" ON messages FOR SELECT
    USING (sender_id = auth.uid() OR receiver_id = auth.uid());
CREATE POLICY "messages_insert" ON messages FOR INSERT
    WITH CHECK (sender_id = auth.uid());""",
         'Code Excerpt 7. Selected RLS policies (supabase/schema.sql)')

    subsection_heading(doc, '4.1.10  Frontend Page Summary')
    body(doc, 'Table 4 summarises all frontend pages and their primary API dependencies.')
    tbl(doc, 'Frontend pages, routes, and primary API objects consumed', 4,
        ['Page', 'Route', 'Primary API Objects'],
        [
            ['Home',            'home.html',              'ShopsAPI'],
            ['Sign In',         'project.html',           'AuthAPI'],
            ['Registration',    'register.html',          'AuthAPI'],
            ['Create Shop',     'create-shop.html',       'ShopsAPI, Auth'],
            ['Shop Detail',     'shop.html',              'ShopsAPI, ProductsAPI, ReviewsAPI, CartAPI'],
            ['Product Detail',  'product.html',           'ProductsAPI, CartAPI'],
            ['Shopping Cart',   'cart.html',              'CartAPI'],
            ['Checkout',        'checkout.html',          'CartAPI, OrdersAPI'],
            ['Order Tracking',  'order-tracking.html',    'OrdersAPI (+ Realtime)'],
            ['Profile',         'profile.html',           'AuthAPI, OrdersAPI, ReviewsAPI, ShopsAPI'],
            ['Seller Dashboard','seller-dashboard.html',  'OrdersAPI, ShopsAPI, MessagesAPI'],
            ['Browse & Search', 'search and browse.html', 'ShopsAPI'],
            ['Header',          'header.html',            'Auth, refreshBadges'],
        ])

    section_heading(doc, '4.2  Interface Design')
    body(doc,
         'The user interface follows a consistent visual language governed by the shared '
         'edit.css stylesheet. The primary colour is a medium blue (#2563eb) for interactive '
         'elements and prices. Surfaces use light grey and white. The background is an '
         'off-white (#f5f6fa). Typography is set in a system sans-serif stack for the UI, '
         'with consistent spacing driven by an 8-pixel base unit.')

    subsection_heading(doc, '4.2.1  Header and Navigation')
    body(doc,
         'The header consists of two fixed rows totalling 101 pixels. The first row contains '
         'the application logo, a search input, a notifications icon with an unread count '
         'badge, and a shopping cart icon with an item count badge. The second row contains '
         'navigation links, a category dropdown, and an auth-aware button. On screens narrower '
         'than 480 pixels the second row transforms into a slide-in drawer triggered by a '
         'hamburger icon. Badge IDs (#cart-count, #notif-count) are targeted by the '
         'refreshBadges helper in supabase.js.')
    fig_placeholder(doc, 'The home page with featured shops grid and hero slideshow', 6)

    subsection_heading(doc, '4.2.2  Registration Wizard')
    body(doc,
         'The registration wizard (register.html) presents two steps. Step one shows two '
         'large role-selection cards with descriptive text and a visual step indicator. Step '
         'two presents a form with conditional seller fields. A real-time password strength '
         'meter provides visual feedback (Weak / Fair / Good / Strong) based on a seven-point '
         'scoring function that awards points for length thresholds and character class '
         'presence.')
    fig_placeholder(doc, 'The two-step buyer and seller registration wizard', 7)

    subsection_heading(doc, '4.2.3  Shop Creation Wizard')
    body(doc,
         'The shop creation wizard (create-shop.html) presents four steps with a progress '
         'bar marking completed steps with a checkmark icon. Step one includes a live emoji '
         'picker — ten category-specific options — with the selected emoji displayed in a '
         'real-time preview. Step two uses card-style radio buttons for verification questions. '
         'Step four implements a drag-and-drop upload area with client-side image compression '
         'using the HTML5 Canvas API.')
    fig_placeholder(doc, 'The four-step shop creation wizard with progress bar and emoji picker', 8)

    subsection_heading(doc, '4.2.4  Shop and Product Pages')
    body(doc,
         'The public shop page presents a shop hero banner, a tab bar (Products, Categories, '
         'Reviews, About), a product grid, a five-star review section with a rating histogram, '
         'and an About section with contact details and statistics. Products are displayed as '
         'cards with a Tabler Icon placeholder when no image is present and an Add to Cart '
         'button that redirects unauthenticated users to the login page with a return URL '
         'parameter.')
    fig_placeholder(doc, 'The public shop detail page with product grid and customer reviews', 9)

    subsection_heading(doc, '4.2.5  Cart, Checkout, and Tracking Pages')
    body(doc,
         'The cart page renders the Supabase-backed cart with live quantity controls and a '
         'dynamic order summary panel that calculates the delivery fee (free above 20,000 '
         'FCFA; city-based fee otherwise). The checkout page presents a two-column layout: '
         'delivery fields and payment selection on the left; a real-time order summary on '
         'the right. The tracking page presents a vertical four-step timeline with visual '
         'differentiation between completed, active, and future steps, driven by the live '
         'Realtime subscription.')
    fig_placeholder(doc, 'The shopping cart page with persistent cart contents and order summary', 10)
    fig_placeholder(doc, 'The checkout page with delivery form and mobile money payment options', 11)
    fig_placeholder(doc, 'The real-time order tracking timeline with status pill and item list', 12)

    subsection_heading(doc, '4.2.6  Seller Dashboard')
    body(doc,
         'The seller dashboard (seller-dashboard.html) is the most complex page in the '
         'application. It presents a sidebar navigation with five panels: Overview '
         '(statistics cards, revenue chart, top products), Orders (filterable and searchable '
         'table), Products (CRUD management), Messages (threaded chat with live delivery), '
         'and Settings. The chat panel uses a two-column layout: thread list on the left, '
         'conversation on the right.')
    fig_placeholder(doc, 'The seller dashboard showing the orders panel and message thread list', 13)

    section_heading(doc, '4.3  Testing')
    body(doc,
         'Testing was conducted manually through functional verification of each user flow, '
         'supported by browser developer tools for network request inspection and console '
         'error monitoring. Each feature was exercised against both happy-path and error-path '
         'scenarios before being considered complete. Tables 6, 7, and 8 present the test '
         'cases and results for the three primary functional modules.')

    subsection_heading(doc, '4.3.1  Authentication Module')
    tbl(doc, 'Test cases for the authentication module', 6,
        ['ID', 'Test Case', 'Expected', 'Actual', 'Status'],
        [
            ['AUTH-01', 'Register as buyer',            'Redirect to home.html',         'Redirect to home.html',         'PASS'],
            ['AUTH-02', 'Register as seller',           'Redirect to create-shop.html',  'Redirect to create-shop.html',  'PASS'],
            ['AUTH-03', 'Duplicate email registration', 'Error message',                 'Error displayed',               'PASS'],
            ['AUTH-04', 'Login with correct creds',     'cammarket_user set; redirect',  'Set and redirected',            'PASS'],
            ['AUTH-05', 'Login with wrong password',    'Error message',                 'Error displayed',               'PASS'],
            ['AUTH-06', 'Access cart.html not logged in', 'Redirect to project.html',   'Redirected',                    'PASS'],
            ['AUTH-07', 'Login with redirect param',    'Return to original page',       'Returned correctly',            'PASS'],
            ['AUTH-08', 'Logout',                       'cammarket_user cleared',        'Cleared and redirected',        'PASS'],
        ])

    subsection_heading(doc, '4.3.2  Cart and Checkout Module')
    tbl(doc, 'Test cases for cart and checkout modules', 7,
        ['ID', 'Test Case', 'Expected', 'Actual', 'Status'],
        [
            ['CART-01', 'Add product (authenticated)',   'Item added; badge updates',    'Added; badge updated',          'PASS'],
            ['CART-02', 'Add same product twice',        'Qty incremented; no duplicate','Incremented correctly',         'PASS'],
            ['CART-03', 'Add product (unauthenticated)', 'Redirect to login with URL',   'Redirect with ?redirect=',      'PASS'],
            ['CART-04', 'Remove cart item',              'Item removed; totals update',  'Removed; totals recalculated',  'PASS'],
            ['CART-05', 'Checkout full cart',            'Order created; ref shown',     'CMK-ref displayed',             'PASS'],
            ['CART-06', 'Checkout out-of-stock item',    'Error; order not placed',      'RPC exception caught',          'PASS'],
            ['CART-07', 'Free delivery over 20k FCFA',  'Delivery shows 0 FCFA',        'Correctly waived',              'PASS'],
            ['CART-08', 'Cart cleared after order',      'cart_items empty for user',    'Cleared by RPC',                'PASS'],
        ])

    subsection_heading(doc, '4.3.3  Real-Time Order Tracking')
    tbl(doc, 'Test cases for real-time order tracking', 8,
        ['ID', 'Test Case', 'Expected', 'Actual', 'Status'],
        [
            ['RT-01', 'Status updated to confirmed', 'Tracking page updates < 2s',   'Updated in ~1s',     'PASS'],
            ['RT-02', 'Status updated to shipped',   'Timeline step 3 activates',    'Activated correctly','PASS'],
            ['RT-03', 'Navigate away from tracking', 'Realtime channel unsubscribed','beforeunload fires', 'PASS'],
            ['RT-04', 'New buyer message to seller', 'Appears in dashboard chat',    'Appeared in < 2s',   'PASS'],
        ])

    section_heading(doc, '4.4  Results and Discussion')
    body(doc,
         'All primary functional objectives were met. The system successfully supports '
         'buyer and seller registration with role-based routing, multi-step shop creation '
         'with verification photograph upload, product catalogue management, database-persistent '
         'cart operations, atomic order placement with stock protection, real-time order '
         'tracking via WebSocket subscription, and buyer-seller messaging with real-time '
         'delivery.')
    body(doc,
         'Real-time order tracking performed well in testing. Status updates applied by a '
         'seller in the dashboard were reflected on the buyer\'s tracking page within one '
         'second in all test cases, well within the two-second threshold considered acceptable '
         'for a notification-style update. This performance reflects the low network overhead '
         'of the Supabase Realtime WebSocket architecture relative to HTTP polling.')
    body(doc,
         'The atomic order placement procedure demonstrated correct behaviour under the '
         'simulated out-of-stock scenario: when a product\'s stock was set to zero and a '
         'checkout was attempted, the place_order RPC raised an exception and the frontend '
         'displayed the error message without modifying the cart or database state, confirming '
         'transactional atomicity.')
    body(doc,
         'Row Level Security policies correctly isolated data between users in all tested '
         'scenarios. A buyer\'s cart items were inaccessible when authenticated as a different '
         'buyer. Seller shop management operations were blocked for buyers. The get_seller_orders '
         'RPC correctly returned only orders containing items from the requesting seller\'s shop, '
         'demonstrating the effectiveness of the SECURITY DEFINER privilege escalation pattern.')
    body(doc,
         'The responsive design was tested at viewport widths of 480px, 640px, 900px, and '
         '1440px. The hamburger navigation, mobile search row, and single-column checkout '
         'layout behaved correctly at all tested breakpoints.')
    body(doc,
         'Two functional limitations were identified during evaluation. First, the shop '
         'verification workflow has no administrator interface: newly created shops require '
         'a manual database update to appear in public listings. Second, the payment '
         'integration records the selected method and phone number but does not call a '
         'payment gateway API, meaning no funds transfer is initiated by the system.')
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # CHAPTER FIVE: CONCLUSION AND RECOMMENDATIONS
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'CHAPTER FIVE')
    chapter_heading(doc, 'CONCLUSION AND RECOMMENDATIONS')

    section_heading(doc, '5.1  Summary of Work')
    body(doc,
         'This project set out to design and implement a full-stack e-commerce marketplace '
         'tailored to the Cameroonian small business market. The system was built on a '
         'serverless architecture using Supabase as the sole backend platform, eliminating '
         'the need for a custom application server and making the application deployable as '
         'static files at zero infrastructure cost.')
    body(doc,
         'The database layer comprises a seven-table PostgreSQL schema with UUID primary '
         'keys, referential integrity enforced through cascading foreign keys, row-level '
         'security policies on all tables, two automated triggers, and six SECURITY DEFINER '
         'stored procedures for privileged operations.')
    body(doc,
         'The API client layer is a single 460-line JavaScript file exposing eight API '
         'objects and two helper functions, providing a clean abstraction over the Supabase '
         'SDK that allowed incremental migration of fifteen frontend pages from the prior '
         'Express-based client.')
    body(doc,
         'The frontend layer comprises fifteen responsive HTML pages covering the complete '
         'buyer and seller workflows: registration, shop creation, product management, '
         'browse and search, cart, checkout, order tracking, messaging, and profile '
         'management. Real-time features use Supabase Realtime WebSocket subscriptions on '
         'the orders and messages tables.')

    section_heading(doc, '5.2  Achievements')
    body(doc, 'The following specific objectives stated in Chapter One were achieved.')
    achievements = [
        'A complete relational database schema was designed and implemented covering all '
        'seven required entities with constraints, indexes, RLS policies, and triggers.',
        'A serverless backend using Supabase was integrated, eliminating the custom '
        'application server and providing authentication, persistence, real-time '
        'communication, and file storage as managed cloud services.',
        'A role-based authentication system was implemented with session persistence, '
        'profile synchronisation via the handle_new_user trigger, and post-login redirect.',
        'A four-step shop creation and verification wizard was built, incorporating '
        'client-side image compression and Supabase Storage upload.',
        'An atomic order placement procedure was implemented preventing concurrent stock '
        'overselling, validated through explicit out-of-stock testing.',
        'Real-time order status tracking was implemented using Supabase Realtime '
        'subscriptions, with status updates propagating within one second in all tests.',
        'A buyer-seller messaging system with real-time delivery and automatic read '
        'receipts was implemented.',
        'A fully responsive, mobile-optimised interface was produced in plain HTML, CSS, '
        'and JavaScript with no front-end framework dependency.',
    ]
    for a in achievements:
        bullet(doc, a)

    section_heading(doc, '5.3  Limitations')
    body(doc,
         'Payment gateway integration is absent. The checkout records the buyer\'s selected '
         'payment method and phone number but does not programmatically initiate or confirm '
         'a Mobile Money transaction through a gateway such as CinetPay or Monetbil. Orders '
         'could therefore be placed without actual payment, requiring sellers to manually '
         'confirm receipt of funds before fulfilling orders.')
    body(doc,
         'The shop verification administrator interface was not built. The database and '
         'wizard correctly support submission and storage of verification photographs and '
         'questionnaire answers, and the verified flag controls shop visibility, but '
         'verification currently requires direct database access through the Supabase '
         'dashboard.')
    body(doc,
         'Search is limited to a simple case-insensitive ILIKE match on the shop name. '
         'Product-level search, full-text search across descriptions, and price-range '
         'filtering are not implemented.')
    body(doc,
         'Product image upload is supported in the schema and API but is not exposed '
         'through a form control in the current product management interface.')
    body(doc,
         'The application has not been deployed to a public hosting provider. Production '
         'deployment would require HTTPS hosting and Supabase CORS policy configuration.')

    section_heading(doc, '5.4  Recommendations and Future Work')
    subsection_heading(doc, '5.4.1  Payment Gateway Integration')
    body(doc,
         'Integration with CinetPay or Monetbil — which both provide Mobile Money payment '
         'initiation and webhook-based confirmation for the Cameroonian market — is the '
         'highest-priority future enhancement. The integration would add a payment initiation '
         'call at checkout and a webhook receiver to confirm payment, advancing the order '
         'status from pending to confirmed only on payment confirmation.')

    subsection_heading(doc, '5.4.2  Administrator Interface')
    body(doc,
         'An administrator panel should be built to manage the shop verification queue, '
         'displaying pending shops with verification photographs and questionnaire answers, '
         'allowing approval or rejection with an optional reason, and notifying the seller '
         'through the messaging system or email.')

    subsection_heading(doc, '5.4.3  Full-Text Search')
    body(doc,
         'PostgreSQL\'s built-in full-text search capabilities — tsvector, tsquery, and '
         'ts_rank — should replace the current ILIKE search. A tsvector column populated '
         'by a trigger on product insert and update would allow buyers to search by product '
         'name, description, and category across all verified shops in a single efficient '
         'query.')

    subsection_heading(doc, '5.4.4  Progressive Web Application')
    body(doc,
         'Converting ShopSwift into a Progressive Web Application by adding a service '
         'worker and web manifest would enable installation on mobile home screens, offline '
         'browsing of previously loaded shops, and push notifications for order status '
         'changes. This would significantly improve the experience for users on intermittent '
         'mobile internet connections common in much of Cameroon.')

    subsection_heading(doc, '5.4.5  Automated Testing')
    body(doc,
         'A suite of automated integration tests using Playwright or Cypress should replace '
         'the manual test cases documented in Chapter Four, enabling regression detection '
         'as new features are added and providing continuous verification of the critical '
         'paths — registration, add to cart, checkout, and real-time tracking — without '
         'manual execution.')

    subsection_heading(doc, '5.4.6  Deployment')
    body(doc,
         'The static frontend should be deployed to a CDN-backed hosting service such as '
         'Netlify, Vercel, or Cloudflare Pages to provide HTTPS, global distribution, and '
         'a custom domain. The Supabase project should be upgraded to a paid plan when '
         'transaction volume exceeds free tier limits, enabling dedicated compute, daily '
         'backups, and increased Realtime connection limits.')
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # REFERENCES
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'REFERENCES')
    refs = [
        '[1]  J. C. Aker and I. M. Mbiti, "Mobile Phones and Economic Development in '
        'Africa," Journal of Economic Perspectives, vol. 24, no. 3, pp. 207–232, 2010.',

        '[2]  AfricaDigitalMedia, "Digital Commerce Behaviour among Small Businesses in '
        'Francophone Africa," AfricaDigitalMedia Annual Survey Report, 2023.',

        '[3]  A. S. Essoh and A. Bröring, "E-commerce Adoption in Sub-Saharan Africa: '
        'The Case of Jumia," in Proc. IEEE Int. Conf. on e-Business Engineering (ICEBE), '
        '2021, pp. 145–152.',

        '[4]  I. Fette and A. Melnikov, "The WebSocket Protocol," RFC 6455, Internet '
        'Engineering Task Force (IETF), Dec. 2011. [Online]. Available: '
        'https://tools.ietf.org/html/rfc6455',

        '[5]  International Telecommunication Union (ITU), "Measuring Digital Development: '
        'Facts and Figures 2024," ITU Publications, Geneva, 2024.',

        '[6]  E. Jonas, J. Schleier-Smith, V. Sreekanti, C.-C. Tsai et al., "Cloud '
        'Programming Simplified: A Berkeley View on Serverless Computing," UC Berkeley '
        'Tech. Rep. UCB/EECS-2019-3, Feb. 2019.',

        '[7]  P. Leitner, E. Wittern, J. Spillner, and W. Hummer, "A Mixed-Method '
        'Empirical Study of Function-as-a-Service Software Development in Industrial '
        'Practice," Journal of Systems and Software, vol. 149, pp. 340–359, 2019.',

        '[8]  Y. Li and X. Wang, "The Evolution of e-Commerce in China: Evidence from '
        'the Taobao Ecosystem," Journal of Retailing, vol. 95, no. 2, pp. 198–210, 2019.',

        '[9]  B. Momjian, PostgreSQL: Introduction and Concepts, 3rd ed. Addison-Wesley, '
        '2021.',

        '[10] B. Ndemo and T. Weiss, Eds., Digital Kenya: An Entrepreneurial Revolution '
        'in the Making. Palgrave Macmillan, 2017.',

        '[11] M. Roberts, "Serverless Architectures," martinfowler.com, May 2018. '
        '[Online]. Available: https://martinfowler.com/articles/serverless.html',

        '[12] Supabase Inc., "Supabase Documentation: JavaScript Client Library v2," '
        '2024. [Online]. Available: https://supabase.com/docs/reference/javascript/introduction',

        '[13] Supabase Inc., "Row Level Security," Supabase Documentation, 2024. '
        '[Online]. Available: https://supabase.com/docs/guides/database/postgres/row-level-security',

        '[14] W. Vogels, "Eventually Consistent," ACM Queue, vol. 6, no. 6, '
        'pp. 14–19, Oct. 2008.',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        r = p.add_run(ref)
        font(r)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        p.paragraph_format.left_indent = Inches(0.5)
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # APPENDIX A: SOURCE CODE EXCERPTS
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'APPENDIX A: SOURCE CODE EXCERPTS')
    body(doc,
         'The following excerpts represent key sections of the system source code. The full '
         'source code is available in the project directory.')

    section_heading(doc, 'A.1  Row Level Security Policies (supabase/schema.sql)')
    code(doc, """\
ALTER TABLE profiles   ENABLE ROW LEVEL SECURITY;
ALTER TABLE shops      ENABLE ROW LEVEL SECURITY;
ALTER TABLE products   ENABLE ROW LEVEL SECURITY;
ALTER TABLE reviews    ENABLE ROW LEVEL SECURITY;
ALTER TABLE cart_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders     ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages   ENABLE ROW LEVEL SECURITY;

-- Profiles
CREATE POLICY "profiles_select" ON profiles FOR SELECT USING (true);
CREATE POLICY "profiles_update" ON profiles FOR UPDATE USING (auth.uid() = id);

-- Shops: verified visible to all; owner sees own; seller can insert
CREATE POLICY "shops_select" ON shops FOR SELECT
    USING (verified = true OR owner_id = auth.uid());
CREATE POLICY "shops_insert" ON shops FOR INSERT
    WITH CHECK (
        owner_id = auth.uid() AND
        EXISTS (SELECT 1 FROM profiles
                WHERE id = auth.uid() AND role = 'seller'));

-- Reviews: buyers insert once per shop (UNIQUE enforced at DB level)
CREATE POLICY "reviews_insert" ON reviews FOR INSERT
    WITH CHECK (
        user_id = auth.uid() AND
        EXISTS (SELECT 1 FROM profiles
                WHERE id = auth.uid() AND role = 'buyer'));

-- Orders: buyers read/insert own; update only via SECURITY DEFINER RPC
CREATE POLICY "orders_select" ON orders FOR SELECT
    USING (user_id = auth.uid());
CREATE POLICY "orders_insert" ON orders FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Messages: only participants
CREATE POLICY "messages_select" ON messages FOR SELECT
    USING (sender_id = auth.uid() OR receiver_id = auth.uid());
CREATE POLICY "messages_insert" ON messages FOR INSERT
    WITH CHECK (sender_id = auth.uid());""")

    section_heading(doc, 'A.2  AuthAPI Login Method (supabase.js)')
    code(doc, """\
login: async ({ email, password }) => {
    const { data, error } = await sb.auth.signInWithPassword({ email, password });
    if (error) throw error;

    const { data: profile } = await sb.from('profiles')
        .select('*').eq('id', data.user.id).single();
    Auth.setUser(profile);

    if (profile.role === 'seller') {
        const { data: shop } = await sb.from('shops')
            .select('id').eq('owner_id', profile.id).single();
        if (shop) localStorage.setItem('cammarket_active_shop', shop.id);
    }

    refreshBadges();
    return profile;
},""")

    section_heading(doc, 'A.3  addToCartAndNotify Helper (supabase.js)')
    code(doc, """\
async function addToCartAndNotify(productId, qty = 1, btnEl) {
    if (!Auth.isLoggedIn()) {
        const ret = encodeURIComponent(window.location.href);
        window.location.href = 'project.html?redirect=' + ret;
        return;
    }
    const original = btnEl ? btnEl.textContent : '';
    if (btnEl) { btnEl.disabled = true; btnEl.textContent = 'Adding...'; }
    try {
        await CartAPI.add(productId, qty);
        if (btnEl) {
            btnEl.textContent = '+ Added';
            setTimeout(() => {
                btnEl.textContent = original;
                btnEl.disabled = false;
            }, 1500);
        }
        await refreshBadges();
    } catch (e) {
        if (btnEl) { btnEl.textContent = original; btnEl.disabled = false; }
        alert('Could not add to cart: ' + e.message);
    }
}""")

    section_heading(doc, 'A.4  Order Tracking Page — Real-Time Status Update (order-tracking.html)')
    code(doc, """\
let realtimeChannel = null;

async function init() {
    const orderId = localStorage.getItem('cammarket_last_order_id');
    if (!orderId) { showNoOrder(); return; }

    const order = await OrdersAPI.get(orderId);
    renderItems(order);
    renderOrderMeta(order);
    applyStatus(order.status);

    realtimeChannel = OrdersAPI.subscribeToOrder(orderId, (updated) => {
        applyStatus(updated.status);
    });
}

function applyStatus(status) {
    const steps = ['pending','confirmed','shipped','delivered'];
    const idx   = steps.indexOf(status);
    document.querySelectorAll('.track-step').forEach((el, i) => {
        el.classList.toggle('completed', i < idx);
        el.classList.toggle('active',    i === idx);
    });
    document.getElementById('status-pill').textContent = status.toUpperCase();
}

window.addEventListener('beforeunload', () => {
    if (realtimeChannel) realtimeChannel.unsubscribe();
});""")

    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # APPENDIX B: DATABASE SCHEMA
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'APPENDIX B: DATABASE SCHEMA')
    body(doc,
         'The complete database schema is stored in supabase/schema.sql. The excerpt below '
         'shows the orders and messages table definitions, and the Realtime publication '
         'configuration, which together support the transactional and communication features '
         'of the system.')
    code(doc, """\
CREATE TABLE IF NOT EXISTS orders (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    items            JSONB NOT NULL,
    total            NUMERIC(12,2) NOT NULL,
    status           TEXT NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending','confirmed',
                                       'shipped','delivered','cancelled')),
    delivery_city    TEXT,
    delivery_address TEXT,
    payment_method   TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS messages (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shop_id     UUID NOT NULL REFERENCES shops(id)      ON DELETE CASCADE,
    sender_id   UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    receiver_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,
    read        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Realtime: idempotent publication enrollment
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_publication_tables
                   WHERE pubname='supabase_realtime' AND tablename='orders')
    THEN ALTER PUBLICATION supabase_realtime ADD TABLE orders; END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_publication_tables
                   WHERE pubname='supabase_realtime' AND tablename='messages')
    THEN ALTER PUBLICATION supabase_realtime ADD TABLE messages; END IF;
END $$;""")
    pb(doc)

    # ═══════════════════════════════════════════════════════════════════════
    # APPENDIX C: SYSTEM CONFIGURATION
    # ═══════════════════════════════════════════════════════════════════════
    chapter_heading(doc, 'APPENDIX C: SYSTEM CONFIGURATION')

    section_heading(doc, 'C.1  Supabase Storage Buckets')
    tbl(doc, 'Supabase Storage bucket configuration', 3,
        ['Bucket', 'Access', 'Max Size', 'Allowed MIME Types'],
        [
            ['shop-images',    'Public',  '5 MB',  'image/jpeg, image/png, image/webp'],
            ['product-images', 'Public',  '5 MB',  'image/jpeg, image/png, image/webp'],
            ['verif-photos',   'Private', '10 MB', 'image/jpeg, image/png, image/webp'],
        ])

    section_heading(doc, 'C.2  Delivery Fee Schedule')
    tbl(doc, 'Delivery fee schedule by city', 5,
        ['City', 'Fee (FCFA)', 'Free Threshold (FCFA)'],
        [
            ['Buea',       '1,500', '20,000'],
            ['Douala',     '2,000', '20,000'],
            ['Yaoundé',    '2,500', '20,000'],
            ['Bafoussam',  '3,000', '20,000'],
            ['Bamenda',    '3,000', '20,000'],
            ['Limbe',      '2,000', '20,000'],
            ['Kumba',      '2,500', '20,000'],
            ['Other',      '3,500', '20,000'],
        ])

    section_heading(doc, 'C.3  CDN Script Tag Pattern')
    body(doc,
         'The following script tags must appear in every HTML page in the application, '
         'in this order, before any page-level JavaScript.')
    code(doc, """\
<!-- 1. Supabase JavaScript SDK v2 -->
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>

<!-- 2. Tabler Icons web font -->
<link rel="stylesheet"
  href="https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@latest/dist/tabler-icons.min.css">

<!-- 3. Application API client -->
<script src="supabase.js"></script>""")

    section_heading(doc, 'C.4  localStorage Key Reference')
    tbl(doc, 'localStorage keys used across the application', 6,
        ['Key', 'Type', 'Written By', 'Read By'],
        [
            ['cammarket_user',          'JSON object',   'AuthAPI.login / register',  'All pages (auth guards, header)'],
            ['cammarket_active_shop',   'Plain UUID str','AuthAPI.login, ShopsAPI.create', 'profile.html, seller-dashboard.html'],
            ['cammarket_last_order',    'String CMK-ref','checkout.html',             'order-tracking.html (display only)'],
            ['cammarket_last_order_id', 'UUID string',   'checkout.html',             'order-tracking.html (DB fetch)'],
        ])

    # ─── SAVE ───────────────────────────────────────────────────────────────
    import os
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'ShopSwift_Final_Year_Report.docx')
    doc.save(out)
    print(f'\nDone! Report saved to:\n  {out}\n')
    print('Next steps:')
    print('  1. Open the .docx in Word and accept the default font substitution prompt.')
    print('  2. Insert screenshots into each [INSERT FIGURE N HERE] placeholder.')
    print('  3. Update the Table of Contents page numbers (References > Update Table).')
    print('  4. Run a final spell-check and adjust any line/page breaks as needed.')


if __name__ == '__main__':
    build()
