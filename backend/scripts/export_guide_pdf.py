"""Converts PROJECT_GUIDE.md into a styled, beginner-friendly PDF:
d:\\Stock_researcher\\StockSense_AI_Beginner_Guide.pdf
Uses ReportLab already installed inside backend/.venv (zero external downloads).
"""
import re
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether, Preformatted,
)
from reportlab.pdfbase import pdfmetrics

ROOT = Path(__file__).resolve().parents[2]
MD_PATH = ROOT / "PROJECT_GUIDE.md"
OUT_PDF = ROOT / "StockSense_AI_Beginner_Guide.pdf"

NAVY = colors.HexColor("#0f172a")
BLUE = colors.HexColor("#1d4ed8")
CYAN = colors.HexColor("#0284c7")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#f1f5f9")
CALLOUT_BG = colors.HexColor("#eff6ff")
WARN_BG = colors.HexColor("#fffbeb")
WARN_BORDER = colors.HexColor("#f59e0b")
CODE_BG = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#cbd5e1")


def _clean_text(s: str) -> str:
    """Replace characters unsupported by built-in Helvetica cleanly & convert basic inline Markdown."""
    # Replace Rupee / arrows / symbols that render cleanly as ASCII/Latin
    replacements = {
        "₹": "Rs. ",
        "→": "->",
        "↔": "<->",
        "—": " - ",
        "–": "-",
        "“": '"',
        "”": '"',
        "’": "'",
        "‘": "'",
        "•": "-",
        "β": "beta",
        "≥": ">=",
        "≤": "<=",
        "×": "x",
        "÷": "/",
        "−": "-",
        "✓": "[OK]",
        "✅": "[OK]",
        "●": "*",
        "…": "...",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    # Remove any non-latin1 emojis cleanly
    s = s.encode("latin-1", errors="ignore").decode("latin-1")
    # Escape XML special chars BEFORE injecting ReportLab markup
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Markdown links [text](url) -> text
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"<b>\1</b>", s)
    # Inline code `...`
    s = re.sub(r"`([^`]+)`", r"<font name='Courier' color='#0f172a' backColor='#e2e8f0'> \1 </font>", s)
    # Bold **...**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    # Italic *...*
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", s)
    return s


def _footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(36, 30, w - 36, 30)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(SLATE)
    canvas.drawString(36, 18, "StockSense AI  |  Complete Beginner's Guide & Project Report")
    canvas.drawRightString(w - 36, 18, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf():
    raw = MD_PATH.read_text(encoding="utf-8")
    # Strip Mermaid code blocks & replace with a clean explanatory note box
    raw = re.sub(
        r"```mermaid.*?```",
        "> [Architecture Diagram: Browser -> React Frontend (17 Screens) -> FastAPI Backend -> Real Market Data (Yahoo Finance + Google News RSS), SQLite Database, Qdrant Vector DB, ML Forecasting Engine & AI Agents. View PROJECT_GUIDE.md for interactive Mermaid diagrams.]",
        raw,
        flags=re.S,
    )

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=44,
        title="StockSense AI — Complete Beginner's Guide & Project Report",
    )

    styles = getSampleStyleSheet()
    h1_style = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.white, fontName="Helvetica-Bold")
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, leading=16.5, textColor=BLUE, fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=5)
    h3_style = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10.5, leading=13.5, textColor=NAVY, fontName="Helvetica-Bold", spaceBefore=9, spaceAfter=3)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=8.8, leading=12.6, textColor=NAVY, spaceAfter=4)
    bullet_style = ParagraphStyle("Bullet", parent=body_style, leftIndent=14, firstLineIndent=-8, spaceAfter=2.8)
    tbl_cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=7.7, leading=10.2, textColor=NAVY)
    tbl_head = ParagraphStyle("Head", parent=tbl_cell, fontName="Helvetica-Bold", textColor=colors.white)
    code_style = ParagraphStyle("Code", fontName="Courier", fontSize=7.4, leading=10.0, textColor=NAVY)

    elems = []

    # Cover Header Banner
    banner = Table(
        [[
            Paragraph(
                "StockSense AI<br/><font size='11' color='#bfdbfe'>Complete Beginner's Guide &amp; Project Report</font>",
                h1_style,
            ),
            Paragraph(
                "<font color='#dbeafe' size='8'>Zero stock knowledge required</font><br/>"
                "<font color='#ffffff' size='9'><b>17 Screens · AI · ML · RAG</b></font><br/>"
                "<font color='#bfdbfe' size='7.5'>d:\\Stock_researcher</font>",
                ParagraphStyle("BR", parent=body_style, alignment=2, textColor=colors.white),
            ),
        ]],
        colWidths=[365, 158],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BLUE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
    ]))
    elems.append(banner)
    elems.append(Spacer(1, 10))

    lines = raw.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # Skip main duplicate # title since cover banner already displays it
        if line.startswith("# "):
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", line.strip()):
            elems.append(Spacer(1, 4))
            elems.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
            elems.append(Spacer(1, 4))
            i += 1
            continue

        # Fenced code block
        if line.strip().startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            txt = "\n".join(code_lines).encode("latin-1", errors="ignore").decode("latin-1")
            cb = Table([[Preformatted(txt, code_style)]], colWidths=[523])
            cb.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]))
            elems.append(Spacer(1, 3))
            elems.append(cb)
            elems.append(Spacer(1, 5))
            continue

        # Headings
        if line.startswith("## "):
            elems.append(Paragraph(_clean_text(line[3:].strip()), h2_style))
            i += 1
            continue
        if line.startswith("### "):
            elems.append(Paragraph(_clean_text(line[4:].strip()), h3_style))
            i += 1
            continue

        # Markdown Table
        if line.strip().startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            tbl_raw = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_raw.append(lines[i].strip())
                i += 1
            rows_parsed = []
            for r_idx, r in enumerate(tbl_raw):
                if re.match(r"^\|[\s\-:|]+\|$", r):
                    continue
                cols = [c.strip() for c in r.strip("|").split("|")]
                style = tbl_head if r_idx == 0 else tbl_cell
                rows_parsed.append([Paragraph(_clean_text(c), style) for c in cols])
            if rows_parsed:
                ncols = len(rows_parsed[0])
                col_w = [523 / ncols] * ncols
                if ncols == 2:
                    col_w = [148, 375]
                elif ncols == 4:
                    col_w = [85, 85, 130, 223]
                t = Table(rows_parsed, colWidths=col_w, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]))
                elems.append(Spacer(1, 3))
                elems.append(t)
                elems.append(Spacer(1, 6))
            continue

        # Blockquote / Callout
        if line.strip().startswith(">"):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                qtxt = lines[i].strip()[1:].strip()
                qtxt = re.sub(r"^\[!(IMPORTANT|NOTE|TIP|WARNING|CAUTION)\]\s*", r"**\1:** ", qtxt)
                if qtxt:
                    quote_lines.append(qtxt)
                i += 1
            joined = " ".join(quote_lines)
            is_warn = "IMPORTANT" in joined or "CAUTION" in joined or "WARNING" in joined
            bg = WARN_BG if is_warn else CALLOUT_BG
            bd = WARN_BORDER if is_warn else CYAN
            qt = Table([[Paragraph(_clean_text(joined), body_style)]], colWidths=[523])
            qt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LINEBEFORE", (0, 0), (0, -1), 3, bd),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]))
            elems.append(Spacer(1, 3))
            elems.append(qt)
            elems.append(Spacer(1, 5))
            continue

        # Bullet / Numbered list
        m_num = re.match(r"^\s*(\d+)\.\s+(.*)", line)
        m_bul = re.match(r"^\s*[-*]\s+(.*)", line)
        if m_bul:
            elems.append(Paragraph("&bull;  " + _clean_text(m_bul.group(1)), bullet_style))
            i += 1
            continue
        if m_num:
            elems.append(Paragraph(f"<b>{m_num.group(1)}.</b>  " + _clean_text(m_num.group(2)), bullet_style))
            i += 1
            continue

        # Blank line
        if not line.strip():
            elems.append(Spacer(1, 2.5))
            i += 1
            continue

        # Normal paragraph
        elems.append(Paragraph(_clean_text(line.strip()), body_style))
        i += 1

    doc.build(elems, onFirstPage=_footer, onLaterPages=_footer)
    print(f"Saved PDF: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
