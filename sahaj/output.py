"""STEP 8 - Deliver the output: readable for people, parsable for machines.

  * JSON   - AgentReply.model_dump_json() for the app / API
  * Markdown -> PDF - a printable "PHC visit slip" with the booking and
    medicine reminders, built from the user's long-term memory.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .config import CARD, OUTPUT_DIR
from .memory import PROFILES
from .schemas import AgentReply


def to_json(reply: AgentReply) -> str:
    return reply.model_dump_json(indent=2)


def slip_markdown(user_id: str) -> str:
    p = PROFILES.get(user_id)
    lines = [f"# {CARD.name} - PHC Visit Slip", "",
             f"Generated: {datetime.now():%d %b %Y, %I:%M %p}  |  User: {user_id}", ""]
    if p["appointments"]:
        a = p["appointments"][-1]
        lines += ["## Appointment", "",
                  f"- **Token:** {a['token']}", f"- **Doctor:** {a['doctor']}",
                  f"- **When:** {a['day']} at {a['slot']}", "- **Where:** PHC Shankarpally (demo)",
                  f"- **Bring:** {a['bring']}", ""]
    else:
        lines += ["## Appointment", "", "- No appointment booked yet.", ""]
    lines += ["## Medicine reminders", ""]
    if p["reminders"]:
        for r in p["reminders"]:
            food = "" if r["food"] == "any" else f", {r['food']} food"
            lines.append(f"- **{r['medicine']}:** {', '.join(r['times'])}{food}")
    else:
        lines.append("- No reminders saved.")
    lines += ["", "## Help", "", "- Ambulance: **108**", "- ASHA worker: 98480 12345 (demo)", "",
              "_This slip is guidance, not a diagnosis. Demo data for an HCI course prototype._"]
    return "\n".join(lines)


def markdown_to_pdf(md: str, path: Path) -> Path:
    """Very small Markdown -> PDF renderer (headings, bullets, bold, italics) with reportlab."""
    import re

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    ss = getSampleStyleSheet()
    teal = colors.HexColor("#0B6B57")
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=teal, fontSize=16, spaceAfter=6, alignment=0)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=teal, fontSize=12, spaceBefore=8, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=10, leading=14)
    bullet = ParagraphStyle("li", parent=body, leftIndent=10, bulletIndent=0)

    def inline(t: str) -> str:
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        return re.sub(r"_(.+?)_", r"<i>\1</i>", t)

    flow = []
    for line in md.splitlines():
        if line.startswith("# "):
            flow.append(Paragraph(inline(line[2:]), h1))
        elif line.startswith("## "):
            flow.append(Paragraph(inline(line[3:]), h2))
        elif line.startswith("- "):
            flow.append(Paragraph(inline(line[2:]), bullet, bulletText="•"))
        elif line.strip():
            flow.append(Paragraph(inline(line), body))
        else:
            flow.append(Spacer(1, 3 * mm))
    SimpleDocTemplate(str(path), pagesize=A5, leftMargin=12 * mm, rightMargin=12 * mm,
                      topMargin=12 * mm, bottomMargin=12 * mm, title="SahajSwasthya visit slip").build(flow)
    return path


def make_slip_pdf(user_id: str) -> str:
    path = OUTPUT_DIR / f"slip_{user_id}_{datetime.now():%Y%m%d_%H%M%S}.pdf"
    markdown_to_pdf(slip_markdown(user_id), path)
    return str(path)
