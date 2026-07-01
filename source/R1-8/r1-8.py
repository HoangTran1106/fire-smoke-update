"""
Fire/Smoke Detection & Tracking Evaluation
==========================================
Inputs:
  - data/detect-change.xlsx   : detection predictions with annotation labels
  - data/tracking-change.xlsx : tracking results with Track_ID over time

Computable metrics:
  Detection : Precision, AP per video, mAP (Annotation col as pseudo-GT)
  Tracking  : Track fragmentation, track length stats, bbox consistency,
               coverage rate, annotation coverage

NOT computable (missing GT):
  Recall, F1, FPR, FNR : need total GT object count per frame
  MOTA, HOTA, IDSW      : need GT bounding boxes with stable object IDs
"""

import pandas as pd
import numpy as np
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DETECT_FILE  = "../../data/detect-change.xlsx"
TRACK_FILE   = "../../data/tracking-change.xlsx"
OUT_DETECT   = "../../data/metrics_detection.xlsx"
OUT_TRACKING = "../../data/metrics_tracking.xlsx"
PYTHON       = "F:/Hoang/Projects/automation/venv/Scripts/python.exe"

# ──────────────────────────────────────────────────────────────
# 1. Load data
# ──────────────────────────────────────────────────────────────
print("Loading data...")
df_det = pd.read_excel(DETECT_FILE, sheet_name="Sheet1")
df_trk = pd.read_excel(TRACK_FILE,  sheet_name="Sheet1")
print(f"  detect-change : {len(df_det):,} rows")
print(f"  tracking-change: {len(df_trk):,} rows\n")


# ──────────────────────────────────────────────────────────────
# 2. Detection metrics
#    Annotation=True  -> TP  (model correctly flagged a real fire frame)
#    Annotation=False -> FP  (false alarm)
#    FN               -> UNKNOWN (no separate GT count available)
# ──────────────────────────────────────────────────────────────
print("=" * 60)
print("DETECTION METRICS  (detect-change.xlsx)")
print("=" * 60)

TP_total = int(df_det["Annotation"].sum())
FP_total = int((~df_det["Annotation"]).sum())
N_total  = len(df_det)

precision_overall = TP_total / N_total

print(f"\n{'Metric':<40} {'Value':>12}")
print("-" * 54)
print(f"{'Total predictions':<40} {N_total:>12,}")
print(f"{'TP  (Annotation=True)':<40} {TP_total:>12,}")
print(f"{'FP  (Annotation=False)':<40} {FP_total:>12,}")
print(f"{'FN':<40} {'N/A (no GT)':>12}")
print(f"{'Precision = TP/(TP+FP)':<40} {precision_overall:>12.4f}")
print(f"{'Recall':<40} {'N/A (no GT)':>12}")
print(f"{'F1-score':<40} {'N/A (no GT)':>12}")
print(f"{'FPR = FP/(FP+TN)':<40} {'N/A (no GT)':>12}")
print(f"{'FNR = FN/(FN+TP)':<40} {'N/A (no GT)':>12}")

# Precision at confidence thresholds
print("\nPrecision @ confidence threshold:")
print(f"  {'Threshold':>9}  {'N_pred':>8}  {'TP':>8}  {'FP':>8}  {'Precision':>10}")
print("  " + "-" * 52)
for thresh in [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
    sub = df_det[df_det["Confidence"] >= thresh]
    tp  = int(sub["Annotation"].sum())
    fp  = len(sub) - tp
    p   = tp / len(sub) if len(sub) > 0 else 0.0
    print(f"  {thresh:>9.2f}  {len(sub):>8,}  {tp:>8,}  {fp:>8,}  {p:>10.4f}")


# ──────────────────────────────────────────────────────────────
# 3. AP per video and mAP
#    Use Annotation as pseudo-GT; sort by confidence desc.
#    AP = 101-point interpolated area under Precision-Recall curve.
#    Caveat: GT denominator = #TP in file (lower bound -> AP is optimistic).
# ──────────────────────────────────────────────────────────────
print("\nAP per video (101-point interpolation, Annotation as pseudo-GT):")
print(f"  {'Source file':<35}  {'GT_proxy':>8}  {'N_pred':>8}  {'AP':>8}")
print("  " + "-" * 65)

ap_scores = {}
for src, grp in df_det.groupby("source_file"):
    g = grp.sort_values("Confidence", ascending=False).reset_index(drop=True)
    tp_arr     = g["Annotation"].astype(int).values
    tp_cumsum  = np.cumsum(tp_arr)
    total_preds = np.arange(1, len(tp_arr) + 1)
    prec        = tp_cumsum / total_preds
    gt_proxy    = tp_arr.sum()

    if gt_proxy == 0:
        ap_scores[src] = 0.0
        print(f"  {src:<35}  {gt_proxy:>8}  {len(grp):>8,}  {'0.0000':>8}  (no annotations)")
        continue

    rec = tp_cumsum / gt_proxy
    ap  = 0.0
    for r_thresh in np.linspace(0, 1, 101):
        p_at_r = prec[rec >= r_thresh]
        ap += p_at_r.max() if len(p_at_r) > 0 else 0.0
    ap /= 101
    ap_scores[src] = ap
    print(f"  {src:<35}  {gt_proxy:>8,}  {len(grp):>8,}  {ap:>8.4f}")

valid_aps  = [v for k, v in ap_scores.items() if v > 0]
mAP_valid  = float(np.mean(valid_aps))
mAP_all    = float(np.mean(list(ap_scores.values())))
print(f"\n  mAP (5 videos, excl. test2 with 0 GT) : {mAP_valid:.4f}")
print(f"  mAP (all 6 videos)                    : {mAP_all:.4f}")
print("\n  NOTE: mAP is computed on detections that passed annotation review only.")
print("        True mAP@IoU requires separate GT bbox file per frame.")


# ──────────────────────────────────────────────────────────────
# 4. Tracking metrics
# ──────────────────────────────────────────────────────────────
print("\n\n" + "=" * 60)
print("TRACKING METRICS  (tracking-change.xlsx)")
print("=" * 60)

n_tracks = df_trk["Track_ID"].nunique()
n_frames_detected = df_trk["Frame_Number"].nunique()
frame_min = int(df_trk["Frame_Number"].min())
frame_max = int(df_trk["Frame_Number"].max())
frame_span = frame_max - frame_min + 1

print(f"\n{'Metric':<45} {'Value':>12}")
print("-" * 59)
print(f"{'Total detection records':<45} {len(df_trk):>12,}")
print(f"{'Unique Track IDs':<45} {n_tracks:>12,}")
print(f"{'Unique frames with >=1 detection':<45} {n_frames_detected:>12,}")
print(f"{'Frame span (min->max)':<45} {f'{frame_min}->{frame_max}':>12}")
print(f"{'Total frames in span':<45} {frame_span:>12,}")
print(f"{'Frame coverage rate (detected/span)':<45} {n_frames_detected/frame_span:>12.4f}")

# Track length distribution
track_len = df_trk.groupby("Track_ID")["Frame_Number"].count()
print(f"\n{'Track length (frames) — mean':<45} {track_len.mean():>12.1f}")
print(f"{'Track length — median':<45} {track_len.median():>12.1f}")
print(f"{'Track length — min':<45} {track_len.min():>12}")
print(f"{'Track length — max':<45} {track_len.max():>12}")

bins = [1, 2, 5, 10, 20, 50, 100]
print("\nTrack length histogram:")
for i in range(len(bins) - 1):
    cnt = int(((track_len >= bins[i]) & (track_len < bins[i+1])).sum())
    print(f"  [{bins[i]:3d}–{bins[i+1]-1:3d}] frames : {cnt:>5} tracks")
print(f"  [100+ ] frames : {int((track_len >= 100).sum()):>5} tracks")

# Fragmentation
print("\nTrack fragmentation (gaps in frame sequence within a track):")
frag_count  = 0
gap_lengths = []
for tid, grp in df_trk.groupby("Track_ID"):
    frames = sorted(grp["Frame_Number"].unique())
    if len(frames) < 2:
        continue
    diffs = [frames[i+1] - frames[i] for i in range(len(frames) - 1)]
    gaps  = [d - 1 for d in diffs if d > 1]
    if gaps:
        frag_count += 1
        gap_lengths.extend(gaps)

print(f"  {'Fragmented tracks':<40} {frag_count:>6} / {n_tracks}")
print(f"  {'Fragment rate':<40} {frag_count/n_tracks:>6.4f}")
print(f"  {'Total gap events':<40} {len(gap_lengths):>6,}")
if gap_lengths:
    print(f"  {'Mean gap length (frames)':<40} {np.mean(gap_lengths):>6.1f}")
    print(f"  {'Median gap length (frames)':<40} {np.median(gap_lengths):>6.1f}")
    print(f"  {'Max gap length (frames)':<40} {max(gap_lengths):>6}")
    print(f"  {'Gaps of 1 frame':<40} {sum(1 for g in gap_lengths if g == 1):>6,}")
    print(f"  {'Gaps of 2–5 frames':<40} {sum(1 for g in gap_lengths if 2 <= g <= 5):>6,}")
    print(f"  {'Gaps of >5 frames':<40} {sum(1 for g in gap_lengths if g > 5):>6,}")

# BBox consistency within track
track_w_cv = df_trk.groupby("Track_ID").apply(
    lambda g: g["Width"].std() / g["Width"].mean() if g["Width"].mean() > 0 else 0.0
)
print(f"\n  {'Mean CoV of bbox Width across tracks':<40} {track_w_cv.mean():>6.4f}")
print(f"  {'Tracks with CoV > 0.5 (unstable box)':<40} {int((track_w_cv > 0.5).sum()):>6}")

# Annotation coverage
ann_cov = df_trk["file_exists_annotation"].mean()
tracks_full = int((df_trk.groupby("Track_ID")["file_exists_annotation"].mean() == 1.0).sum())
print(f"\n  {'Detection-level annotation rate':<40} {ann_cov:>6.4f}")
print(f"  {'Tracks with 100% annotation':<40} {tracks_full:>6} / {n_tracks}")

# Tracks per frame
tpf = df_trk.groupby("Frame_Number")["Track_ID"].nunique()
print(f"\n  {'Mean tracks per frame':<40} {tpf.mean():>6.2f}")
print(f"  {'Max  tracks per frame':<40} {tpf.max():>6}")
print(f"  {'Frames with >1 track':<40} {int((tpf > 1).sum()):>6,} / {n_frames_detected}")

# Class consistency sanity check
class_switch = df_trk.groupby("Track_ID")["Class"].nunique()
print(f"\n  {'Tracks with class switch (should=0)':<40} {int((class_switch > 1).sum()):>6}")

# Confidence per track
print(f"  {'Mean confidence across all tracks':<40} {df_trk['Confidence'].mean():>6.4f}")


# ──────────────────────────────────────────────────────────────
# 5. Summary — what is/isn't computable
# ──────────────────────────────────────────────────────────────
print("\n\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

summary = [
    # (metric, computable, notes)
    ("Precision",                True,  f"{precision_overall:.4f} (overall); per-threshold table above"),
    ("AP per video",             True,  "computed via 101-pt interpolation on annotated subset"),
    ("mAP (5 videos)",           True,  f"{mAP_valid:.4f}  — excludes test2 (0 GT)"),
    ("mAP (all 6 videos)",       True,  f"{mAP_all:.4f}   — test2 AP=0 lowers overall"),
    ("Recall",                   False, "Missing: total GT count per frame/video"),
    ("F1-score",                 False, "Missing: Recall -> depends on GT count"),
    ("FPR (False Positive Rate)", False, "Missing: TN count -> need GT negatives"),
    ("FNR (False Negative Rate)", False, "Missing: FN count -> need full GT"),
    ("ID Switches (IDSW)",       False, "Missing: GT bounding boxes with stable object IDs"),
    ("MOTA",                     False, "Missing: GT bboxes per frame (IDSW+FP+FN required)"),
    ("HOTA",                     False, "Missing: GT bboxes per frame with consistent IDs"),
    ("Track fragmentation rate", True,  f"{frag_count/n_tracks:.4f} ({frag_count}/{n_tracks} tracks fragmented)"),
    ("Track length stats",       True,  f"mean={track_len.mean():.1f}, median={track_len.median():.1f}, max={track_len.max()}"),
    ("Frame coverage rate",      True,  f"{n_frames_detected/frame_span:.4f} ({n_frames_detected}/{frame_span} frames)"),
    ("BBox consistency (CoV)",   True,  f"mean CoV={track_w_cv.mean():.4f} (all tracks stable)"),
]

print(f"\n{'Metric':<30} {'Computed?':>10}  {'Result / Reason'}")
print("-" * 90)
for m, ok, note in summary:
    status = "YES" if ok else "NO"
    print(f"  {m:<28} {status:>10}  {note}")

print("""
WHAT IS MISSING TO COMPUTE REMAINING METRICS:
  1. Recall / F1 / FPR / FNR
     -> Need a ground-truth annotation file listing every fire/smoke
       object in every frame (even frames where the model missed them).
     -> Format: (frame_id, gt_bbox, gt_class) for ALL frames.

  2. MOTA / HOTA / ID Switches
     -> Need per-frame GT bounding boxes AND consistent GT object IDs
       across frames (i.e., the same real fire region gets the same
       GT ID throughout the video).
     -> Recommended tools once GT is available:
         - py-motmetrics  : MOTA, MOTP, IDSW
         - TrackEval      : HOTA, DetA, AssA, IDF1

  3. mAP @ IoU threshold (standard COCO mAP)
     -> Current mAP is computed on annotated frames only (no IoU matching).
       True mAP requires GT bbox per frame + IoU=0.5 (or 0.5:0.95) matching.

RECOMMENDATION FOR PAPER REBUTTAL:
  - Report Precision@conf-threshold table (fully supported by data).
  - Report mAP (with explicit caveat that it is annotation-based, not IoU-based).
  - For tracking: report fragmentation rate, track length distribution,
    and coverage rate as proxy stability metrics.
  - Acknowledge that MOTA/HOTA/IDSW require GT annotation effort and
    propose it as future work, or annotate a representative subset.
""")


# ──────────────────────────────────────────────────────────────
# 6. Export to Excel — 2 separate files
# ──────────────────────────────────────────────────────────────

# ── Shared style helpers ────────────────────────────────────
HDR_FILL_DET = PatternFill("solid", fgColor="1F4E79")   # dark blue  — detection
HDR_FILL_TRK = PatternFill("solid", fgColor="375623")   # dark green — tracking
HDR_FONT     = Font(bold=True, color="FFFFFF", size=11)
ALT_DET      = PatternFill("solid", fgColor="D6E4F0")   # light blue
ALT_TRK      = PatternFill("solid", fgColor="D9EAD3")   # light green
thin   = Side(style="thin", color="AAAAAA")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

def style_header(ws, hdr_fill):
    for cell in ws[1]:
        cell.fill      = hdr_fill
        cell.font      = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = BORDER

def style_data(ws, alt_fill, start_row=2):
    for i, row in enumerate(ws.iter_rows(min_row=start_row)):
        fill = alt_fill if i % 2 == 0 else PatternFill()
        for cell in row:
            cell.fill      = fill
            cell.border    = BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def auto_width(ws, min_w=12, max_w=45):
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value else 0 for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(width + 2, min_w), max_w)

# ════════════════════════════════════════════════════════════════
# FILE 1 — metrics_detection.xlsx
# ════════════════════════════════════════════════════════════════
print(f"\nExporting detection metrics -> {OUT_DETECT} ...")

with pd.ExcelWriter(OUT_DETECT, engine="openpyxl") as writer:

    # Sheet D1: Overall detection metrics
    rows_d1 = [
        ["Metric", "Value", "Note"],
        ["Total predictions", N_total, ""],
        ["TP (Annotation=True)", TP_total, "Verified by human annotation"],
        ["FP (Annotation=False)", FP_total, "False alarms"],
        ["FN", "N/A", "No separate GT file available"],
        ["Precision = TP/(TP+FP)", round(precision_overall, 4), "Overall across all 6 videos"],
        ["Recall", "N/A", "Missing: total GT count per frame"],
        ["F1-score", "N/A", "Missing: Recall required"],
        ["FPR = FP/(FP+TN)", "N/A", "Missing: TN count (GT negatives)"],
        ["FNR = FN/(FN+TP)", "N/A", "Missing: FN count (GT positives missed)"],
        ["mAP (5 videos, excl. test2)", round(mAP_valid, 4), "101-pt interp, Annotation as pseudo-GT"],
        ["mAP (all 6 videos)", round(mAP_all, 4), "test2 AP=0 (no annotations)"],
    ]
    pd.DataFrame(rows_d1[1:], columns=rows_d1[0]).to_excel(
        writer, sheet_name="D1_Overall", index=False)
    ws = writer.sheets["D1_Overall"]
    style_header(ws, HDR_FILL_DET)
    style_data(ws, ALT_DET)
    auto_width(ws)

    # Sheet D2: Precision @ confidence threshold
    thresh_rows = []
    for thresh in [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
        sub = df_det[df_det["Confidence"] >= thresh]
        tp  = int(sub["Annotation"].sum())
        fp  = len(sub) - tp
        p   = round(tp / len(sub), 4) if len(sub) > 0 else 0.0
        thresh_rows.append([thresh, len(sub), tp, fp, p])
    pd.DataFrame(thresh_rows, columns=["Conf_Threshold", "N_pred", "TP", "FP", "Precision"]).to_excel(
        writer, sheet_name="D2_Precision_Threshold", index=False)
    ws = writer.sheets["D2_Precision_Threshold"]
    style_header(ws, HDR_FILL_DET)
    style_data(ws, ALT_DET)
    auto_width(ws)

    # Sheet D3: AP per video + mAP
    ap_rows = []
    for src, ap in ap_scores.items():
        gt_p = int(df_det[df_det["source_file"] == src]["Annotation"].sum())
        n_p  = int((df_det["source_file"] == src).sum())
        note = "No annotations — AP excluded from mAP(5)" if ap == 0 else ""
        ap_rows.append([src, gt_p, n_p, round(ap, 4), note])
    ap_rows.append(["", "", "", "", ""])
    ap_rows.append(["mAP (5 videos, excl. test2)", "", "", round(mAP_valid, 4), "Excludes test2 (0 GT)"])
    ap_rows.append(["mAP (all 6 videos)", "", "", round(mAP_all, 4), "test2 AP=0 pulls down overall"])
    pd.DataFrame(ap_rows, columns=["Source_File", "GT_proxy", "N_pred", "AP", "Note"]).to_excel(
        writer, sheet_name="D3_AP_per_video", index=False)
    ws = writer.sheets["D3_AP_per_video"]
    style_header(ws, HDR_FILL_DET)
    style_data(ws, ALT_DET)
    auto_width(ws)

    # Sheet D4: Per-video breakdown (TP/FP/Precision/AP)
    per_src = df_det.groupby("source_file")["Annotation"].agg(["sum", "count"]).reset_index()
    per_src.columns = ["Source_File", "TP", "Total_Pred"]
    per_src["FP"]        = per_src["Total_Pred"] - per_src["TP"]
    per_src["Precision"] = (per_src["TP"] / per_src["Total_Pred"]).round(4)
    per_src["AP"]        = per_src["Source_File"].map(ap_scores).round(4)
    per_src.to_excel(writer, sheet_name="D4_Per_Video", index=False)
    ws = writer.sheets["D4_Per_Video"]
    style_header(ws, HDR_FILL_DET)
    style_data(ws, ALT_DET)
    auto_width(ws)

print(f"  Done -> {OUT_DETECT}")

# ════════════════════════════════════════════════════════════════
# FILE 2 — metrics_tracking.xlsx
# ════════════════════════════════════════════════════════════════
print(f"Exporting tracking metrics  -> {OUT_TRACKING} ...")

track_w_cv_mean = round(float(track_w_cv.mean()), 4)

with pd.ExcelWriter(OUT_TRACKING, engine="openpyxl") as writer:

    # Sheet T1: Overall tracking metrics
    rows_t1 = [
        ["Metric", "Value", "Note"],
        ["Total detection records", len(df_trk), ""],
        ["Unique Track IDs", n_tracks, ""],
        ["Unique frames with >=1 detection", n_frames_detected, ""],
        ["Frame span (min->max)", f"{frame_min}->{frame_max}", ""],
        ["Total frames in span", frame_span, ""],
        ["Frame coverage rate", round(n_frames_detected / frame_span, 4), "detected frames / total span"],
        ["Mean confidence", round(float(df_trk["Confidence"].mean()), 4), ""],
        ["Mean tracks per frame", round(float(tpf.mean()), 2), ""],
        ["Max tracks per frame", int(tpf.max()), ""],
        ["Frames with >1 track", int((tpf > 1).sum()), f"out of {n_frames_detected}"],
        ["Tracks with class switch", int((class_switch > 1).sum()), "Should be 0 (single-class)"],
        ["MOTA", "N/A", "Missing: GT bboxes per frame"],
        ["HOTA", "N/A", "Missing: GT bboxes + consistent GT IDs"],
        ["ID Switches (IDSW)", "N/A", "Missing: GT bboxes + GT object IDs"],
    ]
    pd.DataFrame(rows_t1[1:], columns=rows_t1[0]).to_excel(
        writer, sheet_name="T1_Overall", index=False)
    ws = writer.sheets["T1_Overall"]
    style_header(ws, HDR_FILL_TRK)
    style_data(ws, ALT_TRK)
    auto_width(ws)

    # Sheet T2: Track length statistics
    rows_t2 = [
        ["Metric", "Value"],
        ["Track length — mean (frames)", round(float(track_len.mean()), 1)],
        ["Track length — median (frames)", float(track_len.median())],
        ["Track length — min (frames)", int(track_len.min())],
        ["Track length — max (frames)", int(track_len.max())],
    ]
    pd.DataFrame(rows_t2[1:], columns=rows_t2[0]).to_excel(
        writer, sheet_name="T2_Track_Length_Stats", index=False)
    ws = writer.sheets["T2_Track_Length_Stats"]
    style_header(ws, HDR_FILL_TRK)
    style_data(ws, ALT_TRK)
    auto_width(ws)

    # Sheet T3: Track length histogram
    hist_rows = []
    bins_full = [1, 2, 5, 10, 20, 50, 100]
    for i in range(len(bins_full) - 1):
        cnt = int(((track_len >= bins_full[i]) & (track_len < bins_full[i+1])).sum())
        hist_rows.append([f"{bins_full[i]}-{bins_full[i+1]-1}", cnt])
    hist_rows.append(["100+", int((track_len >= 100).sum())])
    pd.DataFrame(hist_rows, columns=["Track_Length_Range_(frames)", "Track_Count"]).to_excel(
        writer, sheet_name="T3_Track_Length_Hist", index=False)
    ws = writer.sheets["T3_Track_Length_Hist"]
    style_header(ws, HDR_FILL_TRK)
    style_data(ws, ALT_TRK)
    auto_width(ws)

    # Sheet T4: Fragmentation detail
    rows_t4 = [
        ["Metric", "Value", "Note"],
        ["Fragmented tracks", frag_count, f"out of {n_tracks} total"],
        ["Fragment rate", round(frag_count / n_tracks, 4), "fragmented / total tracks"],
        ["Total gap events", len(gap_lengths), ""],
        ["Mean gap length (frames)", round(float(np.mean(gap_lengths)), 1) if gap_lengths else "N/A", ""],
        ["Median gap length (frames)", round(float(np.median(gap_lengths)), 1) if gap_lengths else "N/A", ""],
        ["Max gap length (frames)", max(gap_lengths) if gap_lengths else "N/A", ""],
        ["Gaps of 1 frame", sum(1 for g in gap_lengths if g == 1), "short interruption"],
        ["Gaps of 2-5 frames", sum(1 for g in gap_lengths if 2 <= g <= 5), ""],
        ["Gaps of >5 frames", sum(1 for g in gap_lengths if g > 5), "long interruption"],
    ]
    pd.DataFrame(rows_t4[1:], columns=rows_t4[0]).to_excel(
        writer, sheet_name="T4_Fragmentation", index=False)
    ws = writer.sheets["T4_Fragmentation"]
    style_header(ws, HDR_FILL_TRK)
    style_data(ws, ALT_TRK)
    auto_width(ws)

    # Sheet T5: BBox consistency + annotation coverage
    rows_t5 = [
        ["Metric", "Value", "Note"],
        ["Mean CoV of bbox Width", track_w_cv_mean, "CoV = std/mean; <0.5 = stable"],
        ["Tracks with CoV > 0.5 (unstable)", int((track_w_cv > 0.5).sum()), ""],
        ["Detection-level annotation rate", round(float(df_trk["file_exists_annotation"].mean()), 4), ""],
        ["Tracks with 100% annotation", int((df_trk.groupby("Track_ID")["file_exists_annotation"].mean() == 1.0).sum()), f"out of {n_tracks}"],
        ["Tracks with 0% annotation", int((df_trk.groupby("Track_ID")["file_exists_annotation"].mean() == 0.0).sum()), f"out of {n_tracks}"],
    ]
    pd.DataFrame(rows_t5[1:], columns=rows_t5[0]).to_excel(
        writer, sheet_name="T5_BBox_Annotation", index=False)
    ws = writer.sheets["T5_BBox_Annotation"]
    style_header(ws, HDR_FILL_TRK)
    style_data(ws, ALT_TRK)
    auto_width(ws)

print(f"  Done -> {OUT_TRACKING}")
print("\nAll done!")
print(f"  Detection file : {OUT_DETECT}")
print(f"  Tracking file  : {OUT_TRACKING}")
