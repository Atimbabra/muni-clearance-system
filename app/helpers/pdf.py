import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Table, TableStyle, HRFlowable)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER

from .constants import DEPARTMENTS

# ── Colours ───────────────────────────────────────────────────────────────────
NAVY  = colors.HexColor('#6B1A2A')
GOLD  = colors.HexColor('#c9922a')
GREEN = colors.HexColor('#1a7a4a')
CREAM = colors.HexColor('#fdf8f4')
LGRN  = colors.HexColor('#e8f5ee')


def _ps(name, **kw):
    return ParagraphStyle(name, **kw)


STYLES = {
    'title':    _ps('T',  fontSize=20, fontName='Helvetica-Bold',
                    textColor=NAVY,  alignment=TA_CENTER, spaceAfter=3),
    'sub':      _ps('S',  fontSize=9,  fontName='Helvetica',
                    textColor=GOLD,  alignment=TA_CENTER, spaceAfter=2),
    'h2':       _ps('H',  fontSize=11, fontName='Helvetica-Bold',
                    textColor=NAVY,  spaceBefore=6, spaceAfter=3),
    'small':    _ps('SM', fontSize=7.5, fontName='Helvetica',
                    textColor=colors.HexColor('#666666')),
    'stamp':    _ps('ST', fontSize=15, fontName='Helvetica-Bold',
                    textColor=GREEN, alignment=TA_CENTER,
                    spaceBefore=4, spaceAfter=4),
    'dept_hdr': _ps('DH', fontSize=9.5, fontName='Helvetica-Bold',
                    textColor=colors.white, backColor=NAVY,
                    spaceBefore=5, spaceAfter=2,
                    leftIndent=4, borderPadding=4),
}


def generate_clearance_pdf(student, cr, items) -> io.BytesIO:
    """
    Build and return a BytesIO PDF clearance certificate.

    Parameters
    ----------
    student : User
    cr      : ClearanceRequest
    items   : list[ChecklistItem]
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=15*mm, bottomMargin=15*mm,
                            leftMargin=18*mm, rightMargin=18*mm)
    story = []

    # ── Header ────────────────────────────────────────────────────────────
    story += [
        Paragraph('MUNI UNIVERSITY ARUA', STYLES['title']),
        Paragraph(
            'P.O. Box 725, Arua, Uganda &nbsp;·&nbsp; '
            'www.muni.ac.ug &nbsp;·&nbsp; info@muni.ac.ug',
            STYLES['sub']
        ),
        HRFlowable(width='100%', thickness=3, color=NAVY,  spaceAfter=2),
        HRFlowable(width='100%', thickness=1, color=GOLD,  spaceAfter=8),
        Paragraph('STUDENT GRADUATION CLEARANCE CERTIFICATE', STYLES['h2']),
        HRFlowable(width='100%', thickness=0.4,
                   color=colors.lightgrey, spaceAfter=6),
    ]

    # ── Student info table ─────────────────────────────────────────────────
    ref  = f'CLR-{cr.id:04d}'
    done = (cr.completed_at.strftime('%d %b %Y %H:%M')
            if cr.completed_at else '—')
    info = [
        ['Student No:',   student.student_no or '—',
         'Programme:',    student.program    or '—'],
        ['Full Name:',    student.full_name,
         'Academic Year:', student.acad_year or '—'],
        ['Email:',        student.email,
         'Cleared On:',   done],
        ['Reference:',    ref, '', ''],
    ]
    t = Table(info, colWidths=[32*mm, 63*mm, 32*mm, 63*mm])
    t.setStyle(TableStyle([
        ('FONTNAME',  (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE',  (0, 0), (-1, -1), 8.5),
        ('FONTNAME',  (0, 0), (0, -1),  'Helvetica-Bold'),
        ('FONTNAME',  (2, 0), (2, -1),  'Helvetica-Bold'),
        ('TEXTCOLOR', (0, 0), (0, -1),  NAVY),
        ('TEXTCOLOR', (2, 0), (2, -1),  NAVY),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [CREAM, colors.white]),
        ('GRID',   (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ('PADDING',(0, 0), (-1, -1), 4),
    ]))
    story += [
        t,
        Spacer(1, 8),
        Paragraph('✓  FULLY CLEARED FOR GRADUATION', STYLES['stamp']),
        HRFlowable(width='100%', thickness=0.4,
                   color=colors.lightgrey, spaceAfter=6),
        Paragraph('Departmental Clearance Details', STYLES['h2']),
    ]

    # ── Per-department tables ──────────────────────────────────────────────
    for dk, dv in DEPARTMENTS.items():
        dept_items = [i for i in items if i.department == dk]
        story.append(Paragraph(dv['name'], STYLES['dept_hdr']))
        rows = [['#', 'Requirement', 'Status', 'Approved By', 'Date']]
        for idx, item in enumerate(dept_items, 1):
            approver_name = (item.approver.full_name
                             if item.approver else '—')
            rows.append([
                str(idx),
                item.item_text,
                '✓ Cleared' if item.status == 'cleared' else '✗ Other',
                approver_name,
                item.approved_at_str or '—',
            ])
        tbl = Table(rows, colWidths=[8*mm, 80*mm, 22*mm, 34*mm, 28*mm])
        tbl.setStyle(TableStyle([
            ('FONTNAME',   (0, 0), (-1,  0), 'Helvetica-Bold'),
            ('FONTSIZE',   (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 0), (-1,  0), colors.HexColor('#6B1A2A')),
            ('TEXTCOLOR',  (0, 0), (-1,  0), colors.white),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LGRN]),
            ('GRID',    (0, 0), (-1, -1), 0.3, colors.lightgrey),
            ('PADDING', (0, 0), (-1, -1), 4),
            ('TEXTCOLOR', (2, 1), (2, -1), GREEN),
            ('FONTNAME',  (2, 1), (2, -1), 'Helvetica-Bold'),
        ]))
        story += [tbl, Spacer(1, 4)]

    # ── Signatures ────────────────────────────────────────────────────────
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width='100%', thickness=0.4,
                            color=colors.lightgrey, spaceAfter=6))
    sig = [
        ['_____________________', '_____________________', '_____________________'],
        ['Librarian',             'Finance Officer',        'Head of Department'],
        ['Date: ___________',     'Date: ___________',      'Date: ___________'],
    ]
    st = Table(sig, colWidths=[62*mm, 62*mm, 62*mm])
    st.setStyle(TableStyle([
        ('FONTSIZE',  (0, 0), (-1, -1), 8.5),
        ('FONTNAME',  (0, 1), (-1,  1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, 1), (-1,  1), NAVY),
        ('ALIGN',     (0, 0), (-1, -1), 'CENTER'),
        ('PADDING',   (0, 0), (-1, -1), 4),
    ]))
    story += [
        st,
        Spacer(1, 10),
        HRFlowable(width='100%', thickness=2, color=NAVY, spaceAfter=3),
        Paragraph(
            f'Generated: {datetime.utcnow().strftime("%d %B %Y at %H:%M")} UTC'
            f' &nbsp;|&nbsp; Ref: {ref}'
            f' &nbsp;|&nbsp; Official Muni University Arua document — '
            f'not valid if altered.',
            STYLES['small']
        ),
    ]

    doc.build(story)
    buf.seek(0)
    return buf
