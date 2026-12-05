# export.py - turn a report into a Word file and a PDF, with a chart.
import io
import re
from collections import Counter
from urllib.parse import urlparse

import matplotlib
matplotlib.use("Agg")            # draw charts without opening a window
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from docx import Document
from docx.shared import Inches
from fpdf import FPDF


def citation_counts(report):
    body = report.split("Sources:")[0]
    counts = Counter()
    for group in re.findall(r"\[([\d,\s]+)\]", body):
        for n in group.split(","):
            if n.strip():
                counts[int(n)] += 1
    return counts


def make_chart(report, sources):
    """Bar chart: how often the report used each website."""
    counts = citation_counts(report)
    per_site = Counter()
    for n, c in counts.items():
        if 1 <= n <= len(sources):
            per_site[urlparse(sources[n - 1]["url"]).netloc.replace("www.", "")] += c
    top = per_site.most_common(8)[::-1]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    if top:
        ax.barh([s for s, _ in top], [c for _, c in top], color="#6C4CF1")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Times cited in the report")
    ax.set_title("Which websites the report relied on")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def _add_runs(paragraph, text):
    for i, part in enumerate(re.split(r"\*\*", text)):
        run = paragraph.add_run(part)
        run.bold = i % 2 == 1


def make_docx(goal, report, sources):
    doc = Document()
    doc.add_heading("AMOUR Research Report", level=0)
    doc.add_paragraph(f"Goal: {goal}")
    body = report.split("Sources:")[0]
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            doc.add_heading(line.lstrip("#").strip().strip("*"), level=2)
        elif re.match(r"^[\*\-•] ", line):
            _add_runs(doc.add_paragraph(style="List Bullet"), line[2:])
        elif re.match(r"^\d+\. ", line):
            _add_runs(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", line))
        else:
            _add_runs(doc.add_paragraph(), line)
    if sources:
        doc.add_heading("Chart", level=2)
        doc.add_picture(make_chart(report, sources), width=Inches(6))
        doc.add_heading("Sources", level=2)
        for i, s in enumerate(sources, start=1):
            doc.add_paragraph(f"[{i}] {s['title']} - {s['url']}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _latin(text):
    # The built-in PDF font only knows basic characters, so replace the rest
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace(
        "”", '"').replace("–", "-").replace("—", "-").replace("•", "-")
    return text.encode("latin-1", "replace").decode("latin-1")


def make_pdf(goal, report, sources):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(108, 76, 241)
    pdf.multi_cell(0, 10, "AMOUR Research Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "I", 11)
    pdf.multi_cell(0, 7, _latin(f"Goal: {goal}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for line in report.split("Sources:")[0].splitlines():
        line = line.strip()
        if not line:
            pdf.ln(2)
            continue
        if line.startswith("#"):
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(0, 8, _latin(line.lstrip("#").strip().strip("*")), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font("Helvetica", "", 11)
            line = re.sub(r"^[\*\-•] ", "- ", line)
            pdf.multi_cell(0, 6, _latin(line), markdown=True, new_x="LMARGIN", new_y="NEXT")
    if sources:
        pdf.add_page()
        pdf.image(make_chart(report, sources), w=180)
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Sources", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for i, s in enumerate(sources, start=1):
            pdf.multi_cell(0, 5, _latin(f"[{i}] {s['title']} - {s['url']}"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
