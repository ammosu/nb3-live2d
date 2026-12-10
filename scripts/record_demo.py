"""錄 Studio 操作示範影片（仿 X 上 NB3 Live2D 的呈現：整個工作台、深色主題、游標點表情／口型、拉近臉、線框、展示模式）。

在 Xvfb 虛擬螢幕開系統 Chrome（kiosk），Playwright 照腳本操作，ffmpeg x11grab 錄全畫面。
Playwright 的滑鼠是 CDP 事件、不會動到 X 游標，所以頁面上疊一個假游標＋點擊漣漪。

用法（studio 先 vite preview 在 8795）：
  env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1200x24" uv run --with playwright python -I scripts/record_demo.py medium/video/demo_raw.mp4
"""
import os
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

OUT = sys.argv[1]
URL = "http://127.0.0.1:8795/"
W, H = 1920, 1080

CURSOR_JS = r"""
(() => {
  const c = document.createElement('div');
  c.id = '__fakecursor';
  c.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#fff" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  Object.assign(c.style, {position:'fixed', left:'0px', top:'0px', zIndex:2147483647, pointerEvents:'none', transform:'translate(-3px,-2px)'});
  const add = () => document.body && !document.getElementById('__fakecursor') && document.body.appendChild(c);
  document.addEventListener('DOMContentLoaded', add); add();
  window.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  window.addEventListener('mousedown', e => {
    const r = document.createElement('div');
    Object.assign(r.style, {position:'fixed', left:(e.clientX-18)+'px', top:(e.clientY-18)+'px', width:'36px', height:'36px', borderRadius:'50%',
      border:'3px solid rgba(255,190,60,.95)', zIndex:2147483646, pointerEvents:'none', transition:'transform .45s ease-out, opacity .45s ease-out'});
    document.body.appendChild(r);
    requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
    setTimeout(() => r.remove(), 500);
  }, true);
})();
"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=False,
                              args=["--ozone-platform=x11", "--kiosk", f"--window-size={W},{H + 86}", "--window-position=0,0", "--no-first-run",
                                    "--disable-infobars", "--disable-features=Translate,TranslateUI", "--lang=zh-TW", "--ignore-gpu-blocklist", "--hide-scrollbars"])
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, locale="zh-TW")
        ctx.add_init_script(CURSOR_JS)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_timeout(2500)
        mouse = pg.mouse
        pos = [W / 2, H / 2]

        def move(x, y, steps=30):
            mouse.move(x, y, steps=steps)
            pos[:] = [x, y]

        def click_text(t, pause=1800):
            el = pg.locator("button", has_text=t).first
            bb = el.bounding_box()
            move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=22)
            pg.wait_for_timeout(150)
            el.click()
            pg.wait_for_timeout(pause)

        def click_label(label, pause=1200):
            el = pg.get_by_label(label).first
            bb = el.bounding_box()
            move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=22)
            el.click()
            pg.wait_for_timeout(pause)

        # 深色主題、語言維持繁中
        pg.get_by_label("切換明暗主題").first.click()
        pg.wait_for_timeout(800)

        # 開始錄
        rec = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "x11grab", "-draw_mouse", "0", "-framerate", "30",
                                "-video_size", f"{W}x{H}", "-i", os.environ.get("DISPLAY", ":99") + "+0,86",  # 跳過瀏覽器工具列（kiosk 在 Playwright 下不生效）
                                "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", OUT],
                               stdin=subprocess.PIPE)
        t0 = time.time()
        pg.wait_for_timeout(1200)

        # 1. 游標跟隨：繞著角色晃，視線與頭跟著轉（約 6 秒）
        cx, cy = W / 2, H * 0.32
        for x, y in [(cx - 380, cy - 120), (cx + 380, cy - 80), (cx + 300, cy + 380), (cx - 300, cy + 360), (cx, cy)]:
            move(x, y, steps=45)
            pg.wait_for_timeout(250)

        # 2. 拉近到臉（點放大鈕＋拖曳平移）
        zin = pg.get_by_label("放大").first if pg.get_by_label("放大").count() else None
        zoom_bar = pg.locator("text=/^\\d+%$/").first.bounding_box()
        zx, zy = zoom_bar["x"] + zoom_bar["width"] + 22, zoom_bar["y"] + zoom_bar["height"] / 2
        move(zx, zy, steps=25)
        for _ in range(10):
            (zin.click() if zin else mouse.click(zx, zy))
            pg.wait_for_timeout(90)
        pg.wait_for_timeout(400)
        click_text("手動", pause=500)
        move(W / 2, 200, steps=25)
        mouse.down()
        move(W / 2, 760, steps=40)
        mouse.up()
        pg.wait_for_timeout(600)

        # 3. 表情與口型（拉近狀態）
        for e in ["開心", "俏皮眨眼", "鼓腮害羞", "星芒驚喜", "得意壞笑", "睏倦"]:
            click_text(e, pause=1700)
        click_text("預設", pause=600)
        for m in ["A", "I", "U", "E", "O", "閉"]:
            click_text(m, pause=700)

        # 4. 拉回全身、切回游標跟隨
        click_text("置中", pause=900)
        click_text("游標跟隨", pause=300)
        for x, y in [(cx - 250, cy + 100), (cx + 250, cy - 50)]:
            move(x, y, steps=35)

        # 5. 線框（看網格變形）＋圖層面板
        click_text("線框", pause=400)
        for x, y in [(cx - 350, cy - 100), (cx + 350, cy + 200), (cx, cy)]:
            move(x, y, steps=40)
        click_text("圖層", pause=800)
        lay = pg.locator("text=/圖層 \\(\\d+\\)/").first.bounding_box()
        move(lay["x"] + 120, lay["y"] + 300, steps=20)
        mouse.wheel(0, 900)
        pg.wait_for_timeout(1200)
        mouse.wheel(0, -900)
        pg.wait_for_timeout(600)
        click_text("線框", pause=500)
        click_text("物理", pause=1500)

        # 6. 展示模式收尾
        click_text("展示", pause=300)
        move(W - 120, H - 60, steps=30)
        pg.wait_for_timeout(7000)

        print(f"錄了 {time.time() - t0:.1f}s")
        rec.communicate(b"q")
        b.close()


if __name__ == "__main__":
    main()
