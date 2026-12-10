"""直式動態說明片（1080×1920、30fps，約 28 秒），參考 X 上 NB3 拆層短片的節奏：
主圖 → STEP 1 身體部件逐一跳出 → STEP 2 臉放大、五官拆細 → 合回去 → 引擎裡動起來。

最後一段用引擎實錄畫面（scripts/record_canvas.py 錄的 canvas_tall_raw.webm，帶 alpha）。
用法: python3 -I scripts/make_motion.py medium/video/motion.mp4
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
R2 = ROOT / "raw2"
PARTS = ROOT / "studio" / "public" / "model" / "parts"
OUT = sys.argv[1]
W, H, FPS = 1080, 1920, 30
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
INK, SUB, ACC = (28, 34, 52), (96, 106, 128), (74, 108, 176)


def F(sz, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, sz, index=2)


def ease(t):  # easeOutCubic
    t = min(1, max(0, t))
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(1, max(0, t))
    return 3 * t * t - 2 * t * t * t


# ---------- 背景
g = np.linspace(0, 1, H)[:, None, None]
BGARR = (np.array([214, 226, 244]) * (1 - g) + np.array([244, 246, 250]) * g).repeat(W, 1)
BG = Image.fromarray(np.dstack([BGARR, np.full((H, W, 1), 255)]).astype(np.uint8), "RGBA")

# ---------- 角色圖層（2K 共用座標 → 縮成畫面大小）
CROP = (250, 70, 1510, 2336)
CH_H = 1380
S = CH_H / (CROP[3] - CROP[1])
CH_W = round((CROP[2] - CROP[0]) * S)
CX, CY = (W - CH_W) // 2, 470


def load_layer(n):
    im = Image.open(R2 / f"{n}.png").convert("RGBA").crop(CROP).resize((CH_W, CH_H), Image.Resampling.LANCZOS)
    bb = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()  # 忽略邊緣幾乎透明的雜點
    return im.crop(bb), bb[:2]


BODY = [("back_hair", "後髮"), ("body_inner", "襯衫、脖子、腿"), ("skirt", "裙子"), ("arms", "手臂"), ("cardigan", "針織外套"),
        ("bag", "斜背包"), ("ears", "耳朵"), ("face_base_v2", "無五官臉"), ("hair_sides", "側髮"), ("bangs_only", "瀏海"), ("features", "五官")]
LAY = {n: load_layer(n) for n, _ in BODY}
MASTER = Image.open(R2 / "master.png").convert("RGBA").crop(CROP).resize((CH_W, CH_H), Image.Resampling.LANCZOS)

# 臉部特寫（無五官臉＋五官），2K 座標的頭部範圍
FACE_BOX = (660, 330, 1090, 780)
FACE = Image.new("RGBA", (FACE_BOX[2] - FACE_BOX[0], FACE_BOX[3] - FACE_BOX[1]))
for n in ["face_base_v2", "features"]:
    FACE.alpha_composite(Image.open(R2 / f"{n}.png").convert("RGBA").crop(FACE_BOX))
FACE = FACE.resize((860, round(860 * FACE.height / FACE.width)), Image.Resampling.LANCZOS)

# 眼睛 9 層（引擎用的部件，畫布座標）
rig = {p["id"]: p for p in json.load(open(PARTS.parent / "rig.json"))["parts"]}
EYE = [("眼白遮罩", "eye_R_sclera"), ("虹膜", "eye_R_iris"), ("主高光", "eye_R_highlight_main"), ("次高光", "eye_R_highlight_sub"),
       ("上睫毛", "eye_R_lashes_upper"), ("下睫毛", "eye_R_lashes_lower"), ("雙眼皮", "eye_R_crease"), ("閉眼", "eye_R_closed"), ("星星眼", "eye_R_starry")]
ex0 = min(rig[i]["bounds"]["x"] for _, i in EYE); ey0 = min(rig[i]["bounds"]["y"] for _, i in EYE)
ex1 = max(rig[i]["bounds"]["x"] + rig[i]["bounds"]["w"] for _, i in EYE); ey1 = max(rig[i]["bounds"]["y"] + rig[i]["bounds"]["h"] for _, i in EYE)
EYE_IMG = []
for lab, pid in EYE:
    c = Image.new("RGBA", (ex1 - ex0, ey1 - ey0))
    c.alpha_composite(Image.open(PARTS / f"{pid}.png").convert("RGBA"), (rig[pid]["bounds"]["x"] - ex0, rig[pid]["bounds"]["y"] - ey0))
    EYE_IMG.append((lab, c.resize((c.width * 5, c.height * 5), Image.Resampling.LANCZOS), pid in ("eye_R_sclera", "eye_R_highlight_main", "eye_R_highlight_sub", "eye_R_starry")))

# ---------- 引擎實錄（帶 alpha），裁角色、縮成同樣高度
ENG_W = round(737 * CH_H / 1530)
eng = subprocess.Popen(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(ROOT / "medium/video/canvas_tall_raw.webm"),
                        "-vf", f"crop=737:1530:239:258,scale={ENG_W}:{CH_H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                       stdout=subprocess.PIPE)
eng_last = [None]


def eng_frame():
    buf = eng.stdout.read(ENG_W * CH_H * 4)
    if len(buf) == ENG_W * CH_H * 4:
        eng_last[0] = Image.frombuffer("RGBA", (ENG_W, CH_H), buf, "raw", "RGBA", 0, 1)
    return eng_last[0]


# ---------- 文字
def title(img, t, label, head, sub):
    """t = 這段開始後的秒數；淡入＋往上滑。"""
    a = ease(t / 0.5)
    dy = round((1 - a) * 24)
    layer = Image.new("RGBA", (W, 400))
    d = ImageDraw.Draw(layer)
    d.text((80, 40), label, font=F(30), fill=ACC + (255,))
    d.text((80, 90), head, font=F(78), fill=INK + (255,))
    d.text((80, 200), sub, font=F(36, False), fill=SUB + (255,))
    layer.putalpha(layer.getchannel("A").point(lambda v: round(v * a)))
    img.alpha_composite(layer, (0, 110 + dy))


def paste_alpha(img, im, xy, a=1.0, scale=1.0):
    if a <= 0:
        return
    if scale != 1.0:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.Resampling.BILINEAR)
    if a < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: round(v * a)))
    img.alpha_composite(im, (round(xy[0]), round(xy[1])))


def tile_grid(img, t, items, cols, tile, top, gap=24, label_sz=28, stagger=0.22, dark=None):
    rows = (len(items) + cols - 1) // cols
    tw, th = tile
    gx = (W - cols * tw - (cols - 1) * gap) // 2
    d = ImageDraw.Draw(img)
    for i, it in enumerate(items):
        lab, im = it[0], it[1]
        k = ease((t - i * stagger) / 0.45)
        if k <= 0:
            continue
        r, c = divmod(i, cols)
        x, y = gx + c * (tw + gap), top + r * (th + 56 + gap)
        box = Image.new("RGBA", (tw, th), (255, 255, 255, 150) if not (len(it) > 2 and it[2]) else (58, 64, 84, 235))
        m = im.copy(); m.thumbnail((tw - 24, th - 24), Image.Resampling.LANCZOS)
        box.alpha_composite(m, ((tw - m.width) // 2, (th - m.height) // 2))
        sc = 0.86 + 0.14 * k
        paste_alpha(img, box, (x + tw * (1 - sc) / 2, y + th * (1 - sc) / 2 + (1 - k) * 30), k, sc)
        la = Image.new("RGBA", (tw, 50)); ImageDraw.Draw(la).text((tw // 2, 6), f"{i + 1}  {lab}", font=F(label_sz), fill=INK + (255,), anchor="ma")
        paste_alpha(img, la, (x, y + th + 6), k)


# ---------- 場景
SCENES = [3.6, 6.0, 5.2, 3.8, 9.4]   # 秒
T0 = np.cumsum([0] + SCENES)
TOTAL = T0[-1]


def frame(t):
    img = BG.copy()
    if t < T0[1]:  # S1 主圖
        lt = t
        title(img, lt, "NANO BANANA 3 × LIVE2D", "一張圖，拆成會動的角色", "先拆身體，再拆五官，最後合回去")
        a = ease(lt / 0.7)
        paste_alpha(img, MASTER, (CX, CY + (1 - a) * 40), a)
    elif t < T0[2]:  # S2 身體部件
        lt = t - T0[1]
        title(img, lt, "STEP 1 · 身體", "11 個部件，由後往前", "被擋住的地方，NB3 會自己補畫")
        items = [(lab, LAY[n][0]) for n, lab in BODY]
        tile_grid(img, lt - 0.3, items, 3, (300, 252), 470, gap=18)
    elif t < T0[3]:  # S3 臉、眼睛拆細
        lt = t - T0[2]
        title(img, lt, "STEP 2 · 五官", "臉放大，再拆細", "一隻眼睛 9 層、嘴巴 6 層（程式切）")
        split = 1.9
        if lt < split + 0.4:
            a = ease(lt / 0.6) * (1 - ease((lt - split) / 0.4))
            sc = 0.9 + 0.1 * ease(lt / 1.2)
            paste_alpha(img, FACE, ((W - FACE.width * sc) / 2, 520 + (FACE.height * (1 - sc)) / 2), a, sc)
        if lt > split:
            tile_grid(img, lt - split, [(lab, im, dk) for lab, im, dk in EYE_IMG], 3, (300, 240), 520, stagger=0.15)
    elif t < T0[4]:  # S4 合回去
        lt = t - T0[3]
        title(img, lt, "BACK TOGETHER", "合回去，位置都對得上", "能量的圖層全部 0 px，不用另外對位")
        n = len(BODY)
        rng = np.random.default_rng(3)
        offs = rng.uniform(-1, 1, (n, 2)) * [360, 260]
        for i, (name, _) in enumerate(BODY):
            k = ease_io((lt - 0.2 - i * 0.16) / 0.9)
            im, (bx, by) = LAY[name]
            paste_alpha(img, im, (CX + bx + offs[i, 0] * (1 - k), CY + by + offs[i, 1] * (1 - k)), min(1, 0.15 + k))
    else:  # S5 動起來
        lt = t - T0[4]
        title(img, lt, "WEBGL2 · 不需要 CUBISM SDK", "然後，她動起來了", "眨眼、換表情、甩頭髮，約 60 FPS")
        e = eng_frame()
        if e is not None:
            paste_alpha(img, e, ((W - ENG_W) / 2, CY), ease(lt / 0.4))
        if lt > 0:
            # 前 0.4 秒疊著上一段的組合圖淡出，接得順
            a = 1 - ease(lt / 0.4)
            if a > 0:
                for name, _ in BODY:
                    im, (bx, by) = LAY[name]
                    paste_alpha(img, im, (CX + bx, CY + by), a)
        if lt > SCENES[4] - 3.2:
            k = ease((lt - (SCENES[4] - 3.2)) / 0.5)
            f = Image.new("RGBA", (W, 90)); ImageDraw.Draw(f).text((W // 2, 20), "github.com/ammosu/nb3-live2d", font=F(34), fill=ACC + (255,), anchor="ma")
            paste_alpha(img, f, (0, H - 120), k)
    return img


enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
                       stdin=subprocess.PIPE)
N = int(TOTAL * FPS)
for i in range(N):
    enc.stdin.write(frame(i / FPS).convert("RGB").tobytes())
    if i % 90 == 0:
        print(f"{i}/{N}", flush=True)
enc.stdin.close(); enc.wait(); eng.kill()
print("done", OUT, f"{TOTAL:.1f}s")
