"""Medium 封面（1600×900）：主圖 → NB3 拆出的圖層（透明片斜排）→ 動起來的角色。

用法: python3 -I scripts/make_cover.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
R2 = ROOT / "raw2"
OUT = ROOT / "medium" / "fig" / "00_cover.jpg"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
W, H = 1600, 900
INK = (38, 42, 58)
ACCENT = (86, 120, 92)


def font(sz):
    return ImageFont.truetype(FONT, sz, index=2)


def rgba(p):
    return Image.open(p).convert("RGBA")


def coeffs(dst, src):
    """PIL PERSPECTIVE 係數：輸出座標 dst 四角 → 來源 src 四角。"""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def sheet(layer, h):
    """圖層放在半透明白片上，再做「往右轉」的透視。"""
    w = round(layer.width * h / layer.height)
    lay = layer.resize((w, h), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (w, h), (255, 255, 255, 38))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, w - 1, h - 1], outline=(120, 140, 165, 200), width=3)
    card.alpha_composite(lay)
    # 右邊緣變短 → 看起來像往後轉的透明片
    k = 0.30
    ow = round(w * 0.72)
    dst = [(0, 0), (ow, h * k / 2), (ow, h - h * k / 2), (0, h)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    return card.transform((ow, h), Image.Transform.PERSPECTIVE, coeffs(dst, src), Image.Resampling.BICUBIC)


bg = Image.new("RGBA", (W, H))
g = np.linspace(0, 1, H)[:, None]
top, bot = np.array([246, 244, 239]), np.array([226, 232, 240])
arr = (top * (1 - g) + bot * g)[:, None, :].repeat(W, 1)
bg = Image.fromarray(np.dstack([arr.reshape(H, W, 3), np.full((H, W), 255)]).astype(np.uint8), "RGBA")

crop = (250, 70, 1510, 2336)   # 2K 圖層共用裁切框（含呆毛到大腿）

# 左：主圖
master = rgba(R2 / "master.png").crop(crop)
mh = 700
master = master.resize((round(master.width * mh / master.height), mh), Image.Resampling.LANCZOS)
sh = Image.new("RGBA", master.size, (0, 0, 0, 0)); sh.putalpha(master.getchannel("A").point(lambda a: a * 0.25))
bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (70, 140))
bg.alpha_composite(master, (60, 128))

# 中：圖層片（後 → 前）
order = ["back_hair", "body_inner", "skirt", "cardigan", "arms", "face_base_v2", "features", "bangs_only"]
x0, y0, step_x, step_y = 462, 150, 60, 10
for i, n in enumerate(order):
    s = sheet(rgba(R2 / f"{n}.png").crop(crop), 600)
    shadow = Image.new("RGBA", s.size, (40, 50, 70, 0)); shadow.putalpha(s.getchannel("A").point(lambda a: min(60, a)))
    x, y = x0 + i * step_x, y0 + i * step_y
    bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)), (x + 6, y + 8))
    bg.alpha_composite(s, (x, y))

# 右：引擎裡動起來的角色（展示錄影的開心表情抽格，帶 alpha）
happy = rgba(ROOT / "medium" / "fig" / "expr" / "happy.png")
bb = happy.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox()
happy = happy.crop(bb)
hh = 700
happy = happy.resize((round(happy.width * hh / happy.height), hh), Image.Resampling.LANCZOS)
hx = W - happy.width - 60
sh = Image.new("RGBA", happy.size, (0, 0, 0, 0)); sh.putalpha(happy.getchannel("A").point(lambda a: a * 0.25))
bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (hx + 10, 140))
bg.alpha_composite(happy, (hx, 128))

d = ImageDraw.Draw(bg)
# 箭頭
for ax in (400, hx - 70):
    d.line([(ax, 470), (ax + 48, 470)], fill=ACCENT, width=8)
    d.polygon([(ax + 48, 452), (ax + 74, 470), (ax + 48, 488)], fill=ACCENT)
# 一行字
d.text((W // 2, 60), "一張圖 → 42 層 → 會動", font=font(54), fill=INK, anchor="mm")
for x, t in ((60 + master.width // 2, "主圖"), (790, "Nano Banana 3 拆層"), (hx + happy.width // 2, "瀏覽器裡動起來")):
    d.text((x, 862), t, font=font(30), fill=(90, 96, 112), anchor="mm")

bg.convert("RGB").save(OUT, quality=93)
print(OUT)
