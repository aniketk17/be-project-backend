"""
PDF Report Generator for CIS Audit Scan Logs.
Produces a professional compliance report in A4 format.
"""
from datetime import datetime, timezone
from fpdf import FPDF, XPos, YPos

# ── Brand palette (RGB) ──────────────────────────────────────────
DARK_BG    = (8,  12, 16)
CARD_BG    = (17, 24, 32)
ACCENT     = (0,  200, 130)   # green
RED        = (220, 60, 90)
YELLOW     = (240, 185, 80)
BLUE       = (70, 140, 240)
TEXT_PRI   = (220, 230, 240)
TEXT_SEC   = (110, 135, 155)
TEXT_MUTED = (55,  75, 90)
WHITE      = (255, 255, 255)
LIGHT_LINE = (30,  42, 56)


class ComplianceReport(FPDF):
    """Extended FPDF with header / footer and helper methods."""

    def __init__(self, vm_label="Unknown VM", vm_host="", generated_at=""):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.vm_label    = vm_label
        self.vm_host     = vm_host
        self.generated_at = generated_at
        self.set_auto_page_break(auto=True, margin=20)

    # ── Page header ───────────────────────────────────────────────
    def header(self):
        # Dark banner
        self.set_fill_color(*DARK_BG)
        self.rect(0, 0, 210, 18, "F")

        # Logo / brand text
        self.set_xy(10, 4)
        self.set_text_color(*ACCENT)
        self.set_font("Helvetica", "B", 11)
        self.cell(80, 8, "CIS Audit  |  Security Platform", new_x=XPos.RIGHT, new_y=YPos.TOP)

        # Right-aligned vm info
        self.set_text_color(*TEXT_SEC)
        self.set_font("Helvetica", "", 8)
        self.set_xy(100, 5)
        self.cell(100, 4, f"VM: {self.vm_label}  ({self.vm_host})", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_xy(100, 9)
        self.cell(100, 4, f"Generated: {self.generated_at}", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_y(22)

    # ── Page footer ───────────────────────────────────────────────
    def footer(self):
        self.set_y(-14)
        self.set_fill_color(*DARK_BG)
        self.rect(0, self.get_y(), 210, 14, "F")
        self.set_text_color(*TEXT_MUTED)
        self.set_font("Helvetica", "", 7)
        self.cell(0, 8, f"Page {self.page_no()} — Confidential Compliance Report", align="C")

    # ── Helpers ───────────────────────────────────────────────────
    def colored_rect(self, x, y, w, h, color):
        self.set_fill_color(*color)
        self.rect(x, y, w, h, "F")

    def section_heading(self, title):
        self.ln(4)
        self.set_fill_color(*CARD_BG)
        self.rect(10, self.get_y(), 190, 8, "F")
        self.set_text_color(*ACCENT)
        self.set_font("Helvetica", "B", 9)
        self.set_x(14)
        self.cell(186, 8, title.upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def key_val(self, key, val, color=None):
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(*TEXT_SEC)
        self.set_x(14)
        self.cell(42, 6, key, new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*(color or TEXT_PRI))
        self.cell(148, 6, str(val), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def status_badge(self, x, y, label, color):
        """Draw a small filled rounded badge."""
        self.set_fill_color(*color)
        self.set_text_color(*WHITE)
        self.set_font("Helvetica", "B", 7)
        self.set_xy(x, y)
        self.cell(22, 5, label, align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)


def generate_scan_report(log: dict) -> bytes:
    """
    Build a professional compliance PDF from a vm_scan_log document.
    Returns raw PDF bytes.
    """
    now_str   = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    vm_label  = log.get("vm_label",  "Unknown VM")
    vm_host   = log.get("vm_host",   "")
    vm_user   = log.get("vm_user",   "")
    doc_id    = log.get("document_id", "N/A")
    summary   = log.get("summary",   {})
    results   = log.get("results",   [])
    scan_time = log.get("created_at", "N/A")

    total  = summary.get("total_scripts",      0)
    passed = summary.get("audit_passed",        0)
    failed = summary.get("audit_failed",        0)
    r_ran  = summary.get("remediation_ran",     0)
    r_pass = summary.get("remediation_passed",  0)
    r_fail = summary.get("remediation_failed",  0)
    score  = round((passed / total) * 100) if total else 0

    pdf = ComplianceReport(vm_label=vm_label, vm_host=vm_host, generated_at=now_str)
    pdf.add_page()

    # ── Title block ─────────────────────────────────────────────
    pdf.set_fill_color(*CARD_BG)
    pdf.rect(10, 22, 190, 28, "F")

    pdf.set_xy(14, 25)
    pdf.set_text_color(*TEXT_PRI)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "Compliance Audit Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*TEXT_SEC)
    pdf.cell(0, 6, f"CIS Benchmark Audit  ·  {scan_time}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Score badge top-right
    score_color = ACCENT if score >= 80 else (YELLOW if score >= 60 else RED)
    pdf.set_fill_color(*score_color)
    pdf.set_text_color(*DARK_BG)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(160, 23)
    pdf.cell(36, 18, f"{score}%", align="C", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(160)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*TEXT_SEC)
    pdf.cell(36, 5, "COMPLIANCE SCORE", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(54)

    # ── Scan Metadata ────────────────────────────────────────────
    pdf.section_heading("Scan Metadata")
    pdf.key_val("VM Name",     vm_label)
    pdf.key_val("VM Host",     f"{vm_user}@{vm_host}" if vm_user else vm_host)
    pdf.key_val("Document ID", doc_id)
    pdf.key_val("Scan Time",   scan_time)

    # ── Executive Summary stats ──────────────────────────────────
    pdf.section_heading("Executive Summary")

    COLS = [
        ("Total Scripts",     total,  BLUE),
        ("Audit Passed",      passed, ACCENT),
        ("Audit Failed",      failed, RED),
        ("Remediation Ran",   r_ran,  YELLOW),
        ("Rem. Passed",       r_pass, ACCENT),
        ("Rem. Failed",       r_fail, RED),
    ]
    card_w = 30
    gap    = 2
    start_x = 14
    card_y = pdf.get_y()

    for i, (label, val, col) in enumerate(COLS):
        cx = start_x + i * (card_w + gap)
        # card background
        pdf.set_fill_color(*CARD_BG)
        pdf.rect(cx, card_y, card_w, 20, "F")
        # coloured top strip
        pdf.set_fill_color(*col)
        pdf.rect(cx, card_y, card_w, 2, "F")
        # number
        pdf.set_xy(cx, card_y + 3)
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(*col)
        pdf.cell(card_w, 9, str(val), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        # label
        pdf.set_x(cx)
        pdf.set_font("Helvetica", "", 6)
        pdf.set_text_color(*TEXT_SEC)
        pdf.cell(card_w, 5, label.upper(), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(card_y + 26)

    # Pass rate bar
    bar_x, bar_w, bar_h = 14, 182, 5
    bar_y = pdf.get_y()
    pdf.set_fill_color(30, 42, 56)
    pdf.rect(bar_x, bar_y, bar_w, bar_h, "F")
    fill_w = int(bar_w * score / 100)
    # gradient-ish: red→yellow→green
    if score >= 80:   bar_col = ACCENT
    elif score >= 60: bar_col = YELLOW
    else:             bar_col = RED
    pdf.set_fill_color(*bar_col)
    pdf.rect(bar_x, bar_y, fill_w, bar_h, "F")
    pdf.set_y(bar_y + bar_h + 2)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*TEXT_SEC)
    pdf.cell(0, 4, f"Overall audit pass rate: {score}%  ({passed}/{total} controls passed on first audit)",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ── Detailed Results ─────────────────────────────────────────
    pdf.section_heading("Detailed Audit Results")

    # Table header
    pdf.set_fill_color(*CARD_BG)
    pdf.rect(10, pdf.get_y(), 190, 7, "F")
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*TEXT_SEC)
    pdf.set_x(14)
    pdf.cell(10,  7, "#",        border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(80,  7, "Control",  border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(25,  7, "Audit",    border=0, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(25,  7, "Remed.",   border=0, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(50,  7, "Output (truncated)", border=0, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_draw_color(*LIGHT_LINE)

    for idx, item in enumerate(results):
        if pdf.get_y() > 265:
            pdf.add_page()

        audit = item.get("audit") or {}
        remed = item.get("remediation")
        title = item.get("title") or item.get("script_id") or f"Script {idx+1}"

        audit_pass = audit.get("passed", False)
        audit_skip = audit.get("skipped", False)
        remed_pass = remed and remed.get("passed", False)
        remed_skip = remed and remed.get("skipped", False)

        # Audit status
        if audit_skip:
            a_label, a_col = "SKIP",  YELLOW
        elif audit_pass:
            a_label, a_col = "PASS",  ACCENT
        else:
            a_label, a_col = "FAIL",  RED

        # Remediation status
        if remed is None:
            r_label, r_col = "—",    TEXT_MUTED
        elif remed_skip:
            r_label, r_col = "SKIP", YELLOW
        elif remed_pass:
            r_label, r_col = "FIXED", ACCENT
        else:
            r_label, r_col = "FAIL",  RED

        # Row background alternating
        row_y = pdf.get_y()
        if idx % 2 == 0:
            pdf.set_fill_color(14, 20, 28)
            pdf.rect(10, row_y, 190, 10, "F")

        # Output snippet (first 60 chars)
        a_out = (audit.get("stdout") or "").strip().replace("\n", " ")
        r_out = (remed.get("stdout") or "").strip().replace("\n", " ") if remed else ""
        
        if r_out and not remed_skip:
            stdout = f"Audit: {a_out[:30]}... | Rem: {r_out[:30]}..."
        else:
            stdout = a_out[:60]

        pdf.set_xy(14, row_y + 1)
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(*TEXT_SEC)
        pdf.cell(10, 8, str(idx + 1), new_x=XPos.RIGHT, new_y=YPos.TOP)

        pdf.set_text_color(*TEXT_PRI)
        pdf.cell(80, 8, title[:48], new_x=XPos.RIGHT, new_y=YPos.TOP)

        # Audit badge
        pdf.set_fill_color(*a_col)
        pdf.set_text_color(*DARK_BG)
        pdf.set_font("Helvetica", "B", 7)
        pdf.cell(24, 5, a_label, align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)

        # Remediation badge
        if r_label == "—":
            pdf.set_fill_color(25, 36, 48)
            pdf.set_text_color(*TEXT_MUTED)
        else:
            pdf.set_fill_color(*r_col)
            pdf.set_text_color(*DARK_BG)
        pdf.cell(24, 5, r_label, align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)

        # Output snippet
        pdf.set_font("Helvetica", "", 6.5)
        pdf.set_text_color(*TEXT_MUTED)
        pdf.cell(50, 8, stdout or "—", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # Divider line
        pdf.set_draw_color(*LIGHT_LINE)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())

    # ── Closing note ─────────────────────────────────────────────
    pdf.ln(6)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "I", 7.5)
    pdf.set_text_color(*TEXT_MUTED)
    pdf.cell(0, 5,
             "This report was automatically generated by the CIS Audit Security Platform. "
             "Results reflect the system state at the time of the scan.",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    return bytes(pdf.output())
