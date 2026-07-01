import numpy as np
import pandas as pd
from scipy import stats
from config import PAPER_EDGES

def bin_axis(series, n_bins, col_name=None, use_paper=False):
    if use_paper and col_name in PAPER_EDGES:
        edges = np.array(PAPER_EDGES[col_name])
    else:
        lo, hi = series.min(), series.max()
        edges  = np.linspace(lo, hi, n_bins + 1)
    labels = [f"{edges[i]:.3f}-{edges[i+1]:.3f}" for i in range(len(edges)-1)]
    return edges, labels

def compute_bin_stats(df, col_x, col_y, ps_col, n_bins_x, n_bins_y, use_paper=False):
    edges_x, labels_x = bin_axis(df[col_x], n_bins_x, col_name=col_x, use_paper=use_paper)
    edges_y, labels_y = bin_axis(df[col_y], n_bins_y, col_name=col_y, use_paper=use_paper)

    # actual bin count may differ from n_bins_x/y when paper edges are used
    actual_nx = len(edges_x) - 1
    actual_ny = len(edges_y) - 1

    df = df.copy()
    df["_bx"] = pd.cut(df[col_x], bins=edges_x, labels=False, include_lowest=True)
    df["_by"] = pd.cut(df[col_y], bins=edges_y, labels=False, include_lowest=True)

    rows = []
    for ix in range(actual_nx):
        for iy in range(actual_ny):
            mask  = (df["_bx"] == ix) & (df["_by"] == iy)
            cells = df.loc[mask, ps_col].dropna()
            n     = len(cells)

            x_lo = edges_x[ix]; x_hi = edges_x[ix + 1]
            y_lo = edges_y[iy]; y_hi = edges_y[iy + 1]

            if n == 0:
                rows.append({
                    "bin_x": labels_x[ix], "bin_y": labels_y[iy],
                    "x_lo": round(x_lo, 4), "x_hi": round(x_hi, 4),
                    "y_lo": round(y_lo, 4), "y_hi": round(y_hi, 4),
                    "n_samples": 0,
                    "PS_mean": np.nan, "PS_std": np.nan, "PS_median": np.nan,
                    "PS_sum": np.nan,
                    "PS_min": np.nan,  "PS_max": np.nan,
                    "IQR": np.nan, "Skewness": np.nan,
                    "CI95_lo": np.nan, "CI95_hi": np.nan,
                    "CoV": np.nan, "status": "EMPTY",
                })
            elif n < 3:
                rows.append({
                    "bin_x": labels_x[ix], "bin_y": labels_y[iy],
                    "x_lo": round(x_lo, 4), "x_hi": round(x_hi, 4),
                    "y_lo": round(y_lo, 4), "y_hi": round(y_hi, 4),
                    "n_samples": n,
                    "PS_mean": round(cells.mean(), 6),
                    "PS_std": round(cells.std(), 6) if n > 1 else np.nan,
                    "PS_median": round(cells.median(), 6),
                    "PS_sum": round(cells.sum(), 6),
                    "PS_min": round(cells.min(), 6),
                    "PS_max": round(cells.max(), 6),
                    "IQR": np.nan, "Skewness": np.nan,
                    "CI95_lo": np.nan, "CI95_hi": np.nan,
                    "CoV": np.nan, "status": "SPARSE (n<3)",
                })
            else:
                mean_ = cells.mean()
                std_  = cells.std()
                se_   = std_ / np.sqrt(n)
                ci    = stats.t.interval(0.95, df=n - 1, loc=mean_, scale=se_)
                q75, q25 = np.percentile(cells, [75, 25])
                rows.append({
                    "bin_x": labels_x[ix], "bin_y": labels_y[iy],
                    "x_lo": round(x_lo, 4), "x_hi": round(x_hi, 4),
                    "y_lo": round(y_lo, 4), "y_hi": round(y_hi, 4),
                    "n_samples": n,
                    "PS_mean": round(mean_, 6),
                    "PS_std": round(std_, 6),
                    "PS_median": round(cells.median(), 6),
                    "PS_sum": round(cells.sum(), 6),
                    "PS_min": round(cells.min(), 6),
                    "PS_max": round(cells.max(), 6),
                    "IQR": round(q75 - q25, 6),
                    "Skewness": round(float(stats.skew(cells)), 4),
                    "CI95_lo": round(ci[0], 6),
                    "CI95_hi": round(ci[1], 6),
                    "CoV": round(std_ / mean_, 4) if mean_ != 0 else np.nan,
                    "status": "OK",
                })
    return pd.DataFrame(rows)
