import os
from urllib.parse import quote, urlparse

from flask import Flask, Response, jsonify, request
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

app = Flask(__name__)

playwright = sync_playwright().start()
browser = playwright.chromium.launch(
    headless=True,
    args=["--no-sandbox", "--disable-dev-shm-usage"]
)
context = browser.new_context(
    viewport={"width": 1280, "height": 800},
    device_scale_factor=1,
    ignore_https_errors=True
)
page = context.new_page()
page.set_default_timeout(12000)


def normalize_address(value):
    value = (value or "").strip()
    if not value:
        return "https://www.google.com"
    if " " in value or "." not in value:
        return "https://www.google.com/search?q=" + quote(value)
    if not urlparse(value).scheme:
        return "https://" + value
    return value


def page_info():
    try:
        return {"url": page.url, "title": page.title()}
    except Exception:
        return {"url": "", "title": "PyBrowser"}


@app.get("/")
def home():
    return PAGE


@app.get("/state")
def state():
    return jsonify(page_info())


@app.post("/navigate")
def navigate():
    address = normalize_address(request.json.get("address", ""))
    try:
        page.goto(address, wait_until="domcontentloaded", timeout=30000)
        return jsonify({"ok": True, **page_info()})
    except PlaywrightTimeoutError:
        return jsonify({"ok": True, "warning": "صفحه دیر بارگذاری شد", **page_info()})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc), **page_info()}), 400


@app.post("/action/<name>")
def action(name):
    try:
        if name == "back":
            page.go_back(wait_until="domcontentloaded", timeout=15000)
        elif name == "forward":
            page.go_forward(wait_until="domcontentloaded", timeout=15000)
        elif name == "reload":
            page.reload(wait_until="domcontentloaded", timeout=20000)
        elif name == "home":
            page.goto("https://www.google.com", wait_until="domcontentloaded")
        elif name == "scroll-down":
            page.mouse.wheel(0, 650)
        elif name == "scroll-up":
            page.mouse.wheel(0, -650)
        else:
            return jsonify({"ok": False, "error": "عملیات ناشناخته"}), 404
        return jsonify({"ok": True, **page_info()})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc), **page_info()}), 400


@app.post("/click")
def click():
    data = request.json or {}
    try:
        page.mouse.click(float(data.get("x", 0)), float(data.get("y", 0)))
        return jsonify({"ok": True, **page_info()})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.post("/type")
def type_text():
    value = (request.json or {}).get("text", "")
    try:
        page.keyboard.type(value, delay=15)
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/screen")
def screen():
    try:
        image = page.screenshot(type="jpeg", quality=78)
        return Response(image, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


PAGE = r"""
<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PyBrowser</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f2fb;color:#241b35;font-family:Arial,sans-serif}
header{background:#fff;padding:12px;box-shadow:0 2px 12px #241b3514;position:sticky;top:0;z-index:2}
.brand{font-size:20px;font-weight:800;color:#7041c8;margin:0 0 10px}
.bar{display:flex;gap:7px}.bar input{flex:1;min-width:0;border:1px solid #d8c9f2;border-radius:10px;padding:12px;font-size:15px;direction:ltr}
button{border:0;border-radius:9px;background:#7041c8;color:white;padding:10px 13px;font-size:15px;cursor:pointer}
button.secondary{background:#eee8f8;color:#452b70}.tools{display:flex;gap:7px;margin-top:9px;flex-wrap:wrap}
main{padding:12px;max-width:1400px;margin:auto}
.screen-wrap{background:#fff;border:1px solid #e2d9ef;border-radius:12px;overflow:hidden;box-shadow:0 4px 18px #241b3510}
#screen{display:block;width:100%;height:auto;cursor:crosshair}
#status{font-size:12px;color:#756b83;padding:9px;direction:ltr;overflow-wrap:anywhere}
.typebar{display:flex;gap:7px;margin-top:10px}.typebar input{flex:1;min-width:0;border:1px solid #d8c9f2;border-radius:9px;padding:11px}
.hint{font-size:12px;color:#766d82;line-height:1.8}
</style>
</head>
<body>
<header>
 <div class="brand">PyBrowser</div>
 <div class="bar">
  <button class="secondary" onclick="act('back')">❯</button>
  <button class="secondary" onclick="act('forward')">❮</button>
  <button class="secondary" onclick="act('reload')">⟳</button>
  <button class="secondary" onclick="act('home')">⌂</button>
  <input id="address" placeholder="آدرس سایت یا عبارت جستجو..." value="https://www.google.com">
  <button onclick="go()">برو</button>
 </div>
 <div class="tools">
  <button class="secondary" onclick="act('scroll-up')">بالا ▲</button>
  <button class="secondary" onclick="act('scroll-down')">پایین ▼</button>
 </div>
</header>
<main>
 <div class="screen-wrap"><img id="screen" src="/screen" alt="نمای صفحه مرورگر"></div>
 <div id="status">در حال آماده‌سازی Chromium...</div>
 <div class="typebar">
  <input id="text" placeholder="متن برای نوشتن در صفحه انتخاب‌شده">
  <button onclick="typeText()">نوشتن</button>
 </div>
 <p class="hint">برای کلیک روی سایت، روی تصویر صفحه بزن. برای تایپ، ابتدا کادر موردنظر سایت را لمس کن، سپس متن را در کادر پایین وارد کن و «نوشتن» را بزن. این مرورگر با Chromium اجرا می‌شود.</p>
</main>
<script>
const img=document.getElementById('screen'), statusBox=document.getElementById('status');
async function refresh(){
 img.src='/screen?t='+Date.now();
 try{
  const s=await (await fetch('/state')).json();
  document.getElementById('address').value=s.url||'';
  statusBox.textContent=(s.title||'PyBrowser')+' — '+(s.url||'');
 }catch(e){statusBox.textContent='ارتباط با مرورگر برقرار نشد'}
}
async function post(url,data={}){
 statusBox.textContent='در حال اجرا...';
 try{
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const d=await r.json();
  if(d.error) statusBox.textContent=d.error;
  await refresh();
 }catch(e){statusBox.textContent='خطا در ارتباط'}
}
function go(){post('/navigate',{address:document.getElementById('address').value})}
function act(name){post('/action/'+name)}
function typeText(){
 const el=document.getElementById('text');
 post('/type',{text:el.value});el.value='';
}
document.getElementById('address').addEventListener('keydown',e=>{if(e.key==='Enter')go()});
document.getElementById('text').addEventListener('keydown',e=>{if(e.key==='Enter')typeText()});
img.addEventListener('click',e=>{
 const r=img.getBoundingClientRect();
 post('/click',{x:(e.clientX-r.left)*1280/r.width,y:(e.clientY-r.top)*800/r.height});
});
setInterval(()=>{img.src='/screen?t='+Date.now()},2500);
refresh();
</script>
</body></html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "7860")), threaded=True)
