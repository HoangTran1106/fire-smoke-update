"""
Reviewer #1, Concern #9 — Heatmap Statistical Rigor
"""

import pandas as pd
import numpy as np
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from config import OUT_FILE, TRACK_FILE, OSD_FILE, IMAGE_W, IMAGE_H, IMAGE_AREA, ALPHA, BETA, AXES, BIN_CONFIGS
from load_data import load_all
from compute_ps import compute_fdi_se, compute_te, build_heatmap_df
from bin_stats import compute_bin_stats

# ── 1. Load & interpolate OSD ─────────────────────────────────
df_det, df_trk, osd_t_min, osd_t_max = load_all()

# ── 2. Compute FDI, SE, TE ────────────────────────────────────
df_det, df_trk = compute_fdi_se(df_det, df_trk)
df_trk = compute_te(df_trk)

# ── 3. Build heatmap DataFrame ────────────────────────────────
df_hm = build_heatmap_df(df_det, df_trk)

# ── 4. Bin statistics ─────────────────────────────────────────
print("Computing bin statistics...")
all_results  = {}
summary_rows = []

for col_x, col_y, axis_label in AXES:
    for n_bx, n_by, bin_label, use_paper in BIN_CONFIGS:
        key = f"{axis_label} | {bin_label}"
        res = compute_bin_stats(df_hm, col_x, col_y, "PS", n_bx, n_by, use_paper=use_paper)
        all_results[key] = res

        total_bins  = len(res)
        empty_bins  = (res["status"] == "EMPTY").sum()
        sparse_bins = (res["status"] == "SPARSE (n<3)").sum()
        ok_bins     = (res["status"] == "OK").sum()
        ok_data     = res[res["status"] == "OK"]

        mean_n    = ok_data["n_samples"].mean()                            if len(ok_data) else np.nan
        mean_cov  = ok_data["CoV"].mean()                                  if len(ok_data) else np.nan
        mean_ci   = (ok_data["CI95_hi"] - ok_data["CI95_lo"]).mean()      if len(ok_data) else np.nan
        mean_iqr  = ok_data["IQR"].mean()                                  if len(ok_data) else np.nan
        mean_skew = ok_data["Skewness"].abs().mean()                       if len(ok_data) else np.nan

        ok_res = res[res["status"] == "OK"]
        best   = ok_res.loc[ok_res["PS_mean"].idxmax()] if ok_bins > 0 else None
        opt_x  = f"{best['x_lo']:.3f}–{best['x_hi']:.3f}" if best is not None else "N/A"
        opt_y  = f"{best['y_lo']:.3f}–{best['y_hi']:.3f}" if best is not None else "N/A"

        summary_rows.append({
            "Axis":               axis_label,
            "Bin_config":         bin_label,
            "Bin_size_x (deg)":   f"{(df_hm[col_x].max()-df_hm[col_x].min())/len(res['x_lo'].unique()):.3f}",
            "Bin_size_y":         f"{(df_hm[col_y].max()-df_hm[col_y].min())/len(res['y_lo'].unique()):.3f}",
            "Total_bins":         total_bins,
            "OK_bins":            ok_bins,
            "Sparse_bins (n<3)":  sparse_bins,
            "Empty_bins":         empty_bins,
            "Mean_n_per_bin":     round(mean_n,  1)  if not np.isnan(mean_n)   else "N/A",
            "Mean_CoV":           round(mean_cov, 4) if not np.isnan(mean_cov) else "N/A",
            "Mean_CI95_width":    round(mean_ci, 2)  if not np.isnan(mean_ci)  else "N/A",
            "Mean_IQR":           round(mean_iqr, 2) if not np.isnan(mean_iqr) else "N/A",
            "Mean_|Skewness|":    round(mean_skew,2) if not np.isnan(mean_skew)else "N/A",
            "Optimal_x_range":    opt_x,
            "Optimal_y_range":    opt_y,
            "Optimal_n":          int(best["n_samples"]) if best is not None else "N/A",
            "Optimal_PS_mean":    round(float(best["PS_mean"]),   2) if best is not None else "N/A",
            "Optimal_PS_median":  round(float(best["PS_median"]), 2) if best is not None else "N/A",
            "Optimal_PS_sum":     round(float(best["PS_sum"]),    2) if best is not None else "N/A",
            "Optimal_CI95":       f"{best['CI95_lo']:.2f} – {best['CI95_hi']:.2f}" if best is not None else "N/A",
        })
        print(f"  [{axis_label}] [{bin_label}]: OK={ok_bins}, sparse={sparse_bins}, empty={empty_bins}")

df_summary = pd.DataFrame(summary_rows)

# ── 5. Sensitivity analysis — optimal envelope across bin configs ──
print("\nSensitivity analysis (optimal envelope stability across bin configs):")
sens_rows = []
for col_x, col_y, axis_label in AXES:
    row = {"Axis": axis_label}
    opt_x_vals = []
    opt_y_vals = []
    for n_bx, n_by, bin_label, use_paper in BIN_CONFIGS:
        key = f"{axis_label} | {bin_label}"
        res = all_results[key]
        ok  = res[res["status"] == "OK"]
        if len(ok) == 0:
            row[f"Opt_x [{bin_label}]"]     = "N/A"
            row[f"Opt_y [{bin_label}]"]     = "N/A"
            row[f"PS_mean [{bin_label}]"]   = "N/A"
            row[f"PS_median [{bin_label}]"] = "N/A"
            row[f"n [{bin_label}]"]         = "N/A"
            continue
        best = ok.loc[ok["PS_mean"].idxmax()]
        ox = f"{best['x_lo']:.3f}–{best['x_hi']:.3f}"
        oy = f"{best['y_lo']:.3f}–{best['y_hi']:.3f}"
        row[f"Opt_x [{bin_label}]"]     = ox
        row[f"Opt_y [{bin_label}]"]     = oy
        row[f"PS_mean [{bin_label}]"]   = round(float(best["PS_mean"]),   2)
        row[f"PS_median [{bin_label}]"] = round(float(best["PS_median"]), 2)
        row[f"n [{bin_label}]"]         = int(best["n_samples"])
        opt_x_vals.append(ox)
        opt_y_vals.append(oy)
        print(f"  {axis_label} | {bin_label}: "
              f"x={ox}, y={oy}, "
              f"PS_mean={best['PS_mean']:.1f}, PS_median={best['PS_median']:.1f}, n={int(best['n_samples'])}")
    row["Opt_x_stable"] = "YES" if len(set(opt_x_vals)) == 1 else "NO — shifts: " + " | ".join(dict.fromkeys(opt_x_vals))
    row["Opt_y_stable"] = "YES" if len(set(opt_y_vals)) == 1 else "NO — shifts: " + " | ".join(dict.fromkeys(opt_y_vals))
    sens_rows.append(row)
df_sensitivity = pd.DataFrame(sens_rows)

# ── 6. Optimal bin detail — per-row stats for the paper (10x10) winner ──
print("\nBuilding optimal bin detail rows...")
opt_detail_rows = []
for col_x, col_y, axis_label in AXES:
    key = f"{axis_label} | paper (10x10)"
    res = all_results[key]
    ok  = res[res["status"] == "OK"]
    if len(ok) == 0:
        continue
    best = ok.loc[ok["PS_mean"].idxmax()]
    opt_detail_rows.append({
        "Axis":        axis_label,
        "Tilt range":  f"{best['x_lo']:.3f}–{best['x_hi']:.3f} °",
        "Y range":     f"{best['y_lo']:.4f}–{best['y_hi']:.4f}",
        "n":           int(best["n_samples"]),
        "PS_mean":     round(float(best["PS_mean"]),    2),
        "PS_median":   round(float(best["PS_median"]),  2),
        "PS_std":      round(float(best["PS_std"]),     2),
        "PS_sum":      round(float(best["PS_sum"]),     2),
        "PS_min":      round(float(best["PS_min"]),     2),
        "PS_max":      round(float(best["PS_max"]),     2),
        "IQR":         round(float(best["IQR"]),        2),
        "Skewness":    round(float(best["Skewness"]),   4),
        "CoV":         round(float(best["CoV"]),        4),
        "CI95_lo":     round(float(best["CI95_lo"]),    2),
        "CI95_hi":     round(float(best["CI95_hi"]),    2),
        "CI95_width":  round(float(best["CI95_hi"]) - float(best["CI95_lo"]), 2),
    })
df_opt_detail = pd.DataFrame(opt_detail_rows)

# ── 7. Export to Excel ────────────────────────────────────────
HDR_FILL    = PatternFill("solid", fgColor="4A235A")
HDR_FONT    = Font(bold=True, color="FFFFFF", size=11)
ALT_FILL    = PatternFill("solid", fgColor="E8DAEF")
STAB_FILL   = PatternFill("solid", fgColor="D5F5E3")
thin        = Side(style="thin", color="AAAAAA")
BORDER      = Border(left=thin, right=thin, top=thin, bottom=thin)
EMPTY_FILL  = PatternFill("solid", fgColor="F2F2F2")
SPARSE_FILL = PatternFill("solid", fgColor="FCE4D6")

def style_header(ws):
    for cell in ws[1]:
        cell.fill      = HDR_FILL
        cell.font      = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = BORDER
    ws.row_dimensions[1].height = 30

def style_data(ws, start_row=2, status_col=None, stable_cols=None):
    for i, row in enumerate(ws.iter_rows(min_row=start_row)):
        if status_col is not None:
            status = row[status_col].value
            if status == "EMPTY":
                base_fill = EMPTY_FILL
            elif status and "SPARSE" in str(status):
                base_fill = SPARSE_FILL
            else:
                base_fill = ALT_FILL if i % 2 == 0 else PatternFill()
        else:
            base_fill = ALT_FILL if i % 2 == 0 else PatternFill()
        for j, cell in enumerate(row):
            if stable_cols and j in stable_cols:
                val = str(cell.value) if cell.value else ""
                cell.fill = STAB_FILL if val == "YES" else (PatternFill("solid", fgColor="FCE4D6") if val.startswith("NO") else base_fill)
            else:
                cell.fill = base_fill
            cell.border    = BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def auto_width(ws, min_w=10, max_w=40):
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value else 0 for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(width + 2, min_w), max_w)

print(f"\nExporting to {OUT_FILE} ...")
with pd.ExcelWriter(OUT_FILE, engine="openpyxl") as writer:

    # S0 — cross-config summary
    df_summary.to_excel(writer, sheet_name="S0_Summary", index=False)
    ws = writer.sheets["S0_Summary"]
    style_header(ws); style_data(ws); auto_width(ws)

    # S0b — sensitivity: did optimal bin shift across configs?
    df_sensitivity.to_excel(writer, sheet_name="S0b_Sensitivity", index=False)
    ws = writer.sheets["S0b_Sensitivity"]
    style_header(ws)
    cols = list(df_sensitivity.columns)
    stable_cols = {cols.index(c) for c in cols if c.startswith("Opt_x_stable") or c.startswith("Opt_y_stable")}
    style_data(ws, stable_cols=stable_cols); auto_width(ws)

    # S0c — optimal bin detailed stats (paper 10x10 only)
    df_opt_detail.to_excel(writer, sheet_name="S0c_OptimalBinDetail", index=False)
    ws = writer.sheets["S0c_OptimalBinDetail"]
    style_header(ws); style_data(ws); auto_width(ws)

    # S1–S9 — per-axis per-config full bin table
    sheet_idx = 1
    for col_x, col_y, axis_label in AXES:
        for n_bx, n_by, bin_label, use_paper in BIN_CONFIGS:
            key        = f"{axis_label} | {bin_label}"
            res        = all_results[key]
            short_name = f"S{sheet_idx}_{axis_label[:7]}_{bin_label[:5]}".replace(" ", "")[:31]
            res.to_excel(writer, sheet_name=short_name, index=False)
            ws   = writer.sheets[short_name]
            style_header(ws)
            scol = list(res.columns).index("status")
            style_data(ws, start_row=2, status_col=scol)
            auto_width(ws)
            sheet_idx += 1

    meta_rows = [
        ["Item", "Value"],
        ["Detect source",      TRACK_FILE],
        ["OSD source",         OSD_FILE],
        ["Total heatmap rows", len(df_hm)],
        ["OSD window",         f"{osd_t_min:.1f} – {osd_t_max:.1f} s"],
        ["OSD interpolation",  "Linear interpolation to every frame timestamp within window"],
        ["FDI formula",        "±(A_bbox × c) / (H_m × (1 + α×vz + β×vxy))  [vz signed]"],
        ["SE formula",         "±(A_img / A_bbox) × c"],
        ["TE formula",         "±(c̄/(1+σ_c)) × (A_img/A_bbox)  per tracking row"],
        ["PS formula",         "FDI + SE  per row (detect + tracking combined)"],
        ["Sign convention",    "+1 for Annotation=True, -1 for False"],
        ["ALPHA",              ALPHA],
        ["BETA",               BETA],
        ["Image area",         f"{IMAGE_W} × {IMAGE_H} = {IMAGE_AREA:,} px"],
        ["CI method",          "Student t, 95%, two-tailed"],
        ["Sparse threshold",   "n < 3  (excluded from optimal bin selection)"],
        ["Bin configs tested", ", ".join(bl for _, _, bl, _ in BIN_CONFIGS)],
        ["Sensitivity check",  "Opt_x_stable / Opt_y_stable in S0b: YES = optimal bin unchanged across all configs"],
        ["Reviewer concern",   "Concern #9: bin sizes, variance, CI, sparse/empty bins, skewness, IQR, sensitivity"],
    ]
    pd.DataFrame(meta_rows[1:], columns=meta_rows[0]).to_excel(
        writer, sheet_name="Metadata", index=False)
    ws = writer.sheets["Metadata"]
    style_header(ws); style_data(ws); auto_width(ws)

print(f"Done! Saved to: {OUT_FILE}")
