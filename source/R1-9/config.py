DETECT_FILE = "../../data/detect-change.xlsx"
TRACK_FILE  = "../../data/tracking-change.xlsx"
OSD_FILE    = "../../data/osd-change.xlsx"
OUT_FILE    = "../../data/heatmap_statistics.xlsx"

IMAGE_W, IMAGE_H = 3840, 2160
IMAGE_AREA       = IMAGE_W * IMAGE_H
ALPHA            = 0.20
BETA             = 0.10

PAPER_EDGES = {
    "tilt":     [-0.028, 3.104, 6.206, 9.307, 12.408, 15.51, 18.611, 21.712, 24.813, 27.915, 31.016],
    "v_speed":  [-0.00512, 0.512, 1.024, 1.536, 2.048, 2.56, 3.072, 3.584, 4.095, 4.607, 5.119],
    "h_speed":  [-2.906, -2.34, -1.78, -1.22, -0.66, -0.1, 0.46, 1.02, 1.58, 2.14, 2.7],
    "height_m": [0.509, 7.568, 14.557, 21.546, 28.535, 35.924, 42.514, 49.503, 56.492, 63.481, 70.47],
}

AXES = [
    ("tilt", "height_m", "tilt vs altitude"),
    ("tilt", "h_speed",  "tilt vs h_speed"),
    ("tilt", "v_speed",  "tilt vs v_speed"),
]

BIN_CONFIGS = [
    (8,  8,  "coarse (8x8)",  False),
    (10, 10, "paper (10x10)", True),
    (12, 12, "fine (12x12)",  False),
]
