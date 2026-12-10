"""所有 NB3 圖層跟主圖的對齊數據 → medium/results.json。"""
import json
import sys
sys.path.insert(0, "scripts")
from check_align import load, score, search  # noqa: E402

KIND = {  # 去背＝只切不畫；補畫＝切＋補被擋住的部分；重畫＝整張重新畫（形狀可能變）
    "hair_bangs": "去背", "bangs_only": "去背", "hair_sides": "去背", "face_cutout": "去背", "features": "去背",
    "arms": "去背＋補畫", "back_hair": "去背＋補畫", "cardigan": "去背＋補畫", "skirt": "去背＋補畫", "bag": "去背＋補畫",
    "body_inner": "去背＋補畫", "ears": "去背＋補畫",
    "face_base": "重畫", "face_base_v2": "重畫", "expr_alt": "新畫（表情）", "pout": "新畫（表情）", "starry": "新畫（表情）",
}
SRC = {"hair_bangs": "raw", "face_base": "raw"}
master = load("raw2/master.png")
res = {}
for name, kind in KIND.items():
    p = f"{SRC.get(name, 'raw2')}/{name}.png"
    layer = load(p)
    raw, n = score(master, layer, 0, 0, 2)
    entry = {"kind": kind, "inlier_at_origin": round(float(raw), 3), "n_px_sampled": int(n)}
    if kind in ("去背", "去背＋補畫"):
        sc, s, dx, dy = search(master, layer)
        entry.update(best_scale=round(float(s), 3), best_dx=int(dx), best_dy=int(dy), inlier_best=round(float(sc), 3))
    res[name] = entry
    print(name, entry, flush=True)
json.dump(res, open("medium/results_align.json", "w"), ensure_ascii=False, indent=1)
