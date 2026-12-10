"""錄結尾編舞（帶 alpha 的引擎畫布）：用 window.__studioDemo.setMockTracking 逐格餵參數，
參數照樣經過物理模擬，頭髮、裙子、包包會跟著甩。

編舞（約 11 秒）：看旁邊發呆 → 轉頭看鏡頭眨眼 → 星星眼驚喜 → 閉眼大笑揮手搖擺 → 對鏡頭說話點頭
→ 俏皮眨眼歪頭 → 鼓腮 → 歪頭微笑收尾。

用法: env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1200x2100x24" \
        uv run --with playwright python -I scripts/record_finale.py medium/video/finale_raw.webm
"""
import base64
import json
import sys

from playwright.sync_api import sync_playwright

OUT = sys.argv[1]
W, H = 1200, 1920
DUR = 11.0

# (秒, {參數}) — 沒寫到的參數沿用上一個關鍵格；關鍵格之間用 smoothstep 補間
N = dict(ParamAngleX=0, ParamAngleY=0, ParamAngleZ=0, ParamBodyAngleX=0, ParamBodyAngleY=0, ParamBodyAngleZ=0,
         ParamEyeLOpen=1, ParamEyeROpen=1, ParamEyeLSmile=0, ParamEyeRSmile=0, ParamEyeBallX=0, ParamEyeBallY=0,
         ParamEyeStarry=0, ParamBrowLY=0, ParamBrowRY=0, ParamBrowLForm=0, ParamBrowRForm=0,
         ParamMouthOpenY=0, ParamMouthForm=0.4, ParamMouthFunnel=0, ParamMouthPucker=0, ParamMouthX=0,
         ParamCheekPuff=0, ParamCheek=0.2, ParamArmL=0, ParamArmR=0)
KEYS = [
    (0.0, dict(N, ParamAngleX=-18, ParamAngleY=-6, ParamAngleZ=5, ParamBodyAngleX=-5, ParamEyeBallX=-0.8, ParamEyeBallY=-0.3,
               ParamEyeLOpen=0.8, ParamEyeROpen=0.8, ParamMouthForm=0.1, ParamBrowLY=-0.2, ParamBrowRY=-0.2)),
    (1.0, dict(ParamAngleX=-18, ParamEyeBallX=-0.8)),
    # 轉頭看鏡頭
    (1.5, dict(ParamAngleX=2, ParamAngleY=2, ParamAngleZ=0, ParamBodyAngleX=0, ParamEyeBallX=0, ParamEyeBallY=0,
               ParamEyeLOpen=1, ParamEyeROpen=1, ParamMouthForm=0.4, ParamBrowLY=0, ParamBrowRY=0)),
    # 星星眼驚喜
    (2.1, dict(ParamEyeStarry=1, ParamEyeLOpen=1.2, ParamEyeROpen=1.2, ParamBrowLY=0.9, ParamBrowRY=0.9, ParamBrowLForm=0.6, ParamBrowRForm=0.6,
               ParamMouthOpenY=0.55, ParamMouthFunnel=0.8, ParamMouthForm=0, ParamAngleY=12, ParamBodyAngleY=6, ParamArmL=-0.3, ParamArmR=-0.3, ParamCheek=0.6)),
    (3.0, dict(ParamAngleY=9, ParamBodyAngleY=4)),
    # 閉眼大笑、手往外擺、身體左右搖
    (3.4, dict(ParamEyeStarry=0, ParamEyeLOpen=0.15, ParamEyeROpen=0.15, ParamEyeLSmile=1, ParamEyeRSmile=1, ParamBrowLY=0.4, ParamBrowRY=0.4,
               ParamBrowLForm=0, ParamBrowRForm=0, ParamMouthOpenY=0.9, ParamMouthFunnel=0, ParamMouthForm=1, ParamCheek=1,
               ParamAngleY=4, ParamBodyAngleY=0, ParamBodyAngleZ=9, ParamAngleZ=8, ParamArmL=0.9, ParamArmR=-0.2)),
    (3.9, dict(ParamBodyAngleZ=-9, ParamAngleZ=-8, ParamArmL=-0.2, ParamArmR=0.9)),
    (4.4, dict(ParamBodyAngleZ=9, ParamAngleZ=8, ParamArmL=0.9, ParamArmR=-0.2)),
    (4.9, dict(ParamBodyAngleZ=0, ParamAngleZ=0, ParamArmL=0, ParamArmR=0, ParamMouthOpenY=0.3, ParamEyeLOpen=1, ParamEyeROpen=1,
               ParamEyeLSmile=0.3, ParamEyeRSmile=0.3, ParamCheek=0.5)),
    # 對鏡頭說話、點頭（嘴型另外由 TALK 疊上）
    (5.6, dict(ParamAngleY=-6, ParamBrowLY=0.3, ParamBrowRY=0.3)),
    (6.0, dict(ParamAngleY=3)),
    (6.4, dict(ParamAngleY=-5, ParamAngleX=6, ParamBodyAngleX=3)),
    (6.9, dict(ParamAngleY=2, ParamAngleX=0, ParamBodyAngleX=0, ParamMouthOpenY=0, ParamEyeLSmile=0, ParamEyeRSmile=0)),
    # 俏皮眨眼、歪頭、嘴角歪笑
    (7.3, dict(ParamEyeROpen=0, ParamEyeRSmile=1, ParamAngleZ=-14, ParamBodyAngleZ=-5, ParamAngleX=8, ParamMouthX=0.5, ParamMouthForm=1,
               ParamBrowLY=0.5, ParamBrowRY=-0.3, ParamArmR=0.5)),
    (8.1, dict(ParamAngleZ=-12)),
    # 鼓腮、眼睛往旁邊飄
    (8.5, dict(ParamEyeROpen=1, ParamEyeRSmile=0, ParamAngleZ=4, ParamBodyAngleZ=2, ParamAngleX=-6, ParamMouthX=0, ParamMouthForm=0,
               ParamCheekPuff=1, ParamMouthPucker=0.7, ParamCheek=0.9, ParamEyeBallX=0.7, ParamEyeBallY=0.3, ParamBrowLY=-0.4, ParamBrowRY=-0.4, ParamArmR=0)),
    (9.2, dict(ParamEyeBallX=0.6)),
    # 收尾：歪頭微笑看鏡頭
    (9.7, dict(ParamCheekPuff=0, ParamMouthPucker=0, ParamMouthForm=0.8, ParamEyeBallX=0, ParamEyeBallY=0, ParamAngleZ=10, ParamAngleX=3,
               ParamBodyAngleZ=4, ParamBrowLY=0.2, ParamBrowRY=0.2, ParamEyeLSmile=0.4, ParamEyeRSmile=0.4, ParamCheek=0.6)),
    (11.0, dict(ParamAngleZ=9)),
]
BLINKS = [1.45, 6.75, 10.3]          # 眨眼時間點
TALK = (5.0, 6.8)                     # 說話區間


def build():
    tl, cur = [], {}
    for t, kv in KEYS:
        cur = {**cur, **kv}
        tl.append([t, dict(cur)])
    return tl


JS = """async ([tl, blinks, talk, dur]) => {
  const cv=[...document.querySelectorAll('canvas')].sort((a,b)=>b.width*b.height-a.width*a.height)[0];
  const P = {...tl[0][1]};
  window.__studioDemo.setMockTracking({enabled:true, params:P});
  await new Promise(r=>setTimeout(r,600));
  const ss = x => x<=0?0:x>=1?1:x*x*(3-2*x);
  const sample = (t) => {
    let i=0; while(i<tl.length-1 && tl[i+1][0]<=t) i++;
    const a=tl[i], b=tl[Math.min(i+1,tl.length-1)];
    const k = b[0]>a[0] ? ss((t-a[0])/(b[0]-a[0])) : 0;
    const o={}; for (const key in a[1]) o[key]=a[1][key]+((b[1][key]??a[1][key])-a[1][key])*k; return o;
  };
  const st=cv.captureStream(30); const rec=new MediaRecorder(st,{mimeType:'video/webm;codecs=vp9', videoBitsPerSecond:20e6});
  const ch=[]; rec.ondataavailable=e=>ch.push(e.data); const done=new Promise(res=>rec.onstop=res);
  const t0=performance.now(); rec.start();
  await new Promise(res => { const step = () => {
    const t=(performance.now()-t0)/1000;
    const o=sample(t);
    // 呼吸
    o.ParamBreath = 0.5+0.5*Math.sin(t*2.4);
    // 說話：開合＋換嘴型
    if (t>talk[0] && t<talk[1]) {
      const g = Math.min(1,(t-talk[0])/0.2, (talk[1]-t)/0.2);
      const syl = Math.abs(Math.sin(t*9.5));
      o.ParamMouthOpenY = Math.max(o.ParamMouthOpenY, (0.15+0.55*syl)*g);
      o.ParamMouthFunnel = Math.max(0, Math.sin(t*3.1))*0.5*g;
      o.ParamMouthForm = o.ParamMouthForm*(1-g) + (0.3+0.5*Math.sin(t*2.3))*g;
    }
    // 眨眼（0.14 秒閉、0.1 秒開）
    for (const b of blinks) { const d=t-b; if (d>-0.07 && d<0.17) { const c = d<0.07 ? 1-Math.abs(d)/0.07 : 1-(d-0.07)/0.1; const f=1-Math.max(0,Math.min(1,c));
      o.ParamEyeLOpen*=f; o.ParamEyeROpen*=f; } }
    Object.assign(P, o);
    if (t<dur) requestAnimationFrame(step); else res();
  }; step(); });
  rec.stop(); await done;
  const buf=new Uint8Array(await new Blob(ch).arrayBuffer());
  let s=''; for (let i=0;i<buf.length;i+=0x8000) s+=String.fromCharCode.apply(null, buf.subarray(i,i+0x8000));
  return btoa(s);
}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=False,
                          args=["--ozone-platform=x11", f"--window-size={W},{H + 90}", "--ignore-gpu-blocklist",
                                "--disable-features=Translate,TranslateUI"])
    pg = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1).new_page()
    pg.goto("http://127.0.0.1:8795/")
    pg.wait_for_timeout(2500)
    data = pg.evaluate(JS, [build(), BLINKS, list(TALK), DUR])
    open(OUT, "wb").write(base64.b64decode(data))
    print("ok", OUT)
    b.close()
