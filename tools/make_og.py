# -*- coding: utf-8 -*-
"""Собирает обложку для Open Graph / Twitter (1200x630) из HTML-шаблона:
рендерит её в headless Edge через CDP и сохраняет assets/images/og-cover.jpg.
Использование: python tools/make_og.py"""
import functools
import http.server
import io
import os
import sys
import threading
import time

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from cdp import Browser  # noqa: E402

PORT = 8769
TMP_HTML = os.path.join(ROOT, "tools", "_og.html")
OUT_JPG = os.path.join(ROOT, "assets", "images", "og-cover.jpg")
OUT_PNG = os.path.join(os.environ.get("TEMP", "."), "granit_og.png")

COVER_HTML = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>OG cover</title>
<style>
  @font-face { font-family: "Inter"; font-style: normal; font-weight: 100 900; font-display: block;
    src: url("../assets/fonts/inter-cyrillic.woff2") format("woff2");
    unicode-range: U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
  @font-face { font-family: "Inter"; font-style: normal; font-weight: 100 900; font-display: block;
    src: url("../assets/fonts/inter-latin.woff2") format("woff2");
    unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 1200px; height: 630px; overflow: hidden; }
  body { font-family: "Inter", "Segoe UI", Arial, sans-serif; background: #F7F7F5; color: #2E2E2E;
    -webkit-font-smoothing: antialiased; }
  .cover { position: relative; width: 1200px; height: 630px; display: grid;
    grid-template-columns: 1fr 440px; gap: 0 56px; padding: 52px 56px 52px 64px; align-items: center; }
  .cover::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 8px; background: #A6895B; }
  .brand { display: flex; align-items: center; gap: 14px; margin-bottom: 44px; }
  .brand img { width: 52px; height: 52px; border-radius: 12px; }
  .brand b { display: block; font-size: 22px; font-weight: 700; letter-spacing: -0.02em; line-height: 1.1; }
  .brand span { display: block; margin-top: 4px; font-size: 11.5px; font-weight: 600; letter-spacing: 0.14em;
    text-transform: uppercase; color: #7A756C; }
  h1 { font-size: 50px; line-height: 1.08; font-weight: 700; letter-spacing: -0.035em; max-width: 620px; }
  h1 em { font-style: normal; color: #A6895B; white-space: nowrap; }
  .lead { margin-top: 22px; font-size: 19px; line-height: 1.45; color: #5C5953; max-width: 540px; }
  .facts { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 34px; }
  .fact { display: inline-flex; align-items: center; gap: 8px; padding: 10px 16px; border-radius: 999px;
    background: #EFEDE8; font-size: 15px; font-weight: 600; color: #2E2E2E; white-space: nowrap; }
  .fact i { width: 6px; height: 6px; border-radius: 50%; background: #A6895B; }
  .photo { position: relative; width: 440px; height: 526px; border-radius: 26px; overflow: hidden;
    box-shadow: 0 30px 60px -30px rgba(46, 46, 46, 0.45); background: #DDE0D6; }
  .photo img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .badge { position: absolute; left: 44px; bottom: 46px; display: flex; align-items: center; gap: 12px;
    padding: 12px 18px 12px 12px; border-radius: 16px; background: rgba(255, 255, 255, 0.94);
    box-shadow: 0 14px 30px -14px rgba(46, 46, 46, 0.35); }
  .badge i { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px;
    background: #F1EBDF; }
  .badge b { display: block; font-size: 14.5px; font-weight: 700; line-height: 1.2; }
  .badge span { display: block; font-size: 12.5px; color: #6B6760; margin-top: 2px; }
  .url { position: absolute; right: 56px; bottom: 26px; font-size: 13px; font-weight: 600;
    letter-spacing: 0.06em; color: #8A857C; }
</style>
</head>
<body>
  <div class="cover">
    <div class="copy">
      <div class="brand">
        <img src="../assets/favicon.svg" alt="">
        <div><b>Гранит-Ростов</b><span>Памятники из гранита</span></div>
      </div>
      <h1>Памятники из гранита<br>в <em>Ростове-на-Дону</em></h1>
      <p class="lead">Изготовление и установка под ключ. Работаем на всех кладбищах города и области.</p>
      <div class="facts">
        <span class="fact"><i></i>Гарантия 25 лет</span>
        <span class="fact"><i></i>Срок от 14 дней</span>
        <span class="fact"><i></i>Фиксированная цена в договоре</span>
      </div>
    </div>
    <div class="photo">
      <img src="../assets/images/hero.webp" width="1000" height="1250" alt="">
      <div class="badge">
        <i>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#A6895B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.6-3 8.6-7 10-4-1.4-7-5.4-7-10V6l7-3z"/><path d="M9 12l2 2 4-4"/></svg>
        </i>
        <div><b>Фиксированная цена</b><span>Смета не изменится после замера</span></div>
      </div>
    </div>
    <div class="url">killer238.github.io/granit-rostov-dome</div>
  </div>
</body>
</html>
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def main():
    with open(TMP_HTML, "w", encoding="utf-8") as f:
        f.write(COVER_HTML)
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        b = Browser(port=9344, width=1200, height=630, mobile=False, dsf=1)
        try:
            b.goto(f"http://127.0.0.1:{PORT}/tools/_og.html", wait=2.2)
            b.js("document.fonts.ready.then(() => true)", await_promise=True)
            b.wait(0.5)
            b.screenshot(OUT_PNG)
        finally:
            b.close()
    finally:
        srv.shutdown()
        try:
            os.remove(TMP_HTML)
        except OSError:
            pass
    img = Image.open(OUT_PNG).convert("RGB")
    if img.size != (1200, 630):
        img = img.resize((1200, 630), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT_JPG), exist_ok=True)
    img.save(OUT_JPG, "JPEG", quality=90, optimize=True, progressive=True)
    try:
        os.remove(OUT_PNG)
    except OSError:
        pass
    print("OK", OUT_JPG, os.path.getsize(OUT_JPG), "bytes")


if __name__ == "__main__":
    main()
