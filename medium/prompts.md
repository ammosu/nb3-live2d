# 這次用到的 Nano Banana 3 prompt（全部）

環境：Google AI Studio Playground，模型 `gemini-nano-banana-3`（Nano Banana 3），PRO 帳號不綁 API key。
設定：Output format = Images only、Aspect ratio = 3:4、Resolution = 2K（輸出 1752×2336）、Background = Transparent（PNG）、Thinking = High、Google 搜尋關閉。

## 0. 主圖（文字生圖）

```
Original anime character design for a Live2D rigging master sheet. A young woman with medium-length wavy chestnut-brown hair with a light honey gradient at the tips, separate side locks framing the face, short front bangs, one small ahoge. Amber eyes. She wears a sage-green knit cardigan open over a cream blouse with a small brown ribbon tie, a dark-brown high-waisted A-line skirt, and a small canvas shoulder bag strap. Full body from head to mid-thigh, perfectly front-facing, symmetrical relaxed A-pose with arms held slightly away from the torso so the sleeves never overlap the body. Neutral calm expression: eyes wide open looking straight at the viewer, gentle closed-mouth smile. Flat even lighting, clean anime cel shading, crisp dark-brown lineart. Character centered horizontally, head near the top third. Transparent background, no shadow on the ground, no text.
```

## 共用前綴（第二階段每張都加）

```
Layer extraction for Live2D rigging. Use the attached character image as the exact reference. Keep the exact same canvas size, and keep every kept pixel at exactly the same position and scale as in the reference (pixel-aligned; do not move, rescale or recrop). Everything else fully transparent.
```
後面接「Use the attached image in my FIRST message.」再接各圖層的描述。

## 各圖層

| 圖層 | 描述（接在前綴後） | 結果 |
|---|---|---|
| 手臂 | Output ONLY both arms including the full cardigan sleeves, cuffs and hands, from the shoulder seams down. Repaint the inner side of each sleeve where it touched the torso so each arm is a complete shape. No torso, no cardigan body, no blouse, no hair, no head, no bag strap. | 0 px |
| 瀏海＋側髮＋呆毛（第一階段） | output ONLY the front hair layer: the front bangs, the crown/top of the head hair and the ahoge, i.e. all hair that sits in front of the face. Exclude the back hair… No face, no skin, no body. | 0 px |
| 純瀏海 | Output ONLY the center front bangs and the crown/top-of-head hair together with the ahoge. EXCLUDE the two long side locks that hang down beside the cheeks, and exclude the back hair. No face, no skin, no body. | 0 px |
| 側髮 | Output ONLY the two long side locks of hair that hang down in front of the shoulders beside the cheeks (left and right), including the part hidden under the bangs up to the hairline. Exclude the center bangs, crown, ahoge and back hair. No face, no skin, no body. | 0 px |
| 後髮 | output ONLY the back hair layer: the hair mass behind the head and the long hair falling behind the neck and shoulders. Repaint the parts that were hidden behind the face, neck and body so the back hair is one continuous filled shape. Exclude the front bangs, crown, ahoge and the side locks in front of the face… | 0 px（補畫被擋住處） |
| 無五官臉（v1） | output ONLY the bare face skin layer: an earless, featureless face base… Remove all hair, eyes, eyebrows, eyelashes, mouth, nose, ears, neck and body. Fill the forehead and every area that was covered by bangs, eyes, brows and mouth with clean, smooth skin… keep the soft cheek blush. | 約 1%、2–3 px |
| 無五官臉（v2，採用） | Redo the face base layer… cut out the face skin region exactly as it appears there and keep its visible outline identical — the jaw line, cheek contour and chin tip must stay at the exact same pixels… Then only paint over the eyes, eyebrows, nose and mouth with plain skin, and extend the skin upward under where the bangs were… | 約 1%、2 px |
| 可見臉部（對位基準） | Segmentation cutout, no redrawing… cut out exactly the visible face region (skin of the face including the eyes, eyebrows, nose and mouth drawn on it), pixel-for-pixel as it appears. Do not repaint… | 0 px |
| 五官 | Output ONLY the facial features drawn on the face, with NO skin: both eyes complete (eye whites, irises, pupils, highlights, upper and lower eyelashes, double-eyelid crease lines), both eyebrows, the nose mark and the closed smiling mouth line. Draw the eyebrows complete even where the bangs cover them. No skin, no blush, no face outline, no hair. | 0 px，眉毛被瀏海蓋住的部分有補 |
| 閉眼＋張嘴 | Draw an alternate expression kit as features only, with NO skin: (1) both eyes CLOSED as happy upward-curved closed-eye lash lines (^ ^ shape), placed exactly where the open eyes are; (2) the mouth OPEN in a cheerful 'ah' shape, showing the dark mouth interior, a row of upper teeth and a pink tongue, centered exactly where the closed mouth is and about the same width… | 位置對；閉眼是往上彎的 ^ ^ |
| 內層（第 1 次，失敗） | Output ONLY the inner body base layer…: the neck…, the cream blouse…, and both bare legs from under the skirt down (repaint the upper thighs hidden by the skirt)… | **沒有出圖**（無錯誤訊息；原因不確定） |
| 內層（採用） | Output ONLY the neck and the cream blouse with its collar and brown ribbon tie, plus the legs below the skirt. The neck should extend a little higher, up under the chin. Complete the blouse where the cardigan fronts and the bag strap overlapped it… Extend the legs slightly upward under the skirt hem. Exclude the head, hair, cardigan, sleeves, hands, skirt, bag and strap. | 0 px（6 成以上是補畫） |
| 針織外套 | Output ONLY the sage-green knit cardigan BODY (the open front panels, shoulders, back collar and ribbed hem), WITHOUT the sleeves (cut at the shoulder seams). Complete the parts of the cardigan hidden behind the hair and the bag strap… | 0 px |
| 裙子 | Output ONLY the dark-brown high-waisted A-line skirt, complete, including the parts hidden behind the cardigan hem, the hands and the bag (repaint them)… | 未量測（顏色單一，搜尋不可靠）；下擺輪廓目視跟主圖重合 |
| 斜背包 | Output ONLY the canvas shoulder bag together with its full diagonal strap… Complete the strap where the hair covers it… | 0 px |
| 耳朵 | Output ONLY the two ears (left and right), complete, including the parts hidden under the hair. They must sit exactly where the ears are on the side of the head… | 未量測（大部分被頭髮蓋住）；只跟臉底一起目視過 |
| O 型嘴 | Output ONLY one small rounded 'O' pout mouth…, centered exactly where the closed mouth is, matching the lineart style… | 位置對 |
| 星星眼 | Output ONLY two sparkling star-shaped highlights…: one bright four-pointed white-gold star sparkle centered on each iris, sized to fit inside the iris… | 剛好落在虹膜上 |
