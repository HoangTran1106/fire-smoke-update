import pandas as pd
import numpy as np
from config import DETECT_FILE, TRACK_FILE, OSD_FILE, IMAGE_AREA, ALPHA, BETA

OSD_COLS = [
    "OSD.flyTime [s]",
    "OSD.height [ft]",
    "OSD.xSpeed [m-s]",
    "OSD.ySpeed [m-s]",
    "OSD.zSpeed [m-s]",
    "OSD.tiltInclination",
]

def ts_to_sec(ts):
    try:
        s = str(ts)
        if "day" in s:
            days, s = s.split("day, ")
            offset = int(days.strip()) * 86400
        else:
            offset = 0
        parts = s.split(":")
        mm = int(parts[0])
        ss = int(parts[1])
        ms = float(parts[2]) / 1000 if len(parts) > 2 else 0.0
        return offset + mm * 60 + ss + ms
    except:
        return np.nan

def attach_osd(df_src, df_osd, osd_t_min, osd_t_max, label):
    in_win = df_src[
        (df_src["flyTime_s"] >= osd_t_min) &
        (df_src["flyTime_s"] <= osd_t_max)
    ].copy()
    print(f"  {label}: {len(in_win):,} / {len(df_src):,} rows inside OSD window")
    osd_idx = df_osd[OSD_COLS].set_index("OSD.flyTime [s]")
    all_t   = np.union1d(osd_idx.index.values, in_win["flyTime_s"].values)
    interp  = osd_idx.reindex(all_t).interpolate(method="index")
    for col in OSD_COLS[1:]:
        in_win[col] = interp.loc[in_win["flyTime_s"].values, col].values
    in_win["height_m"] = (in_win["OSD.height [ft]"] * 0.3048).clip(lower=0.3048)
    in_win = in_win[in_win["OSD.height [ft]"] > 0].copy()
    in_win["v_xy"]      = np.sqrt(in_win["OSD.xSpeed [m-s]"]**2 + in_win["OSD.ySpeed [m-s]"]**2)
    in_win["v_z"]       = in_win["OSD.zSpeed [m-s]"]
    in_win["tilt"]      = in_win["OSD.tiltInclination"]
    in_win["bbox_area"] = in_win["Width"] * in_win["Height"]
    return in_win

def load_all():
    print("Loading data...")
    df_det = pd.read_excel(DETECT_FILE, sheet_name="Sheet1")
    df_trk = pd.read_excel(TRACK_FILE,  sheet_name="Sheet1")
    df_osd = pd.read_excel(OSD_FILE,    sheet_name="Sheet1")

    df_det["flyTime_s"] = df_det["Timestamp"].apply(ts_to_sec)
    df_trk["flyTime_s"] = df_trk["Timestamp"].apply(ts_to_sec)
    df_det = df_det.dropna(subset=["flyTime_s"]).sort_values("flyTime_s")
    df_trk = df_trk.dropna(subset=["flyTime_s"]).sort_values("flyTime_s")
    df_osd = df_osd.sort_values("OSD.flyTime [s]").reset_index(drop=True)

    osd_t_min = df_osd["OSD.flyTime [s]"].min()
    osd_t_max = df_osd["OSD.flyTime [s]"].max()
    print(f"  OSD window  : {osd_t_min:.1f} – {osd_t_max:.1f} s")

    df_det = attach_osd(df_det, df_osd, osd_t_min, osd_t_max, "detect-change")
    df_trk = attach_osd(df_trk, df_osd, osd_t_min, osd_t_max, "tracking-change")

    return df_det, df_trk, osd_t_min, osd_t_max
