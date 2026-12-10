"""把一張或多張圖層疊在深色底上縮小預覽（並排）。"""
import sys
from PIL import Image
ims = []
for p in sys.argv[2:]:
    f = Image.open(p).convert("RGBA")
    bg = Image.new("RGBA", f.size, (60, 64, 80, 255)); bg.alpha_composite(f)
    ims.append(bg.convert("RGB").resize((f.width // 4, f.height // 4)))
out = Image.new("RGB", (sum(i.width for i in ims), ims[0].height))
x = 0
for i in ims:
    out.paste(i, (x, 0)); x += i.width
out.save(sys.argv[1])
