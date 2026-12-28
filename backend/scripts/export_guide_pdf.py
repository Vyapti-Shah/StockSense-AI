"""Converts PROJECT_GUIDE.md into an exact, beautifully formatted PDF with REAL visual
hierarchical architecture flowchart and sequence diagrams rendered locally via Matplotlib:
d:\\Stock_researcher\\StockSense_AI_Beginner_Guide.pdf
"""
import io
import re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Preformatted, Image,
)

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


def _render_architecture_diagram() -> bytes:
    """Renders Diagram 1: Exact hierarchical flowchart matching Section 2 Mermaid diagram."""
    fig, ax = plt.subplots(figsize=(9.2, 4.7), dpi=220)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    def draw_node(x, y, w, h, title, subtitle, fc, ec, tc="#ffffff", sc="#dbeafe"):
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2), w, h,
            boxstyle="round,pad=0.35,rounding_size=1.4",
            facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=3,
        )
        ax.add_patch(box)
        if subtitle:
            ax.text(x, y + 1.25, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color=tc, zorder=4)
            ax.text(x, y - 1.55, subtitle, ha="center", va="center", fontsize=6.6, color=sc, zorder=4)
        else:
            ax.text(x, y, title, ha="center", va="center", fontsize=9.0, fontweight="bold", color=tc, zorder=4)

    def arrow(x1, y1, x2, y2, color="#334155"):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>,head_length=5,head_width=3.2",
            color=color, linewidth=1.5, mutation_scale=1.0, zorder=2,
            connectionstyle="arc3,rad=0.0",
        )
        ax.add_patch(arr)

    # Subtle title bar
    ax.text(50, 49.0, "StockSense AI — System Architecture Hierarchy", ha="center", va="center",
            fontsize=11.5, fontweight="bold", color="#0f172a")

    # Top 3 hierarchical tiers
    draw_node(50, 42.2, 34, 6.0, "You (Web Browser)", "Chrome / Edge / Safari  •  localhost:5173", "#0f172a", "#334155", "#ffffff", "#cbd5e1")
    draw_node(50, 32.0, 38, 6.4, "React Frontend (17 Screens)", "Charts, Dashboards, Forms, Copilot & Alerts", "#1d4ed8", "#1e40af", "#ffffff", "#bfdbfe")
    draw_node(50, 21.4, 38, 6.4, "FastAPI Backend (Brain & Rules)", "REST APIs, Argon2id Auth, Scheduler & PDF Engine", "#0284c7", "#0369a1", "#ffffff", "#e0f2fe")

    arrow(50, 38.8, 50, 35.6, "#1e3a8a")
    arrow(50, 28.4, 50, 25.0, "#0369a1")

    # Horizontal distribution bus
    ax.plot([10.5, 89.5], [14.2, 14.2], color="#475569", linewidth=1.4, zorder=2)
    ax.plot([50, 50], [17.8, 14.2], color="#475569", linewidth=1.4, zorder=2)

    # Bottom 5 pillar nodes
    pillars = [
        (10.5, "Real Market Data", "Yahoo Finance +\nGoogle News RSS", "#065f46", "#047857", "#d1fae5"),
        (30.2, "SQLite Database", "Stocks, Users,\nWatchlists & Portfolios", "#1e3a8a", "#2563eb", "#dbeafe"),
        (50.0, "Qdrant Vector DB", "Smart Document\nMemory (RAG)", "#5b21b6", "#7c3aed", "#ede9fe"),
        (69.8, "ML Models", "Price Forecasts &\nUnusual Activity", "#9a3412", "#ea580c", "#ffedd5"),
        (89.5, "AI Agents", "Copilot, Chat, Debate\n& Morning Brief", "#0f766e", "#0d9488", "#ccfbf1"),
    ]
    for px, title, sub, fc, ec, sc in pillars:
        arrow(px, 14.2, px, 10.6, ec)
        draw_node(px, 6.2, 17.8, 8.2, title, sub, fc, ec, "#ffffff", sc)

    # Subtle bottom border caption
    ax.text(50, 0.9, "All components, caches, vector embeddings & databases stay strictly inside d:\\Stock_researcher",
            ha="center", va="center", fontsize=6.5, style="italic", color="#64748b")

    plt.tight_layout(pad=0.35)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def _render_sequence_diagram() -> bytes:
    """Renders Diagram 2: Exact privacy & security sequence diagram matching Section 5 Mermaid diagram."""
    fig, ax = plt.subplots(figsize=(9.2, 4.9), dpi=220)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    ax.text(50, 53.0, "Multi-User Privacy & Data Isolation Flow (Sequence Diagram)",
            ha="center", va="center", fontsize=11.5, fontweight="bold", color="#0f172a")

    actors = [
        (13, "User\n(Rahul / Priya)", "#0f172a", "#334155"),
        (37.5, "React Frontend\n(Browser UI)", "#1d4ed8", "#1e40af"),
        (62.5, "FastAPI Backend\n(Auth & Rules)", "#0284c7", "#0369a1"),
        (87, "SQLite / Qdrant\n(Isolated Storage)", "#065f46", "#047857"),
    ]

    # Top & bottom actor boxes + dashed lifelines
    for ax_x, label, fc, ec in actors:
        ax.plot([ax_x, ax_x], [43.2, 6.2], color="#94a3b8", linestyle="--", linewidth=1.2, zorder=1)
        for y in (46.8, 3.6):
            box = FancyBboxPatch(
                (ax_x - 10.2, y - 3.0), 20.4, 5.8,
                boxstyle="round,pad=0.25,rounding_size=1.0",
                facecolor=fc, edgecolor=ec, linewidth=1.3, zorder=3,
            )
            ax.add_patch(box)
            ax.text(ax_x, y - 0.1, label, ha="center", va="center", fontsize=7.6, fontweight="bold", color="#ffffff", zorder=4)

    # Sequence messages
    steps = [
        (39.6, 13, 37.5, "1. Logs in with email + password", "#0f172a", False),
        (34.5, 37.5, 62.5, "2. POST /auth/login", "#1d4ed8", False),
        (29.4, 62.5, 87, "3. Verifies Argon2id hash + Rate Limit check", "#0284c7", False),
        (24.3, 62.5, 37.5, "4. Sets HttpOnly JWT Cookie (identifies user_id)", "#059669", True),
        (19.2, 37.5, 62.5, "5. Requests Watchlist / Portfolio / Docs / Brief", "#1d4ed8", False),
        (14.1, 62.5, 87, "6. SELECT ... WHERE user_id = verified_jwt_user_id", "#b45309", False),
        (9.0, 87, 37.5, "7. Returns ONLY that user's records (isolated)", "#059669", True),
    ]

    for y, x1, x2, txt, col, dashed in steps:
        ls = "--" if dashed else "-"
        arr = FancyArrowPatch(
            (x1, y), (x2, y),
            arrowstyle="-|>,head_length=5,head_width=3.2",
            color=col, linewidth=1.5, linestyle=ls, zorder=4,
        )
        ax.add_patch(arr)
        mid = (x1 + x2) / 2
        ax.text(
            mid, y + 1.55, txt,
            ha="center", va="center", fontsize=7.1, fontweight="bold", color=col,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#f8fafc", edgecolor="none"),
            zorder=5,
        )

    plt.tight_layout(pad=0.35)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def _clean_text(s: str) -> str:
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
    s = s.encode("latin-1", errors="ignore").decode("latin-1")
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<font name='Courier' color='#0f172a' backColor='#e2e8f0'> \1 </font>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", s)
    return s


def _footer(canvas, doc):
    canvas.saveState()
    w, _ = A4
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

    # Pre-render both crisp visual diagrams
    arch_png = _render_architecture_diagram()
    seq_png = _render_sequence_diagram()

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
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, leading=16.5, textColor=BLUE, fontName="Helvetica-Bold", spaceBefore=13, spaceAfter=5)
    h3_style = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10.5, leading=13.5, textColor=NAVY, fontName="Helvetica-Bold", spaceBefore=8, spaceAfter=3)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=8.7, leading=12.4, textColor=NAVY, spaceAfter=4)
    bullet_style = ParagraphStyle("Bullet", parent=body_style, leftIndent=14, firstLineIndent=-8, spaceAfter=2.6)
    caption_style = ParagraphStyle("Cap", parent=styles["Normal"], fontSize=7.4, leading=10, textColor=SLATE, alignment=1, spaceBefore=3, spaceAfter=6)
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

        if line.startswith("# "):
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", line.strip()):
            elems.append(Spacer(1, 3))
            elems.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
            elems.append(Spacer(1, 3))
            i += 1
            continue

        # Embed REAL visual diagram images for Mermaid blocks!
        if line.strip().startswith("```mermaid"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            mermaid_src = "\n".join(block)
            if "sequenceDiagram" in mermaid_src:
                img = Image(io.BytesIO(seq_png), width=516, height=275)
                wrap = Table([[img]], colWidths=[523])
                wrap.setStyle(TableStyle([
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]))
                elems.append(Spacer(1, 4))
                elems.append(wrap)
                elems.append(Paragraph("<i>Figure 2: Multi-User Authentication, Argon2id Verification &amp; Strict user_id Isolation Sequence</i>", caption_style))
            else:
                img = Image(io.BytesIO(arch_png), width=516, height=264)
                wrap = Table([[img]], colWidths=[523])
                wrap.setStyle(TableStyle([
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]))
                elems.append(Spacer(1, 4))
                elems.append(wrap)
                elems.append(Paragraph("<i>Figure 1: StockSense AI End-to-End Hierarchical System Architecture</i>", caption_style))
            continue

        # Normal fenced code block
        if line.strip().startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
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
                col_w = [148, 375] if ncols == 2 else [523 / ncols] * ncols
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
            is_warn = any(k in joined for k in ("IMPORTANT", "CAUTION", "WARNING"))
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

        if not line.strip():
            elems.append(Spacer(1, 2.5))
            i += 1
            continue

        elems.append(Paragraph(_clean_text(line.strip()), body_style))
        i += 1

    doc.build(elems, onFirstPage=_footer, onLaterPages=_footer)
    print(f"Saved PDF with embedded visual diagrams: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
