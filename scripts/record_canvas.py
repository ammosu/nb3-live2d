"""錄引擎畫布（保留 alpha）給動態說明片用：直式大視窗、展示模式。

用法: env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1200x2100x24" \
        uv run --with playwright python -I scripts/record_canvas.py medium/video/canvas_tall.webm 12
"""
import base64
import sys

from playwright.sync_api import sync_playwright

OUT, SECS = sys.argv[1], float(sys.argv[2])
W, H = 1200, 1920

JS = """async (ms) => {
  const cv=[...document.querySelectorAll('canvas')].sort((a,b)=>b.width*b.height-a.width*a.height)[0];
  const st=cv.captureStream(30); const r=new MediaRecorder(st,{mimeType:'video/webm;codecs=vp9', videoBitsPerSecond:20e6});
  const ch=[]; r.ondataavailable=e=>ch.push(e.data); const done=new Promise(res=>r.onstop=res);
  r.start(); await new Promise(res=>setTimeout(res, ms)); r.stop(); await done;
  const b=new Blob(ch); const buf=new Uint8Array(await b.arrayBuffer());
  let s=''; for (let i=0;i<buf.length;i+=0x8000) s+=String.fromCharCode.apply(null, buf.subarray(i,i+0x8000));
  return [btoa(s), cv.width, cv.height];
}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=False,
                          args=["--ozone-platform=x11", f"--window-size={W},{H + 90}", "--ignore-gpu-blocklist",
                                "--disable-features=Translate,TranslateUI"])
    pg = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1).new_page()
    pg.goto("http://127.0.0.1:8795/")
    pg.wait_for_timeout(2500)
    pg.locator("button", has_text="展示").first.click()
    pg.wait_for_timeout(800)
    data, cw, ch = pg.evaluate(JS, int(SECS * 1000))
    open(OUT, "wb").write(base64.b64decode(data))
    print("canvas", cw, ch, "->", OUT)
    b.close()
