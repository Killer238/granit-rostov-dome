# -*- coding: utf-8 -*-
"""QA сценарий: поднимает локальный сервер, гоняет headless Edge через CDP,
делает скриншоты и проверяет интерактив.  Использование: python tools/qa.py <out_dir> [desktop|mobile]"""
import functools
import http.server
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from cdp import Browser  # noqa: E402

PORT = 8768
BASE = f"http://127.0.0.1:{PORT}/"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server():
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def scroll_to(b, selector, offset=90, wait=1.2):
    y = b.js(
        "(() => { const el = document.querySelector(%s); if (!el) return -1; const y = el.getBoundingClientRect().top + window.scrollY - %d; window.scrollTo({top: y, behavior: 'instant'}); return Math.round(y); })()"
        % (json.dumps(selector), offset)
    )
    b.wait(wait)
    return y


def key(b, key_name, code, vk):
    for t in ("keyDown", "keyUp"):
        b.send("Input.dispatchKeyEvent", {"type": t, "key": key_name, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk})


def run(mode, out):
    os.makedirs(out, exist_ok=True)
    srv = start_server()
    results = []
    log = []

    def check(name, cond, extra=""):
        results.append((name, bool(cond), extra))

    if mode == "desktop":
        b = Browser(width=1440, height=900, mobile=False, dsf=1)
        b.goto(BASE, wait=2.0)
        b.screenshot(os.path.join(out, "d_hero.png"))
        check("hero h1", "Памятники из гранита" in b.js("document.querySelector('h1').textContent"))
        check("no horizontal overflow", b.js("document.documentElement.scrollWidth <= window.innerWidth"), b.js("document.documentElement.scrollWidth + ' vs ' + window.innerWidth"))

        # WORKS
        scroll_to(b, "#works", offset=60, wait=1.4)
        b.screenshot(os.path.join(out, "d_works.png"))
        scroll_to(b, "#works-grid", offset=90, wait=0.6)
        b.screenshot(os.path.join(out, "d_works_grid.png"))
        total = b.js("document.querySelectorAll('.work:not(.is-hidden)').length")
        check("8 works initially", total == 8, str(total))
        for f in ("single", "double", "engraving"):
            b.js("document.querySelector('.filter[data-filter=\"%s\"]').click()" % f)
            b.wait(0.6)
            vis = b.js("[...document.querySelectorAll('.work:not(.is-hidden) .work__title')].map(e => e.textContent)")
            check("filter %s -> 4" % f, len(vis) == 4, " | ".join(vis))
            if f == "engraving":
                b.screenshot(os.path.join(out, "d_works_filter_engraving.png"))
        b.js("document.querySelector('.filter[data-filter=\"all\"]').click()")
        b.wait(0.5)
        check("filter all -> 8", b.js("document.querySelectorAll('.work:not(.is-hidden)').length") == 8)

        # LIGHTBOX
        scroll_to(b, "#works-grid", offset=90, wait=0.4)
        b.js("(() => { const btn = document.querySelector('.work:not(.is-hidden) .work__btn'); btn.focus(); btn.click(); })()")
        b.wait(0.7)
        check("lightbox opens", b.js("document.getElementById('lightbox').open") is True)
        check("lightbox count 1/8", b.js("document.getElementById('lightbox-count').textContent") == "1 / 8", b.js("document.getElementById('lightbox-count').textContent"))
        b.screenshot(os.path.join(out, "d_lightbox.png"))
        b.js("document.querySelector('[data-lb-next]').click()")
        b.wait(0.4)
        check("lightbox next -> 2/8", b.js("document.getElementById('lightbox-count').textContent") == "2 / 8", b.js("document.getElementById('lightbox-count').textContent"))
        key(b, "ArrowRight", "ArrowRight", 39)
        b.wait(0.3)
        check("lightbox keyboard next -> 3/8", b.js("document.getElementById('lightbox-count').textContent") == "3 / 8", b.js("document.getElementById('lightbox-count').textContent"))
        b.js("document.querySelector('[data-lb-close]').click()")
        b.wait(0.5)
        check("lightbox closes", b.js("document.getElementById('lightbox').open") is False)
        check("body scroll unlocked", "has-dialog" not in (b.js("document.body.className") or ""))
        check("focus back on card", b.js("document.activeElement && document.activeElement.classList.contains('work__btn')") is True, b.js("document.activeElement && document.activeElement.className"))

        # PRICES
        scroll_to(b, "#prices", offset=70, wait=1.4)
        b.screenshot(os.path.join(out, "d_prices.png"))
        scroll_to(b, ".prices__foot", offset=420, wait=0.6)
        b.screenshot(os.path.join(out, "d_prices_foot.png"))

        # STEPS
        scroll_to(b, "#steps", offset=70, wait=1.4)
        b.screenshot(os.path.join(out, "d_steps.png"))

        # CONTACTS
        scroll_to(b, "#contacts", offset=70, wait=1.4)
        b.screenshot(os.path.join(out, "d_contacts.png"))
        scroll_to(b, "#zayavka", offset=90, wait=1.0)
        b.screenshot(os.path.join(out, "d_form.png"))

        # FORM: invalid submit
        b.js("document.getElementById('submit-btn').click()")
        b.wait(0.5)
        check("validation: name error shown", b.js("!document.getElementById('name-error').hidden"))
        check("validation: phone error shown", b.js("!document.getElementById('phone-error').hidden"))
        check("validation: consent error shown", b.js("!document.getElementById('consent-error').hidden"))
        check("validation: focus on first invalid", b.js("document.activeElement.id") == "name", b.js("document.activeElement.id"))
        b.screenshot(os.path.join(out, "d_form_errors.png"))

        # FORM: phone mask
        b.js("(() => { const p = document.getElementById('phone'); p.focus(); p.value = '9991234567'; p.dispatchEvent(new Event('input', {bubbles: true})); })()")
        b.wait(0.3)
        check("phone mask", b.js("document.getElementById('phone').value") == "+7 (999) 123-45-67", b.js("document.getElementById('phone').value"))
        b.js("(() => { const p = document.getElementById('phone'); p.value = '8 928 111 22 33'; p.dispatchEvent(new Event('input', {bubbles: true})); })()")
        b.wait(0.2)
        check("phone mask from 8...", b.js("document.getElementById('phone').value") == "+7 (928) 111-22-33", b.js("document.getElementById('phone').value"))

        # FORM: files
        b.js(
            """(() => {
                const dt = new DataTransfer();
                const f1 = new File([new Uint8Array(2048)], 'uchastok.jpg', {type: 'image/jpeg'});
                const f2 = new File([new Uint8Array(1024)], 'example.png', {type: 'image/png'});
                const f3 = new File([new Uint8Array(1024)], 'virus.exe', {type: 'application/x-msdownload'});
                dt.items.add(f1); dt.items.add(f2); dt.items.add(f3);
                const inp = document.getElementById('files');
                inp.files = dt.files;
                inp.dispatchEvent(new Event('change', {bubbles: true}));
            })()"""
        )
        b.wait(0.4)
        check("files: 2 accepted, bad type rejected", b.js("document.querySelectorAll('#files-list li').length") == 2 and b.js("!document.getElementById('files-error').hidden"), b.js("document.getElementById('files-error').textContent"))

        # FORM: valid submit
        b.js("(() => { const n = document.getElementById('name'); n.value = 'иван'; n.dispatchEvent(new Event('input', {bubbles: true})); document.getElementById('package').value = 'Оптимальный'; document.getElementById('comment').value = 'Кладбище в Батайске, нужен совет по форме'; document.getElementById('consent').click(); })()")
        b.wait(0.3)
        b.screenshot(os.path.join(out, "d_form_filled.png"))
        b.js("document.getElementById('submit-btn').click()")
        b.wait(1.6)
        check("success visible", b.js("!document.getElementById('form-success').hidden && document.getElementById('lead-form').hidden"))
        stext = b.js("document.getElementById('success-text').textContent")
        check("success text personalised", "Иван" in stext, stext)
        b.screenshot(os.path.join(out, "d_form_success.png"))
        b.js("document.getElementById('form-reset').click()")
        b.wait(0.4)
        check("reset returns form", b.js("!document.getElementById('lead-form').hidden && document.getElementById('form-success').hidden"))
        check("form cleared after success", b.js("document.getElementById('name').value === '' && document.getElementById('consent').checked === false && document.querySelectorAll('#files-list li').length === 0"))

        # FOOTER
        b.js("window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
        b.wait(0.9)
        b.screenshot(os.path.join(out, "d_footer.png"))
        check("year current", b.js("document.getElementById('year').textContent") == str(time.localtime().tm_year), b.js("document.getElementById('year').textContent"))

        # FULL PAGE
        b.js("window.scrollTo({top: 0, behavior: 'instant'})")
        b.wait(1.0)
        b.screenshot(os.path.join(out, "d_full.png"), full=True)
        # reset reveal animations state for full capture: all should be revealed after scroll-through
        check("all reveal elements revealed", b.js("document.querySelectorAll('[data-reveal]:not(.is-revealed)').length") == 0, str(b.js("document.querySelectorAll('[data-reveal]:not(.is-revealed)').length")))

        log += b.console_problems()
        b.close()

    elif mode == "mobile":
        b = Browser(width=390, height=844, mobile=True, dsf=2)
        b.goto(BASE, wait=2.0)
        b.screenshot(os.path.join(out, "m_hero.png"))
        check("mobile: no horizontal overflow", b.js("document.documentElement.scrollWidth <= window.innerWidth"), b.js("document.documentElement.scrollWidth + ' vs ' + window.innerWidth"))
        scroll_to(b, ".hero__facts", offset=200, wait=0.8)
        b.screenshot(os.path.join(out, "m_hero_facts.png"))
        # mobile CTA
        scroll_to(b, "#works", offset=40, wait=1.2)
        check("mobile CTA visible after hero", b.js("document.getElementById('mobile-cta').classList.contains('is-visible')") is True, b.js("document.getElementById('mobile-cta').className"))
        b.screenshot(os.path.join(out, "m_works.png"))
        scroll_to(b, "#works-grid", offset=90, wait=0.6)
        b.screenshot(os.path.join(out, "m_works_grid.png"))
        # lightbox mobile
        b.js("(() => { const btn = document.querySelector('.work:not(.is-hidden) .work__btn'); btn.focus(); btn.click(); })()")
        b.wait(0.8)
        b.screenshot(os.path.join(out, "m_lightbox.png"))
        check("mobile lightbox open", b.js("document.getElementById('lightbox').open") is True)
        b.js("document.querySelector('[data-lb-close]').click()")
        b.wait(0.4)
        # menu
        b.js("window.scrollTo({top: 0, behavior: 'instant'})")
        b.wait(0.7)
        b.js("document.querySelector('.nav-toggle').click()")
        b.wait(0.6)
        check("menu opens", b.js("!document.getElementById('mobile-menu').hidden && document.querySelector('.nav-toggle').getAttribute('aria-expanded') === 'true'"))
        b.screenshot(os.path.join(out, "m_menu.png"))
        b.js("document.querySelector('#mobile-menu a[href=\"#prices\"]').click()")
        b.wait(1.3)
        check("menu closes on link", b.js("document.getElementById('mobile-menu').hidden") is True)
        check("mobile menu body unlocked", "menu-open" not in (b.js("document.body.className") or ""))
        b.screenshot(os.path.join(out, "m_prices.png"))
        scroll_to(b, ".plan--featured", offset=90, wait=0.8)
        b.screenshot(os.path.join(out, "m_prices_featured.png"))
        scroll_to(b, ".plan:nth-child(3)", offset=90, wait=0.6)
        b.screenshot(os.path.join(out, "m_prices_premium.png"))
        scroll_to(b, "#steps", offset=60, wait=1.2)
        b.screenshot(os.path.join(out, "m_steps.png"))
        scroll_to(b, "#contacts", offset=60, wait=1.2)
        b.screenshot(os.path.join(out, "m_contacts.png"))
        scroll_to(b, "#zayavka", offset=70, wait=1.2)
        check("mobile CTA hidden on form", b.js("document.getElementById('mobile-cta').classList.contains('is-visible')") is False, b.js("document.getElementById('mobile-cta').className"))
        b.screenshot(os.path.join(out, "m_form.png"))
        scroll_to(b, ".upload", offset=380, wait=0.6)
        b.screenshot(os.path.join(out, "m_form_upload.png"))
        b.js("window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
        b.wait(0.9)
        b.screenshot(os.path.join(out, "m_footer.png"))
        log += b.console_problems()
        b.close()

    srv.shutdown()
    print("=== CHECKS ===")
    for name, ok, extra in results:
        print(("PASS " if ok else "FAIL ") + name + (("  -> " + str(extra)) if extra else ""))
    print("=== CONSOLE/LOG PROBLEMS ===")
    for line in log:
        print(" -", line[:400])
    print("TOTAL", sum(1 for _, ok, _ in results if ok), "/", len(results))


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("TEMP", "."), "granit_qa")
    mode = sys.argv[2] if len(sys.argv) > 2 else "desktop"
    run(mode, out_dir)
