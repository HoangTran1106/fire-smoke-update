from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_FILE = "answer/r1-8_response.docx"

doc = Document()

# ── Normal style ──────────────────────────────────────────────
style = doc.styles["Normal"]
style.font.name = "Times New Roman"
style.font.size = Pt(12)

def add_para(text, bold=False, italic=False, space_before=0, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    run = p.add_run(text)
    run.bold   = bold
    run.italic = italic
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    return p

def shade_cell(cell, hex_color):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)

def set_cell_text(cell, text, bold=False, center=False, font_size=11):
    cell.text = ""
    run = cell.paragraphs[0].add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(font_size)
    if center:
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

# ── Reviewer comment ──────────────────────────────────────────
add_para("Reviewer's Comment:", bold=True, space_before=0, space_after=4)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.left_indent = Inches(0.4)
run = p.add_run(
    '"The manuscript should include conventional computer-vision evaluation metrics '
    'such as precision, recall, F1-score, false-positive rate, false-negative rate, '
    'mAP, ID switches, MOTA, HOTA, or tracking stability metrics to allow readers to '
    'relate the proposed framework to established benchmarks."'
)
run.italic = True
run.font.name = "Times New Roman"
run.font.size = Pt(12)

# ── Response ──────────────────────────────────────────────────
add_para("Response:", bold=True, space_before=4, space_after=4)
add_para(
    "We appreciate the reviewer's suggestion. The table below summarizes all computable "
    "metrics from our dataset, along with the reason certain standard metrics cannot be computed.",
    space_after=8
)

# ── Table ─────────────────────────────────────────────────────
headers = ["Metric", "Value", "Status"]
rows = [
    ["Precision (overall)",             "0.5859",           "✓ Computed"],
    ["Precision @ conf ≥ 0.70",         "0.8495",           "✓ Computed"],
    ["Precision @ conf ≥ 0.80",         "0.9767",           "✓ Computed"],
    ["mAP (5 annotated videos)",        "0.7141",           "✓ Computed"],
    ["Track fragmentation rate",        "66.0% (681/1,032)","✓ Computed"],
    ["Mean track length",               "16.9 frames",      "✓ Computed"],
    ["BBox consistency (CoV)",          "0.098 (all stable)","✓ Computed"],
    ["Recall, F1, FPR, FNR",           "—",                "✗ Requires exhaustive per-frame GT"],
    ["MOTA, HOTA, ID Switches",        "—",                "✗ Requires GT bboxes with stable object IDs"],
]

tbl = doc.add_table(rows=1 + len(rows), cols=3)
tbl.style = "Table Grid"
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

# column widths
col_widths = [Inches(2.6), Inches(1.8), Inches(2.8)]
for i, width in enumerate(col_widths):
    for cell in tbl.columns[i].cells:
        cell.width = width

# header row
for j, h in enumerate(headers):
    cell = tbl.rows[0].cells[j]
    shade_cell(cell, "1F3864")
    set_cell_text(cell, h, bold=True, center=True)
    cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

# data rows
for i, row_data in enumerate(rows):
    bg = "D9E1F2" if i % 2 == 0 else "FFFFFF"
    for j, val in enumerate(row_data):
        cell = tbl.rows[i + 1].cells[j]
        shade_cell(cell, bg)
        center = j > 0
        set_cell_text(cell, val, center=center)

# ── Closing note ──────────────────────────────────────────────
add_para("", space_before=0, space_after=4)
add_para(
    "Our dataset provides human-verified annotations only for frames where the model "
    "produced a detection — exhaustive ground-truth labeling of all frames (including "
    "missed objects) was not performed. Without this, Recall, F1, FPR, FNR, MOTA, HOTA, "
    "and IDSW cannot be computed. We acknowledge this limitation and propose full GT "
    "annotation of a representative subset as future work.",
    space_after=0
)

doc.save(OUT_FILE)
print("Done ->", OUT_FILE)
