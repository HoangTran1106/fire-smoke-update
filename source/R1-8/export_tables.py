import pandas as pd
import numpy as np
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DETECT_FILE  = "../../data/detect-change.xlsx"
TRACK_FILE   = "../../data/tracking-change.xlsx"
OUT_FILE     = "answer/r1-8_tables.xlsx"

print("Loading data...")
df_det = pd.read_excel(DETECT_FILE, sheet_name="Sheet1")
df_trk = pd.read_excel(TRACK_FILE,  sheet_name="Sheet1")

# ── Detection basics ──────────────────────────────────────────
TP_total = int(df_det["Annotation"].sum())
FP_total = int((~df_det["Annotation"]).sum())
N_total  = len(df_det)
precision_overall = TP_total / N_total

# ── AP per video ──────────────────────────────────────────────
ap_scores = {}
for src, grp in df_det.groupby("source_file"):
    g = grp.sort_values("Confidence", ascending=False).reset_index(drop=True)
    tp_arr    = g["Annotation"].astype(int).values
    tp_cumsum = np.cumsum(tp_arr)
    total_preds = np.arange(1, len(tp_arr) + 1)
    prec      = tp_cumsum / total_preds
    gt_proxy  = tp_arr.sum()
    if gt_proxy == 0:
        ap_scores[src] = 0.0
        continue
    rec = tp_cumsum / gt_proxy
    ap  = 0.0
    for r_thresh in np.linspace(0, 1, 101):
        p_at_r = prec[rec >= r_thresh]
        ap += p_at_r.max() if len(p_at_r) > 0 else 0.0
    ap_scores[src] = ap / 101

valid_aps = [v for v in ap_scores.values() if v > 0]
mAP_valid = float(np.mean(valid_aps))
mAP_all   = float(np.mean(list(ap_scores.values())))

# ── Tracking metrics ──────────────────────────────────────────
n_tracks          = df_trk["Track_ID"].nunique()
n_frames_detected = df_trk["Frame_Number"].nunique()
frame_min         = int(df_trk["Frame_Number"].min())
frame_max         = int(df_trk["Frame_Number"].max())
frame_span        = frame_max - frame_min + 1
track_len         = df_trk.groupby("Track_ID")["Frame_Number"].count()

frag_count  = 0
gap_lengths = []
for tid, grp in df_trk.groupby("Track_ID"):
    frames = sorted(grp["Frame_Number"].unique())
    if len(frames) < 2:
        continue
    diffs = [frames[i+1] - frames[i] for i in range(len(frames)-1)]
    gaps  = [d - 1 for d in diffs if d > 1]
    if gaps:
        frag_count += 1
        gap_lengths.extend(gaps)

track_w_cv = df_trk.groupby("Track_ID").apply(
    lambda g: g["Width"].std() / g["Width"].mean() if g["Width"].mean() > 0 else 0.0
)
class_switch = df_trk.groupby("Track_ID")["Class"].nunique()
tpf          = df_trk.groupby("Frame_Number")["Track_ID"].nunique()
ann_cov      = df_trk["file_exists_annotation"].mean()

# ── Style helpers ─────────────────────────────────────────────
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(bold=True, color="FFFFFF", size=11)
ALT_FILL = PatternFill("solid", fgColor="D9E1F2")
NA_FILL  = PatternFill("solid", fgColor="F2F2F2")
thin     = Side(style="thin", color="AAAAAA")
BORDER   = Border(left=thin, right=thin, top=thin, bottom=thin)

def style_ws(ws):
    for cell in ws[1]:
        cell.fill      = HDR_FILL
        cell.font      = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = BORDER
    ws.row_dimensions[1].height = 28
    for i, row in enumerate(ws.iter_rows(min_row=2)):
        for cell in row:
            val  = str(cell.value) if cell.value is not None else ""
            fill = NA_FILL if "Not computable" in val else (ALT_FILL if i % 2 == 0 else PatternFill())
            cell.fill      = fill
            cell.border    = BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for col in ws.columns:
        w = max(len(str(c.value)) if c.value else 0 for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(w + 3, 14), 50)

print(f"Exporting -> {OUT_FILE} ...")
with pd.ExcelWriter(OUT_FILE, engine="openpyxl") as writer:

    # ── Table 1: Detection metrics ────────────────────────────
    t1 = pd.DataFrame([
        ["Total predictions",              N_total,                          ""],
        ["True Positives (TP)",            TP_total,                         "Annotation = True"],
        ["False Positives (FP)",           FP_total,                         "Annotation = False"],
        ["Precision = TP / (TP+FP)",       round(precision_overall, 4),      "Overall, all videos"],
        ["mAP (5 annotated videos)",       round(mAP_valid, 4),              "101-pt interp; excl. test2"],
        ["mAP (all 6 videos)",             round(mAP_all,   4),              "test2 AP=0 included"],
        ["Recall",                         "Not computable",                  "Need exhaustive per-frame GT"],
        ["F1-score",                       "Not computable",                  "Requires Recall"],
        ["False Positive Rate (FPR)",      "Not computable",                  "Need GT negatives (TN)"],
        ["False Negative Rate (FNR)",      "Not computable",                  "Need GT missed objects (FN)"],
    ], columns=["Metric", "Value", "Note"])
    t1.to_excel(writer, sheet_name="T1_Detection", index=False)
    style_ws(writer.sheets["T1_Detection"])

    # ── Table 2: Precision @ confidence threshold ─────────────
    thresh_rows = []
    for thresh in [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
        sub = df_det[df_det["Confidence"] >= thresh]
        tp  = int(sub["Annotation"].sum())
        fp  = len(sub) - tp
        p   = round(tp / len(sub), 4) if len(sub) > 0 else 0.0
        thresh_rows.append([thresh, len(sub), tp, fp, p])
    t2 = pd.DataFrame(thresh_rows, columns=["Conf. Threshold", "Predictions", "TP", "FP", "Precision"])
    t2.to_excel(writer, sheet_name="T2_Precision_Threshold", index=False)
    style_ws(writer.sheets["T2_Precision_Threshold"])

    # ── Table 3: AP per video ─────────────────────────────────
    ap_rows = []
    for src, ap in ap_scores.items():
        gt_p  = int(df_det[df_det["source_file"] == src]["Annotation"].sum())
        n_p   = int((df_det["source_file"] == src).sum())
        note  = "No annotations — excluded from mAP(5)" if ap == 0 else ""
        ap_rows.append([src, gt_p, n_p, round(ap, 4), note])
    ap_rows.append(["mAP (5 videos, excl. test2)", "—", "—", round(mAP_valid, 4), ""])
    ap_rows.append(["mAP (all 6 videos)",           "—", "—", round(mAP_all,   4), "test2 AP=0 included"])
    t3 = pd.DataFrame(ap_rows, columns=["Video", "GT (proxy)", "Predictions", "AP", "Note"])
    t3.to_excel(writer, sheet_name="T3_AP_per_Video", index=False)
    style_ws(writer.sheets["T3_AP_per_Video"])

    # ── Table 4: Tracking stability ───────────────────────────
    t4 = pd.DataFrame([
        ["Unique tracks",                          n_tracks,                                          ""],
        ["Mean track length (frames)",             round(float(track_len.mean()), 1),                 ""],
        ["Median track length (frames)",           float(track_len.median()),                         ""],
        ["Max track length (frames)",              int(track_len.max()),                              ""],
        ["Frame coverage rate",                    round(n_frames_detected / frame_span, 4),          f"{n_frames_detected}/{frame_span} frames"],
        ["Fragmented tracks",                      f"{frag_count} / {n_tracks}",                      f"{frag_count/n_tracks:.1%}"],
        ["Mean gap length (frames)",               round(float(np.mean(gap_lengths)), 1),             ""],
        ["Median gap length (frames)",             round(float(np.median(gap_lengths)), 1),           ""],
        ["Max gap length (frames)",                max(gap_lengths),                                  ""],
        ["BBox width CoV — mean",                  round(float(track_w_cv.mean()), 4),                "CoV = std/mean; <0.5 = stable"],
        ["Tracks with CoV > 0.5 (unstable)",       int((track_w_cv > 0.5).sum()),                    ""],
        ["Annotation coverage (frame-level)",      f"{ann_cov:.1%}",                                  ""],
        ["Class switches across frames",           int((class_switch > 1).sum()),                     "Should be 0"],
        ["Mean confidence",                        round(float(df_trk["Confidence"].mean()), 4),      ""],
        ["MOTA",                                   "Not computable",                                   "Need per-frame GT bboxes + IDs"],
        ["HOTA",                                   "Not computable",                                   "Need per-frame GT bboxes + IDs"],
        ["ID Switches (IDSW)",                     "Not computable",                                   "Need GT object IDs across frames"],
    ], columns=["Metric", "Value", "Note"])
    t4.to_excel(writer, sheet_name="T4_Tracking", index=False)
    style_ws(writer.sheets["T4_Tracking"])

print("Done! ->", OUT_FILE)
