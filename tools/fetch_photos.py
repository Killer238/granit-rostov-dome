# -*- coding: utf-8 -*-
"""Фотографии для лендинга: скачивает выбранные снимки с Wikimedia Commons,
кадрирует под 4:5 и сохраняет оптимизированные WebP.

Использование:  python tools/fetch_photos.py
Нужны: Python 3.10+, requests, Pillow; доступ к commons.wikimedia.org и upload.wikimedia.org.

Все снимки — реальные фотографии памятников из гранита, опубликованные
авторами под CC BY-SA 4.0 или CC0. Точные авторы, ссылки и лицензии —
в SOURCES ниже, на странице credits.html и в README.md.
При замене на собственные фото мастерской этот скрипт больше не нужен.
"""
import io
import os
import sys
import time

import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "granit-rostov-build/1.0 (https://github.com/Killer238/granit-rostov-dome)"}

# box — доли исходного кадра (x0, y0, x1, y1); size — итоговый размер WebP (4:5)
SOURCES = [
    {
        "out": "assets/images/hero.webp", "size": (1000, 1250),
        "title": "File:Vertikalny-pamyatnik-iz-granita-s-gravirovkoy.jpg",
        "box": (0.0, 0.03, 1.0, 0.902),
        "note": "Вертикальная стела из чёрного полированного гранита с резным крестом и надписью",
    },
    {
        "out": "assets/images/works/work-01.webp", "size": (960, 1200),
        "title": "File:Grave of Boris Skobeltsyn.jpg",
        "box": (0.0, 0.04, 1.0, 0.708),
        "note": "Одинарный памятник из чёрного гранита с резным крестом, плитой и цветником",
    },
    {
        "out": "assets/images/works/work-02.webp", "size": (960, 1200),
        "title": "File:Памятник Гарольду Кузнецову на Новом Донском кладбище Москвы.jpg",
        "box": (0.0, 0.05, 0.80, 0.80),
        "note": "Одинарный памятник из серого гранита с гравированным портретом",
    },
    {
        "out": "assets/images/works/work-03.webp", "size": (960, 1200),
        "title": "File:Tomb of Bogolepov.jpg",
        "box": (0.0, 0.0, 1.0, 0.9375),
        "note": "Двойной памятник из чёрного гранита: две надписи на общей стеле, розы у основания",
    },
    {
        "out": "assets/images/works/work-04.webp", "size": (960, 1200),
        "title": "File:Tomb of Braghinets.jpg",
        "box": (0.0, 0.04, 1.0, 0.9775),
        "note": "Двойной памятник из серого гранита с двумя овальными гравированными портретами",
    },
    {
        "out": "assets/images/works/work-05.webp", "size": (960, 1200),
        "title": "File:Tomb of Ghorodinsky.jpg",
        "box": (0.22, 0.108, 0.68, 0.768),
        "note": "Одинарный памятник из светлого гранита с колотой гранью и гравировкой портрета",
    },
    {
        "out": "assets/images/works/work-06.webp", "size": (960, 1200),
        "title": "File:Mironovs' grave 2019.jpg",
        "box": (0.0, 0.09, 1.0, 0.987),
        "note": "Семейный памятник из серого гранита: арочная стела с двумя гравированными портретами и цветами",
    },
    {
        "out": "assets/images/works/work-07.webp", "size": (960, 1200),
        "title": "File:Grave of Vasily Bocharov.jpg",
        "box": (0.0, 0.04, 1.0, 0.9775),
        "note": "Одинарный памятник из тёмного гранита с овальным портретом и цветником",
    },
    {
        "out": "assets/images/works/work-08.webp", "size": (960, 1200),
        "title": "File:Tomb of E. Makarov.jpg",
        "box": (0.24, 0.305, 0.83, 0.858),
        "note": "Двойной памятник из красного гранита с двумя овальными портретами",
    },
]


def strip_html(s):
    import html
    import re
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def fetch(src):
    s = requests.Session()
    s.headers.update(UA)
    params = {
        "action": "query", "format": "json", "titles": src["title"],
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1800,
    }
    data = s.get(API, params=params, timeout=40).json()
    page = next(iter(data["query"]["pages"].values()))
    if "imageinfo" not in page:
        raise RuntimeError("not found on Commons: " + src["title"])
    ii = page["imageinfo"][0]
    em = ii["extmetadata"]
    lic = strip_html(em.get("LicenseShortName", {}).get("value"))
    if lic not in ("CC BY-SA 4.0", "CC BY-SA 3.0", "CC0"):
        print("  ! неожиданная лицензия:", lic)
    raw = None
    for attempt in range(4):
        try:
            r = s.get(ii["thumburl"], timeout=120)
            if r.status_code == 200:
                raw = r.content
                break
        except Exception as exc:  # noqa: BLE001
            print("  retry:", exc)
        time.sleep(2 + attempt * 2)
    if raw is None:
        raise RuntimeError("download failed: " + src["title"])
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = src["box"]
    crop = im.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    tw, th = src["size"]
    # центр-кадрирование до точных 4:5 без искажений
    cw, ch = crop.size
    target = tw / th
    if cw / ch > target:
        nw = round(ch * target)
        left = (cw - nw) // 2
        crop = crop.crop((left, 0, left + nw, ch))
    elif cw / ch < target:
        nh = round(cw / target)
        top = (ch - nh) // 2
        crop = crop.crop((0, top, cw, top + nh))
    out = crop.resize((tw, th), Image.LANCZOS)
    path = os.path.join(ROOT, src["out"].replace("/", os.sep))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, "WEBP", quality=80, method=6)
    print(
        f'{src["out"]:38} {tw}x{th} {os.path.getsize(path) // 1024:4} KB | {lic} | '
        f'{strip_html(em.get("Artist", {}).get("value"))[:40]}'
    )
    time.sleep(0.8)


def main():
    for src in SOURCES:
        fetch(src)
    print("Готово. Не забудьте сверить подписи и alt-тексты в index.html.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
