# NB3 Live2D：用 Nano Banana 3 把一張角色圖拆成會動的 Live2D

用 Google AI Studio 的 Nano Banana 3（NB3）把一張原創角色圖拆成 42 個圖層，接上 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)（MIT）的 WebGL2 引擎，在瀏覽器裡轉頭、眨眼、換表情、甩頭髮，不需要 Cubism SDK。

![](medium/video/showcase.gif)

完整過程與數據見 [medium/article.md](medium/article.md)；開發筆記在 [medium/NOTES.md](medium/NOTES.md)，全部 prompt 在 [medium/prompts.md](medium/prompts.md)。

## 結果摘要

- NB3 拆出來的圖層，能量測的位置全部跟主圖對齊（最佳位移 0 px），顏色有輕微差異（「只切」的圖層每通道差 ≤10 的像素佔 86–90%）。
- 整張重畫的「無五官臉」跟主圖的差異在量測誤差內，直接使用。
- 眼睛、嘴巴的細分（眼白、虹膜、高光、睫毛、口腔、牙齒、舌頭…）由 `scripts/build_rig.py` 自動切，不寫死座標。
- 引擎只改一處（脖子底部高度改讀設定檔）。

## 怎麼跑

```bash
# 看成品
cd studio && npm install && npm run build && npx vite preview --port 8795

# 從 NB3 圖層重建 42 層 rig（輸出到 studio/public/model）
uv run --with numpy,pillow,scipy python -I scripts/build_rig.py raw2 studio/public/model verify.png

# 對齊數據、文章用圖
python3 -I scripts/align_all.py
python3 -I scripts/make_figs.py
```

## 目錄

| 路徑 | 內容 |
|---|---|
| `raw2/` | NB3 生成的主圖與 16 張圖層（1752×2336 透明 PNG） |
| `raw/` | 第一階段的驗證圖層（瀏海、臉底 v1 等） |
| `scripts/build_rig.py` | 圖層 → 42 層 rig（取代原 repo 的 `process_rig.mjs`） |
| `scripts/check_align.py`、`align_all.py`、`fit_face.py` | 對齊量測 |
| `scripts/make_figs.py`、`record_demo.py` | 文章用圖、示範影片錄影（Xvfb＋Playwright＋ffmpeg） |
| `studio/` | langcore-live2d-studio 的修改版（見 `studio/README.md`） |
| `ref/original_rig.json` | 原 repo 的 rig.json（借用網格密度與部件名稱） |
| `medium/` | 文章、筆記、prompt、對齊數據、圖、影片 |

## 授權與來源

- `studio/` 改自 [Misakago/langcore-live2d-studio](https://github.com/Misakago/langcore-live2d-studio)，MIT 授權，原授權檔保留在 `studio/LICENSE`。
- `studio/public/mediapipe/` 為 Google MediaPipe（Apache-2.0），沿用原 repo 的離線打包。
- 角色與所有圖層由 Nano Banana 3（Google AI Studio）生成，為原創角色。
- 其餘程式（`scripts/`）以 MIT 授權釋出，見 `LICENSE`。
