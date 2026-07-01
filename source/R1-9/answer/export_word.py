from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# --- Page margins ---
for section in doc.sections:
    section.left_margin   = Inches(1)
    section.right_margin  = Inches(1)
    section.top_margin    = Inches(1)
    section.bottom_margin = Inches(1)

# --- Styles ---
style = doc.styles["Normal"]
style.font.name = "Times New Roman"
style.font.size = Pt(11)

def heading(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(11)
    return p

def body(text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    return p

def shade_cell(cell, hex_color):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)

def make_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"

    # header row
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = h
        shade_cell(cell, "4A235A")
        run = cell.paragraphs[0].runs[0]
        run.bold       = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size  = Pt(10)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cell.vertical_alignment      = WD_ALIGN_VERTICAL.CENTER

    # data rows
    ALT = "E8DAEF"
    for ri, row in enumerate(rows):
        fill = ALT if ri % 2 == 0 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = table.rows[ri + 1].cells[ci]
            cell.text = str(val)
            shade_cell(cell, fill)
            cell.paragraphs[0].runs[0].font.size = Pt(10)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cell.vertical_alignment      = WD_ALIGN_VERTICAL.CENTER

    # column widths
    if col_widths:
        for ci, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[ci].width = Inches(w)
    return table

# ── Title ──────────────────────────────────────────────────────
p = doc.add_paragraph()
run = p.add_run("Response to Reviewer #1, Concern #9")
run.bold = True
run.font.size = Pt(13)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph()

body("We have revised the heatmap analysis with full statistical reporting. Results are summarised below.")
doc.add_paragraph()

# ── Table 1 ────────────────────────────────────────────────────
heading("Table 1. Bin configuration and bin-fill statistics (paper 10×10 grid).")
make_table(
    headers=["Heatmap", "Bin size (tilt × Y)", "Total bins", "OK (n≥3)", "Sparse (n<3)", "Empty", "Mean n/bin"],
    rows=[
        ["tilt vs. altitude", "3.10° × 7.01 m",    "100", "43", "0", "57", "1,947"],
        ["tilt vs. h-speed",  "3.10° × 0.56 m/s",  "100", "32", "0", "68", "2,664"],
        ["tilt vs. v-speed",  "3.10° × 0.51 m/s",  "100", "32", "1", "67", "2,668"],
    ],
    col_widths=[1.5, 1.6, 0.8, 0.7, 0.8, 0.6, 0.8],
)
doc.add_paragraph()
body("Sparse bins (n < 3) are excluded from optimal-bin selection. Empty bins are concentrated in high-tilt, high-speed regions consistent with the flight protocol.")
doc.add_paragraph()

# ── Table 2 ────────────────────────────────────────────────────
heading("Table 2. Within-bin variance and CI for the optimal bin (paper 10×10).")
make_table(
    headers=["Heatmap", "Optimal bin (tilt × Y)", "n", "Mean", "Median", "Std", "IQR", "Skewness", "95% CI"],
    rows=[
        ["tilt vs. altitude", "3.10–6.21° × 0.51–7.57 m",       "42,054", "31,217", "5,819",  "92,167",  "38,607", "3.14", "[30,336 – 32,098]"],
        ["tilt vs. h-speed",  "3.10–6.21° × −0.10–0.46 m/s",    "47,724", "27,831", "5,071",  "87,018",  "30,237", "3.40", "[27,051 – 28,612]"],
        ["tilt vs. v-speed",  "−0.03–3.10° × 0.51–1.02 m/s",    "578",    "54,466", "445",    "136,298", "36,766", "3.10", "[43,331 – 65,601]"],
    ],
    col_widths=[1.2, 1.7, 0.5, 0.7, 0.7, 0.8, 0.7, 0.7, 1.1],
)
doc.add_paragraph()
body("CIs computed via Student-t (95%, two-tailed). The wide CI for tilt vs. v-speed reflects smaller n and higher variance; the median is reported as the primary descriptor for all skewed distributions.")
doc.add_paragraph()

# ── Table 3 ────────────────────────────────────────────────────
heading("Table 3. Sensitivity of optimal bin across three grid resolutions.")
make_table(
    headers=["Heatmap", "Coarse 8×8 (3.88°)", "Paper 10×10 (3.10°)", "Fine 12×12 (2.58°)", "Stable?"],
    rows=[
        ["tilt vs. altitude",
         "3.88–7.75° × 0.40–9.16 m",
         "3.10–6.21° × 0.51–7.57 m",
         "2.59–5.17° × 0.40–6.24 m",
         "Low-tilt zone consistent ✓"],
        ["tilt vs. h-speed",
         "0.00–3.88° × −0.10–0.60 m/s",
         "3.10–6.21° × −0.10–0.46 m/s",
         "2.59–5.17° × −0.10–0.37 m/s",
         "Y lower bound stable at −0.10 ✓"],
        ["tilt vs. v-speed",
         "0.00–3.88° × 0.64–1.28 m/s",
         "−0.03–3.10° × 0.51–1.02 m/s",
         "0.00–2.59° × 0.43–0.85 m/s",
         "Low-tilt, low-v zone consistent ✓"],
    ],
    col_widths=[1.2, 1.5, 1.5, 1.5, 1.7],
)
doc.add_paragraph()
body("Boundary coordinates shift proportionally with bin width (expected for continuous-domain discretisation), but the physical envelope — low tilt (0°–8°), low altitude/speed — is robust across all three resolutions. Full bin-level statistics for all configurations are provided in the supplementary file (sheets S1–S9).")

# ── Save ───────────────────────────────────────────────────────
out = r"F:\Hoang\Projects\fire-smoke-project\source\R1-9\answer\R1C9_response.docx"
doc.save(out)
print(f"Saved: {out}")
