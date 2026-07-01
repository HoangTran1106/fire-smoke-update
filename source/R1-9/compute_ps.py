import pandas as pd
import numpy as np
from config import IMAGE_AREA, ALPHA, BETA

eps = 1e-6

def compute_fdi_se(df_det, df_trk):
    print("\nComputing FDI, SE (detect-change + tracking-change)...")

    # detect-change: True + False (sign = +1 for True, -1 for False)
    sign_det = np.where(df_det["Annotation"] == True, 1, -1)
    df_det["target"] = sign_det * df_det["bbox_area"] * df_det["Confidence"]
    df_det["FDI"] = df_det["target"] / (
        df_det["height_m"] * (1 + ALPHA * df_det["v_z"] + BETA * df_det["v_xy"])
    )
    df_det["SE"] = sign_det * (IMAGE_AREA / df_det["bbox_area"].clip(lower=eps)) * df_det["Confidence"]

    # tracking-change: True + False
    sign_trk = np.where(df_trk["file_exists_annotation"] == True, 1, -1)
    df_trk["target"] = sign_trk * df_trk["bbox_area"] * df_trk["Confidence"]
    df_trk["FDI"] = df_trk["target"] / (
        df_trk["height_m"] * (1 + ALPHA * df_trk["v_z"] + BETA * df_trk["v_xy"])
    )
    df_trk["SE"] = sign_trk * (IMAGE_AREA / df_trk["bbox_area"].clip(lower=eps)) * df_trk["Confidence"]

    return df_det, df_trk

def compute_te(df_trk):
    print("Computing TE per tracking row (Opt 1)...")
    trk_stats = df_trk.groupby("Track_ID").agg(
        c_mean=("Confidence", "mean"),
        c_std =("Confidence", lambda x: x.std(ddof=0)),
        ann   =("file_exists_annotation", "first"),
    ).reset_index()
    trk_stats["c_std"] = trk_stats["c_std"].fillna(0)
    trk_stats["sign"]  = np.where(trk_stats["ann"] == True, 1, -1)
    df_trk = df_trk.merge(trk_stats[["Track_ID","c_mean","c_std","sign"]], on="Track_ID", how="left")
    df_trk["TE"] = (
        df_trk["sign"]
        * (df_trk["c_mean"] / (1 + df_trk["c_std"]))
        * (IMAGE_AREA / df_trk["bbox_area"].clip(lower=eps))
    )
    return df_trk

def build_heatmap_df(df_det, df_trk):
    df_det["PS"] = df_det["FDI"] + df_det["SE"]
    df_trk["PS"] = df_trk["FDI"] + df_trk["SE"]

    df_hm_det = df_det[["flyTime_s","FDI","SE","PS","tilt","height_m","v_xy","v_z"]].copy()
    df_hm_trk = df_trk[["flyTime_s","FDI","SE","PS","tilt","height_m","v_xy","v_z"]].copy()
    df_hm = pd.concat([df_hm_det, df_hm_trk], ignore_index=True)
    df_hm = df_hm.rename(columns={"v_z": "h_speed", "v_xy": "v_speed"})

    print(f"  Rows: {len(df_hm):,}")
    print(f"  tilt    : {df_hm['tilt'].min():.2f} -> {df_hm['tilt'].max():.2f} deg")
    print(f"  height_m: {df_hm['height_m'].min():.2f} -> {df_hm['height_m'].max():.2f} m")
    print(f"  h_speed : {df_hm['h_speed'].min():.3f} -> {df_hm['h_speed'].max():.3f} m/s")
    print(f"  v_speed : {df_hm['v_speed'].min():.3f} -> {df_hm['v_speed'].max():.3f} m/s")
    print(f"  PS      : {df_hm['PS'].min():.2f} -> {df_hm['PS'].max():.2f}\n")
    return df_hm
