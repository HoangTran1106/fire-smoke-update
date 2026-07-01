**Response to Reviewer #1, Concern #9**

---

**Table 1. Bin configuration and bin-fill statistics (paper 10×10 grid).**

| Heatmap | Bin size (tilt × Y) | Total bins | OK (n≥3) | Sparse (n<3) | Empty | Mean n/bin |
|---|---|---|---|---|---|---|
| tilt vs. altitude | 3.10° × 7.01 m | 100 | 43 | 0 | 57 | 1,947 |
| tilt vs. h-speed | 3.10° × 0.56 m/s | 100 | 32 | 0 | 68 | 2,664 |
| tilt vs. v-speed | 3.10° × 0.51 m/s | 100 | 32 | 1 | 67 | 2,668 |

Sparse bins (n < 3) are excluded from optimal-bin selection. Empty bins are concentrated in high-tilt, high-speed regions consistent with the flight protocol.

---

**Table 2. Within-bin variance and CI for the optimal bin (paper 10×10).**

| Heatmap | Optimal bin (tilt × Y) | n | Mean | Median | Std | IQR | Skewness | 95% CI |
|---|---|---|---|---|---|---|---|---|
| tilt vs. altitude | 3.10–6.21° × 0.51–7.57 m | 42,054 | 31,217 | 5,819 | 92,167 | 38,607 | 3.14 | [30,336 – 32,098] |
| tilt vs. h-speed | 3.10–6.21° × −0.10–0.46 m/s | 47,724 | 27,831 | 5,071 | 87,018 | 30,237 | 3.40 | [27,051 – 28,612] |
| tilt vs. v-speed | −0.03–3.10° × 0.51–1.02 m/s | 578 | 54,466 | 445 | 136,298 | 36,766 | 3.10 | [43,331 – 65,601] |

CIs computed via Student-t (95%, two-tailed). The wide CI for tilt vs. v-speed reflects smaller n and higher variance; the median is reported as the primary descriptor for all skewed distributions.

---

**Table 3. Sensitivity of optimal bin across three grid resolutions.**

| Heatmap | Coarse 8×8 (3.88°) | Paper 10×10 (3.10°) | Fine 12×12 (2.58°) | Mean stable? |
|---|---|---|---|---|
| tilt vs. altitude | 3.88–7.75° × 0.40–9.16 m | **3.10–6.21° × 0.51–7.57 m** | 2.59–5.17° × 0.40–6.24 m | Low-tilt zone consistent ✓ |
| tilt vs. h-speed | 0.00–3.88° × −0.10–0.60 m/s | **3.10–6.21° × −0.10–0.46 m/s** | 2.59–5.17° × −0.10–0.37 m/s | Y lower bound stable at −0.10 ✓ |
| tilt vs. v-speed | 0.00–3.88° × 0.64–1.28 m/s | **−0.03–3.10° × 0.51–1.02 m/s** | 0.00–2.59° × 0.43–0.85 m/s | Low-tilt, low-v zone consistent ✓ |

Boundary coordinates shift proportionally with bin width (expected for continuous-domain discretisation), but the physical envelope — **low tilt (0°–8°), low altitude/speed** — is robust across all three resolutions. Full bin-level statistics for all configurations are provided in the supplementary file (sheets S1–S9).
