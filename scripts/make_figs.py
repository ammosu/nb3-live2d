"""Medium 文章用圖 → medium/fig/。

用法: python3 -I scripts/make_figs.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
R2 = ROOT / "raw2"
FIG = ROOT / "medium" / "fig"
PARTS = ROOT / "studio" / "public" / "model" / "parts"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG = (238, 242, 248, 255)
INK = (40, 44, 60)
FIG.mkdir(parents=True, exist_ok=True)


def font(sz):
    return ImageFont.truetype(FONT, sz, index=2)  # index 2 = TC


def checker(size, cell=16):
    im = Image.new("RGBA", size, (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, size[1], cell):
        for x in range(0, size[0], cell):
            if (x // cell + y // cell) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(228, 230, 236, 255))
    return im


def on(bg_img, layer):
    out = bg_img.copy()
    out.alpha_composite(layer)
    return out


def rgba(p):
    return Image.open(p).convert("RGBA")


def tile_grid(items, cols, tile, label_h=44, pad=16, title=None, bg="checker"):
    """items: [(label, RGBA image)]，每張等比塞進 tile。"""
    rows = (len(items) + cols - 1) // cols
    th = 64 if title else 0
    W = cols * (tile[0] + pad) + pad
    H = th + rows * (tile[1] + label_h + pad) + pad
    out = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    if title:
        d.text((pad, 14), title, font=font(30), fill=INK)
    for i, it in enumerate(items):
        lab, im = it[0], it[1]
        dark = len(it) > 2 and it[2] == "dark"
        r, c = divmod(i, cols)
        x = pad + c * (tile[0] + pad)
        y = th + pad + r * (tile[1] + label_h + pad)
        base = Image.new("RGBA", tile, (60, 64, 80, 255)) if dark else (checker(tile) if bg == "checker" else Image.new("RGBA", tile, BG))
        im = im.copy()
        im.thumbnail(tile, Image.Resampling.LANCZOS)
        base.alpha_composite(im, ((tile[0] - im.width) // 2, (tile[1] - im.height) // 2))
        out.alpha_composite(base, (x, y))
        d.text((x + tile[0] // 2, y + tile[1] + 8), lab, font=font(22), fill=INK, anchor="ma")
    return out


# 1. 主圖
m = rgba(R2 / "master.png")
on(Image.new("RGBA", m.size, BG), m).convert("RGB").resize((m.width // 2, m.height // 2), Image.Resampling.LANCZOS).save(FIG / "01_master.jpg", quality=92)

# 2. NB3 拆出來的圖層一覽（全部用同一個裁切框，方便看出位置都對齊主圖）
order = [("主圖", "master"), ("後髮", "back_hair"), ("瀏海", "bangs_only"), ("側髮", "hair_sides"),
         ("無五官臉", "face_base_v2"), ("耳朵", "ears"), ("五官", "features"), ("閉眼＋張嘴", "expr_alt"),
         ("O 型嘴", "pout"), ("星星眼", "starry"), ("手臂", "arms"), ("襯衫、脖子、腿", "body_inner"),
         ("針織外套", "cardigan"), ("裙子", "skirt"), ("斜背包", "bag")]
crop = (230, 80, 1530, 2336)
items = [(lab, rgba(R2 / f"{n}.png").crop(crop)) for lab, n in order]
tile_grid(items, 5, (260, 450), title="Nano Banana 3 拆出來的 14 張圖層（同一個裁切框）").convert("RGB").save(FIG / "02_nb3_layers.jpg", quality=90)

# 3. 對齊：去背型（瀏海）vs 重畫型（無五官臉），紅線＝圖層輪廓疊在主圖上
def outline_on_master(layer, box):
    edge = layer.getchannel("A").point(lambda a: 255 if a > 128 else 0).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    o = on(Image.new("RGBA", m.size, BG), m)
    o.paste(Image.new("RGBA", m.size, (230, 30, 40, 255)), (0, 0), edge)
    return o.crop(box)


box = (600, 160, 1150, 780)
a = outline_on_master(rgba(R2 / "bangs_only.png"), box)
b = outline_on_master(rgba(R2 / "face_base_v2.png"), box)
tile_grid([("瀏海（去背）：0 px\n紅線＝圖層邊界", a), ("無五官臉（重畫）：下巴同一點，差異在量測誤差內\n紅線外擴處是被頭髮蓋住、NB3 補畫的部分", b)], 2, (550, 620), label_h=80, bg="plain").convert("RGB").save(FIG / "03_align_overlay.jpg", quality=92)

# 4. 眼睛拆 9 層（右眼）
eye_ids = [("眼白遮罩", "eye_R_sclera"), ("虹膜", "eye_R_iris"), ("主高光", "eye_R_highlight_main"), ("次高光", "eye_R_highlight_sub"),
           ("上睫毛", "eye_R_lashes_upper"), ("下睫毛", "eye_R_lashes_lower"), ("雙眼皮", "eye_R_crease"), ("閉眼", "eye_R_closed"), ("星星眼", "eye_R_starry")]
rig = {p["id"]: p for p in json.load(open(PARTS.parent / "rig.json"))["parts"]}
ex = min(rig[i]["bounds"]["x"] for _, i in eye_ids)
ey = min(rig[i]["bounds"]["y"] for _, i in eye_ids)
ex1 = max(rig[i]["bounds"]["x"] + rig[i]["bounds"]["w"] for _, i in eye_ids)
ey1 = max(rig[i]["bounds"]["y"] + rig[i]["bounds"]["h"] for _, i in eye_ids)
ew, eh = ex1 - ex, ey1 - ey


def placed(pid):
    c = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
    p = rig[pid]
    c.alpha_composite(rgba(PARTS / f"{pid}.png"), (p["bounds"]["x"] - ex, p["bounds"]["y"] - ey))
    return c.resize((ew * 3, eh * 3), Image.Resampling.LANCZOS)


DARK = {"eye_R_sclera", "eye_R_highlight_main", "eye_R_highlight_sub", "eye_R_starry"}
eye_items = [(lab + ("（深底）" if pid in DARK else ""), placed(pid), "dark" if pid in DARK else "") for lab, pid in eye_ids]
full = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
for pid in ["eye_R_sclera", "eye_R_iris", "eye_R_highlight_sub", "eye_R_highlight_main", "eye_R_lashes_lower", "eye_R_lashes_upper", "eye_R_crease"]:
    p = rig[pid]
    full.alpha_composite(rgba(PARTS / f"{pid}.png"), (p["bounds"]["x"] - ex, p["bounds"]["y"] - ey))
eye_items.insert(0, ("疊起來", full.resize((ew * 3, eh * 3), Image.Resampling.LANCZOS)))
tile_grid(eye_items, 5, (260, 200), title="一隻眼睛拆成 9 層（程式切，不是 NB3 直接給的）").convert("RGB").save(FIG / "04_eye_layers.jpg", quality=92)

# 5. 嘴巴
mouth_ids = [("閉嘴", "mouth_closed"), ("口腔遮罩", "mouth_cavity"), ("牙齒", "mouth_teeth"), ("舌頭", "mouth_tongue"), ("張嘴唇線", "mouth_lip_open"), ("O 型嘴", "mouth_pout")]
mx = min(rig[i]["bounds"]["x"] for _, i in mouth_ids)
my = min(rig[i]["bounds"]["y"] for _, i in mouth_ids)
mx1 = max(rig[i]["bounds"]["x"] + rig[i]["bounds"]["w"] for _, i in mouth_ids)
my1 = max(rig[i]["bounds"]["y"] + rig[i]["bounds"]["h"] for _, i in mouth_ids)


def placed_m(pid):
    c = Image.new("RGBA", (mx1 - mx, my1 - my), (0, 0, 0, 0))
    p = rig[pid]
    c.alpha_composite(rgba(PARTS / f"{pid}.png"), (p["bounds"]["x"] - mx, p["bounds"]["y"] - my))
    return c.resize(((mx1 - mx) * 4, (my1 - my) * 4), Image.Resampling.LANCZOS)


tile_grid([(lab, placed_m(pid)) for lab, pid in mouth_ids], 6, (200, 170), title="嘴巴 6 層").convert("RGB").save(FIG / "05_mouth_layers.jpg", quality=92)

# 6. 重組驗證（主圖／42 層重組／開心表情）
v = Image.open(ROOT / "verify.png").convert("RGB")
v.resize((v.width // 2, v.height // 2), Image.Resampling.LANCZOS).save(FIG / "06_recompose.jpg", quality=92)

# 7. 表情 8 種（從錄影抽格）
expr = [("預設", "neutral"), ("開心", "happy"), ("俏皮眨眼", "wink"), ("鼓腮害羞", "puff"), ("星芒驚喜", "starry"), ("得意壞笑", "smug"), ("睏倦", "sleepy"), ("專注", "focus")]
ex_items = [(lab, rgba(FIG / "expr" / f"{n}.png").crop((757, 88, 1097, 428))) for lab, n in expr]
tile_grid(ex_items, 4, (340, 330), bg="plain").convert("RGB").save(FIG / "07_expressions.jpg", quality=92)

# 8. 極端姿勢（Studio 截圖裁出角色）
pose = rgba(FIG / "shots" / "studio_pose_extreme.jpg").crop((560, 70, 1010, 740))
pose.convert("RGB").save(FIG / "08_pose_extreme.jpg", quality=92)

print("ok", sorted(p.name for p in FIG.glob("*.jpg")))
