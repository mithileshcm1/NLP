"""
pdf_export.py - Export the detailed decision-support report as a PDF (fpdf2).

Uses fpdf2's built-in Helvetica font so the export works on any machine
without font files. Characters outside Latin-1 (en dashes, subscripts,
emoji) are mapped to plain equivalents first.
"""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from decision_support import DecisionReport

_MAP = str.maketrans({
    "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "…": "...", "≥": ">=", "≤": "<=",
    "₂": "2", "₅": "5", "→": "->", "•": "-", "\u00a0": " ",
})

DECISION_COLOURS = {
    "START": (36, 138, 61), "PRECAUTIONS": (178, 107, 0), "WAIT": (196, 43, 28), "INSUFFICIENT": (99, 99, 102),
}
INK, MUTED, ACCENT = (29, 29, 31), (110, 110, 115), (36, 138, 61)


def latin1(text: str) -> str:
    return str(text).translate(_MAP).encode("latin-1", "ignore").decode("latin-1")


class _ReportPDF(FPDF):
    footer_text = ""

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*MUTED)
        self.cell(0, 5, latin1(self.footer_text), align="L")
        self.cell(0, 5, f"Page {self.page_no()}/{{nb}}", align="R")


def _para(pdf: FPDF, text: str, size: float = 10, style: str = "", colour=INK, gap: float = 2.2) -> None:
    pdf.set_font("Helvetica", style, size)
    pdf.set_text_color(*colour)
    pdf.multi_cell(0, size * 0.5, latin1(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(gap)


def _bullets(pdf: FPDF, items: list[str], size: float = 9.5) -> None:
    pdf.set_font("Helvetica", "", size)
    pdf.set_text_color(*INK)
    for item in items:
        x = pdf.get_x()
        pdf.cell(5, size * 0.5, "-")
        pdf.multi_cell(0, size * 0.5, latin1(item), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(x)
    pdf.ln(1.5)


def build_pdf(report: DecisionReport) -> bytes:
    pdf = _ReportPDF(format="A4")
    pdf.footer_text = ("Educational decision support - general guidance, not professional agronomic advice. "
                       "Confirm with your KVK / state agricultural university.")
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(True, margin=18)
    pdf.alias_nb_pages()
    pdf.add_page()

    # Title block
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*INK)
    pdf.multi_cell(0, 9, latin1(report.title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    _para(pdf, f"Generated {report.generated_at:%d %B %Y, %H:%M} - {report.advisory.source.label}", 8.5,
          colour=MUTED, gap=4)

    # Decision banner
    colour = DECISION_COLOURS[report.decision.status]
    pdf.set_fill_color(*colour)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 11, latin1(f"  {report.headline}"), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*MUTED)
    pdf.cell(0, 6, latin1(f"Decision confidence: {report.decision.confidence} - weather alert level: "
                          f"{report.advisory.alert_level}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    _para(pdf, "Summary", 12, "B", ACCENT, gap=1)
    _para(pdf, report.summary_text, 10, gap=4)

    for section in report.sections:
        if pdf.get_y() > 250:
            pdf.add_page()
        _para(pdf, f"{section.number}. {section.title}", 12.5, "B", ACCENT, gap=1.2)
        for p in section.paragraphs:
            _para(pdf, p)
        for block in section.blocks:
            _para(pdf, block.title, 10.5, "B", gap=0.8)
            for p in block.paragraphs:
                _para(pdf, p, 9.8)
            if block.bullets:
                _bullets(pdf, block.bullets, 9)
        if section.bullets:
            _bullets(pdf, section.bullets)
        pdf.ln(1.5)

    pdf.add_page()
    _para(pdf, "References", 12.5, "B", ACCENT, gap=1.2)
    for ref in report.references:
        _para(pdf, f"{ref.publisher}. {ref.title}. {ref.url}", 8.5, gap=1)
    pdf.ln(2)
    _para(pdf, "Disclaimer", 11, "B", gap=1)
    _para(pdf, report.advisory.disclaimer, 8.5, colour=MUTED)
    return bytes(pdf.output())


def pdf_filename(report: DecisionReport) -> str:
    return f"agri_advisory_{report.generated_at:%Y%m%d_%H%M%S}.pdf"
