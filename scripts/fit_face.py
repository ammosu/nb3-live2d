"""把 NB3 重畫的臉底（會漂移）對回主圖。

基準：NB3 精準去背的「可見臉部」cutout（跟主圖逐像素對齊）。
只比 cutout 下半部（瀏海遮不到的臉頰與下巴）的 alpha 輪廓，
搜尋 sx, sy, dx, dy 讓 IoU 最大，再輸出對齊後的臉底。

用法: python3 -I fit_face.py cutout.png face_base.png out.png
"""
import sys
import numpy as np
from PIL import Image


def mask(p):
    return np.asarray(Image.open(p).convert("RGBA").getchannel("A")) > 128


def transform(img, sx, sy, dx, dy, cx, cy, resample):
    """以 (cx,cy) 為中心縮放 (sx,sy) 再平移 (dx,dy)。PIL affine 給的是 輸出→輸入 的反矩陣。"""
    a, e = 1 / sx, 1 / sy
    c = cx - a * (cx + dx)
    f = cy - e * (cy + dy)
    return img.transform(img.size, Image.Transform.AFFINE, (a, 0, c, 0, e, f), resample=resample)


cut = mask(sys.argv[1])
face_img = Image.open(sys.argv[2]).convert("RGBA")
ys, xs = np.nonzero(cut)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
ymid = (y0 + y1) // 2
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
# 只比下半部；加一點左右邊界
roi = (slice(ymid, y1 + 40), slice(x0 - 40, x1 + 41))
ref = cut[roi]
print(f"cutout bbox x {x0}-{x1} y {y0}-{y1}")

alpha = face_img.getchannel("A")


def iou(sx, sy, dx, dy):
    m = np.asarray(transform(alpha, sx, sy, dx, dy, cx, cy, Image.Resampling.NEAREST)) > 128
    m = m[roi]
    return (m & ref).sum() / max(1, (m | ref).sum())


best = (iou(1, 1, 0, 0), 1, 1, 0, 0)
print(f"原位 IoU(下半臉) = {best[0]:.3f}")
for sx in np.arange(0.86, 1.041, 0.02):
    for sy in np.arange(0.86, 1.041, 0.02):
        for dy in range(-60, 21, 6):
            for dx in range(-24, 25, 6):
                v = iou(sx, sy, dx, dy)
                if v > best[0]:
                    best = (v, sx, sy, dx, dy)
_, sx0, sy0, dx0, dy0 = best
for sx in np.arange(sx0 - 0.015, sx0 + 0.016, 0.005):
    for sy in np.arange(sy0 - 0.015, sy0 + 0.016, 0.005):
        for dy in range(dy0 - 5, dy0 + 6):
            for dx in range(dx0 - 5, dx0 + 6):
                v = iou(sx, sy, dx, dy)
                if v > best[0]:
                    best = (v, sx, sy, dx, dy)
v, sx, sy, dx, dy = best
print(f"最佳 sx={sx:.3f} sy={sy:.3f} dx={dx:+d} dy={dy:+d}  IoU={v:.3f}")
transform(face_img, sx, sy, dx, dy, cx, cy, Image.Resampling.BICUBIC).save(sys.argv[3])
