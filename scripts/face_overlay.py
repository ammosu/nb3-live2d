"""把臉底層的輪廓（紅線）疊到主圖上，量下巴與左右臉頰位置差。"""
import sys
import numpy as np
from PIL import Image, ImageFilter

m = Image.open(sys.argv[1]).convert("RGBA")
f = Image.open(sys.argv[2]).convert("RGBA")
out = sys.argv[3]
A = np.asarray(f.getchannel("A")) > 128
ys, xs = np.nonzero(A)
print("face layer bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max(), "chin x", int(xs[ys == ys.max()].mean()))
edge = f.getchannel("A").point(lambda a: 255 if a > 128 else 0).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
bg = Image.new("RGBA", m.size, (60, 64, 80, 255))
o = bg.copy(); o.alpha_composite(m)
o.paste(Image.new("RGBA", m.size, (255, 0, 0, 255)), (0, 0), edge)
o.crop((560, 300, 1200, 900)).convert("RGB").save(out)
