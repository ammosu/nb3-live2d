"""三格對照：主圖／四層重組／視差測試（後髮 -dx、瀏海 +dx，模擬轉頭），看有沒有破洞。"""
import sys
from PIL import Image, ImageDraw

R = "raw2/"
m = Image.open(R + "master.png").convert("RGBA")
back = Image.open(R + "back_hair.png").convert("RGBA")
face = Image.open(R + "face_base_v2.png").convert("RGBA")
cut = Image.open(R + "face_cutout.png").convert("RGBA")  # 五官先借用去背版
bangs = Image.open("raw/hair_bangs.png").convert("RGBA")
W, H = m.size


def comp(shift):
    c = Image.new("RGBA", m.size, (60, 64, 80, 255))
    c.alpha_composite(back, (-shift, 0))
    c.alpha_composite(face)
    c.alpha_composite(cut)
    c.alpha_composite(bangs, (shift, 0))
    return c


box = (500, 60, 1250, 1060)
panels = [("master", Image.alpha_composite(Image.new("RGBA", m.size, (60, 64, 80, 255)), m)),
          ("4 layers", comp(0)), ("parallax +-28px", comp(28)), ("bare: back+face only", None)]
bare = Image.new("RGBA", m.size, (60, 64, 80, 255)); bare.alpha_composite(back); bare.alpha_composite(face)
panels[3] = (panels[3][0], bare)
pw = box[2] - box[0]
out = Image.new("RGB", (pw * 4, box[3] - box[1] + 40), (30, 30, 36))
d = ImageDraw.Draw(out)
for i, (t, im) in enumerate(panels):
    out.paste(im.crop(box).convert("RGB"), (i * pw, 40))
    d.text((i * pw + 10, 12), t, fill=(240, 240, 240))
out = out.resize((out.width // 2, out.height // 2))
out.save(sys.argv[1])
