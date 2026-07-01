# Các cách tính PS

## Opt 1
- PS tính per giây (timestamp làm đơn vị)
- **FDI**: từ detect-change — `±(A_bbox × c) / (h × (1 + α|vz| + β×vxy))`, cộng tất cả detections trong cùng 1 giây
- **SE**: từ detect-change — `±(A_img / A_bbox) × c`, cộng tất cả detections trong cùng 1 giây
- **TE**: từ tracking-change — với mỗi tracking row trong cùng 1 giây:
  - confidence (c̄, σ_c) lấy từ **cả track** (tính trên N frames của Track_ID đó)
  - A_bbox và A_img lấy của **từng tracking row riêng**
  - `TE_row = ±(c̄_track / (1 + σ_c_track)) × (A_img / A_bbox_row)`
  - cộng tất cả TE_row trong cùng 1 giây
- **PS_giây** = sum(FDI) + sum(SE) + sum(TE)  — trong vòng 1 giây đó
- Heatmap bin theo tilt/height/speed tại giây đó (lấy mean của OSD trong giây đó)
