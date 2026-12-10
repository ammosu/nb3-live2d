"""文章用的說明動畫與流程圖 → medium/fig/10_pipeline.png、medium/video/*.gif。

用法: python3 -I scripts/make_gifs.py
"""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
R2 = ROOT / "raw2"
PARTS = ROOT / "studio" / "public" / "model" / "parts"
V = ROOT / "medium" / "video"
FIG = ROOT / "medium" / "fig"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
INK, SUB, ACC, BG = (32, 38, 56), (100, 108, 128), (74, 108, 176), (240, 243, 248)


def F(sz):
    return ImageFont.truetype(FONT, sz, index=2)


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def gif(src, out, vf, ss=None, t=None, fps=12, colors=160, pre=()):
    a = list(pre)
    if ss is not None:
        a += ["-ss", str(ss)]
    if t is not None:
        a += ["-t", str(t)]
    a += ["-i", str(src)]
    ff(*a, "-filter_complex", f"{vf},fps={fps},split[a][b];[a]palettegen=max_colors={colors}[p];[b][p]paletteuse=dither=sierra2_4a", str(out))
    print(out.name, round(out.stat().st_size / 1e6, 2), "MB")


# 1. 合回去（動態說明片 S4：14.8–18.6 秒）
gif(V / "motion.mp4", V / "assemble.gif", "crop=880:1440:100:440,scale=330:-1:flags=lanczos", ss=14.8, t=3.8, fps=15)

# 2. 線框：網格跟著轉頭變形（示範影片 45–51.5 秒）
gif(V / "demo_1080p.mp4", V / "wireframe.gif", "crop=600:1040:660:40,scale=300:-1:flags=lanczos", ss=45, t=6.5, fps=12)

# 3. 結尾編舞：驚喜→大笑搖擺→說話→眨眼（帶 alpha 的引擎錄影疊淺底）
gif(V / "finale_raw.webm", V / "finale.gif",
    "color=c=0xEEF2F8:s=1200x1920[bg];[bg][0]overlay=shortest=1,crop=856:1000:180:258,scale=380:-1:flags=lanczos",
    ss=1.8, t=6.0, fps=15, pre=("-c:v", "libvpx-vp9"))

# 4. 8 種表情（取代靜態格子圖；原本 24 秒太大，降幀率）
gif(V / "expressions.mp4", V / "expressions_small.gif", "scale=300:-1:flags=lanczos", fps=8, colors=128)

# 5. 眼睛一層一層疊上去
rig = {p["id"]: p for p in json.load(open(ROOT / "studio/public/model/rig.json"))["parts"]}
order = [("眼白（遮罩）", "eye_R_sclera"), ("虹膜", "eye_R_iris"), ("次高光", "eye_R_highlight_sub"), ("主高光", "eye_R_highlight_main"),
         ("下睫毛", "eye_R_lashes_lower"), ("上睫毛", "eye_R_lashes_upper"), ("雙眼皮", "eye_R_crease")]
alt = [("閉眼（換掉睜眼那幾層）", "eye_R_closed"), ("星星眼（疊在虹膜上）", "eye_R_starry")]
ids = [i for _, i in order + alt]
x0 = min(rig[i]["bounds"]["x"] for i in ids) - 6; y0 = min(rig[i]["bounds"]["y"] for i in ids) - 6
x1 = max(rig[i]["bounds"]["x"] + rig[i]["bounds"]["w"] for i in ids) + 6; y1 = max(rig[i]["bounds"]["y"] + rig[i]["bounds"]["h"] for i in ids) + 6
SC = 6
EW, EH = (x1 - x0) * SC, (y1 - y0) * SC


def part(pid):
    c = Image.new("RGBA", (x1 - x0, y1 - y0))
    c.alpha_composite(Image.open(PARTS / f"{pid}.png").convert("RGBA"), (rig[pid]["bounds"]["x"] - x0, rig[pid]["bounds"]["y"] - y0))
    return c.resize((EW, EH), Image.Resampling.LANCZOS)


SKIN = (250, 228, 216, 255)
CW, CH = max(EW, 520) + 40, EH + 150
frames, durs = [], []


def card(layers, label, step):
    im = Image.new("RGBA", (CW, CH), SKIN)
    for l in layers:
        im.alpha_composite(l, ((CW - EW) // 2, 110))
    d = ImageDraw.Draw(im)
    d.text((24, 22), step, font=F(26), fill=ACC)
    d.text((24, 58), label, font=F(34), fill=INK)
    return im.convert("RGB")


stack = []
for i, (lab, pid) in enumerate(order):
    stack.append(part(pid))
    frames.append(card(stack, f"+ {lab}", f"第 {i + 1} 層 / 共 9 層")); durs.append(900)
durs[-1] = 1400
closed = [part("eye_R_closed")]
frames.append(card(closed, alt[0][0], "第 8 層")); durs.append(1400)
starry = stack + [part("eye_R_starry")]
frames.append(card(starry, alt[1][0], "第 9 層")); durs.append(1600)
frames[0].save(V / "eye_build.gif", save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
print("eye_build.gif", round((V / "eye_build.gif").stat().st_size / 1e6, 2), "MB")

# 6. 整體流程圖
master = Image.open(R2 / "master.png").convert("RGBA").crop((250, 70, 1510, 2336))
th = 300


def fit(im, h=th):
    im = im.copy(); im.thumbnail((10_000, h), Image.Resampling.LANCZOS); return im


def mini_grid(names, cell=95):
    g = Image.new("RGBA", (cell * 2 + 8, cell * 2 + 8))
    for k, n in enumerate(names):
        im = Image.open(R2 / f"{n}.png").convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
        im.thumbnail((cell - 8, cell - 8), Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", (cell, cell), (255, 255, 255, 200)); tile.alpha_composite(im, ((cell - im.width) // 2, (cell - im.height) // 2))
        g.alpha_composite(tile, ((k % 2) * (cell + 8), (k // 2) * (cell + 8)))
    return g.resize((th - 40, th - 40), Image.Resampling.LANCZOS)


eye = part("eye_R_sclera")
for pid in ["eye_R_iris", "eye_R_highlight_sub", "eye_R_highlight_main", "eye_R_lashes_lower", "eye_R_lashes_upper", "eye_R_crease"]:
    eye.alpha_composite(part(pid))
eye_tile = Image.new("RGBA", (EW + 20, EH + 20), SKIN); eye_tile.alpha_composite(eye, (10, 10))

wf = Image.open("/tmp/nb3_wf.png").convert("RGBA") if Path("/tmp/nb3_wf.png").exists() else None
ff("-ss", "47", "-i", str(V / "demo_1080p.mp4"), "-frames:v", "1", "-vf", "crop=600:1040:660:40", "/tmp/nb3_wf.png")
wf = Image.open("/tmp/nb3_wf.png").convert("RGBA")
happy = Image.open(FIG / "expr" / "happy.png").convert("RGBA")
happy = happy.crop(happy.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox())

steps = [
    ("1  主圖", "NB3 生成一張正面圖", fit(master)),
    ("2  拆部件", "NB3 拆成 14 張圖層", mini_grid(["back_hair", "cardigan", "skirt", "features"])),
    ("3  切細", "程式切成 42 層", fit(eye_tile, 150)),
    ("4  接引擎", "網格變形＋物理", fit(wf)),
    ("5  動起來", "瀏覽器裡即時互動", fit(happy)),
]
COLW, GAP = 300, 70
W = len(steps) * COLW + (len(steps) - 1) * GAP + 80
H = th + 200
img = Image.new("RGBA", (W, H), BG + (255,))
d = ImageDraw.Draw(img)
for k, (t1, t2, im) in enumerate(steps):
    x = 40 + k * (COLW + GAP)
    d.rounded_rectangle([x, 30, x + COLW, 30 + th + 20], radius=22, fill=(255, 255, 255, 255), outline=(206, 214, 228), width=2)
    img.alpha_composite(im, (x + (COLW - im.width) // 2, 40 + (th - im.height) // 2))
    d.text((x + COLW // 2, th + 76), t1, font=F(32), fill=INK, anchor="ma")
    d.text((x + COLW // 2, th + 122), t2, font=F(24), fill=SUB, anchor="ma")
    if k < len(steps) - 1:
        ax = x + COLW + 12
        d.line([(ax, 40 + th // 2), (ax + 34, 40 + th // 2)], fill=ACC, width=6)
        d.polygon([(ax + 34, 40 + th // 2 - 12), (ax + 50, 40 + th // 2), (ax + 34, 40 + th // 2 + 12)], fill=ACC)
img.convert("RGB").save(FIG / "10_pipeline.png")
print("10_pipeline.png", img.size)
