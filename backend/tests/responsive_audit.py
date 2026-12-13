"""Auditoría responsive de Consultoría (vista cliente). Uso: python responsive_audit.py [anchos]"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
EMAIL, PWD = "cliente.prueba@ejemplo.com", "Cliente2026!"
PAID, UNPAID = os.environ.get("CASE_ID", "6afb9a5604adc342b31291a0"), "6afb9a5604adc342b31291a1"
VIEWPORTS = [(320, 568), (360, 740), (390, 844), (430, 932), (600, 960), (768, 1024), (1024, 768), (1280, 720), (1440, 900), (1920, 1080), (844, 390)]
THEME = os.environ.get("THEME", "dark")
OUT = f"/tmp/audit_{THEME}"
TOOLS = ["uploads-btn", "whatsapp-btn", "calculators-btn", "timeline-btn", "checklist-btn", "facts-btn", "ledger-btn", "bundle-btn", "share-btn"]

CHECK = """
() => {
  const vw = window.innerWidth, vh = window.innerHeight, out = [];
  const de = document.documentElement;
  if (de.scrollWidth > vw + 1) out.push(`PAGE-OVERFLOW scrollWidth=${de.scrollWidth} vw=${vw}`);
  const desc = (el) => `${el.tagName.toLowerCase()}${el.dataset.testid ? '[' + el.dataset.testid + ']' : ''}.${(el.className && el.className.toString ? el.className.toString() : '').slice(0, 70)} "${(el.innerText || '').trim().slice(0, 40).replace(/\\n/g, ' ')}"`;
  const clipped = (el) => {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (/(auto|scroll|hidden|clip)/.test(s.overflowX)) {
        const r = p.getBoundingClientRect();
        if (r.right <= vw + 1 && r.left >= -1) return true;
      }
    }
    return false;
  };
  const seen = new Set();
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0') continue;
    if ((r.right > vw + 1 || r.left < -1) && !clipped(el)) {
      if (el.closest('[data-sonner-toaster]') || el.closest('#emergent-badge') || el.closest('[data-testid=chat-launcher-btn]')) continue;
      let dup = false;
      for (let p = el.parentElement; p; p = p.parentElement) if (seen.has(p)) { dup = true; break; }
      seen.add(el);
      if (!dup) out.push(`OFFSCREEN-X l=${Math.round(r.left)} r=${Math.round(r.right)} ${desc(el)}`);
    }
  }
  for (const d of document.querySelectorAll('[role=dialog],[role=menu],[role=listbox]')) {
    const r = d.getBoundingClientRect();
    if (r.top < -1 || r.bottom > vh + 1) out.push(`POPUP-OFFSCREEN-Y top=${Math.round(r.top)} bottom=${Math.round(r.bottom)} vh=${vh} ${desc(d)}`);
    if (r.left < -1 || r.right > vw + 1) out.push(`POPUP-OFFSCREEN-X l=${Math.round(r.left)} r=${Math.round(r.right)} ${desc(d)}`);
    if (d.scrollWidth > d.clientWidth + 1) out.push(`POPUP-HSCROLL sw=${d.scrollWidth} cw=${d.clientWidth} ${desc(d)}`);
    for (const el of d.querySelectorAll('*')) {
      const e = el.getBoundingClientRect();
      if (e.width && (e.right > r.right + 1 || e.left < r.left - 1) && !el.closest('.sr-only')) {
        let inner = false;
        for (let p = el.parentElement; p && p !== d; p = p.parentElement) if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX)) { inner = true; break; }
        if (!inner) { out.push(`POPUP-CHILD-OUT l=${Math.round(e.left)} r=${Math.round(e.right)} popup=[${Math.round(r.left)},${Math.round(r.right)}] ${desc(el)}`); break; }
      }
    }
  }
  for (const el of document.querySelectorAll('button, a, input:not([type=hidden]):not(.hidden), select, textarea')) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height || r.bottom < 0 || r.top > vh) continue;
    if (el.scrollWidth > el.clientWidth + 2 && el.tagName === 'BUTTON' && el.dataset.testid !== 'chat-launcher-btn' && getComputedStyle(el).overflowX === 'visible') out.push(`BTN-TEXT-OVERFLOW ${desc(el)}`);
  }
  return out;
}
"""

results = {}


async def check(page, name, vp, shot=True):
    await page.wait_for_timeout(350)
    issues = await page.evaluate(CHECK)
    key = f"{vp[0]}x{vp[1]}"
    if issues:
        results.setdefault(key, {})[name] = issues
    if shot:
        await page.screenshot(path=f"{OUT}/{key}_{name}.jpeg", type="jpeg", quality=45)


async def close_popup(page):
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(250)


async def step(page, name, vp, fn):
    try:
        await fn()
        await check(page, name, vp)
    except Exception as e:
        results.setdefault(f"{vp[0]}x{vp[1]}", {})[name] = [f"STEP-ERROR {str(e)[:160]}"]


async def run(vp, browser, share_token):
    ctx = await browser.new_context(viewport={"width": vp[0], "height": vp[1]}, device_scale_factor=1, has_touch=vp[0] < 1024)
    r = await ctx.request.post(f"{BASE}/api/auth/login", data={"email": EMAIL, "password": PWD})
    assert r.ok, await r.text()
    page = await ctx.new_page()
    await page.add_init_script(f"localStorage.setItem('obs-theme', '{THEME}')")
    click = lambda tid: page.click(f'[data-testid="{tid}"]', timeout=6000)

    await page.goto(f"{BASE}/panel", wait_until="domcontentloaded")
    await page.wait_for_selector('[data-testid="consulting-panel"]', timeout=30000)
    await page.wait_for_selector(f'[data-testid="case-item-{PAID}"]', timeout=15000)
    await check(page, "01_panel", vp)

    await step(page, "02_new_case_dialog", vp, lambda: click("new-case-btn"))
    await close_popup(page)

    await click(f"case-item-{UNPAID}")
    await page.wait_for_selector('[data-testid="case-chat-panel"]')
    await check(page, "03_unpaid_case", vp)

    async def pay():
        btn = page.locator('[data-testid="case-pay-btn"], [data-testid="case-recharge-btn"], [data-testid="case-credits-bar"] button').first
        await btn.click(timeout=5000)
        await page.wait_for_selector('[data-testid="payment-dialog"]', timeout=5000)
    await step(page, "04_payment_dialog", vp, pay)
    await close_popup(page)


    async def back():
        b = page.locator('[data-testid="chat-back-btn"]')
        if await b.count() and await b.is_visible():
            await b.click()
            await page.wait_for_timeout(400)
    await back()
    await check(page, "04b_back_to_list", vp)
    await click(f"case-item-{PAID}")
    await page.wait_for_selector('[data-testid="case-messages"] [data-testid^="case-message-"]', timeout=20000)
    await page.wait_for_timeout(1500)
    await check(page, "05_paid_case", vp)
    await page.locator('[data-testid="case-chat-panel"]').scroll_into_view_if_needed()
    await check(page, "06_chat_panel", vp)
    await page.evaluate("document.querySelector('[data-testid=case-messages]').scrollTop = 0")
    await check(page, "07_chat_top", vp)
    for k in range(1, 9):
        await page.evaluate(f"const m=document.querySelector('[data-testid=case-messages]'); m.scrollTop = m.clientHeight*0.85*{k}; ")
        await check(page, f"08_chat_scroll{k}", vp, shot=vp[0] in (320, 390, 768, 1280, 844))
    ed = page.locator('[data-testid^="proposal-edit-"]')
    for k in range(await ed.count()):
        try:
            await page.locator('[data-testid^="proposal-edit-"]').first.click(timeout=3000)
        except Exception:
            break
    await check(page, "08_proposal_editors", vp)
    for k in range(1, 7):
        await page.evaluate(f"const m=document.querySelector('[data-testid=case-messages]'); m.scrollTop = m.scrollHeight - m.clientHeight*0.85*{k}")
        await check(page, f"08_editors_scroll{k}", vp, shot=vp[0] in (320, 390, 768))
    for c in await page.locator('[data-testid^="proposal-cancel-"]').all():
        try:
            await page.locator('[data-testid^="proposal-cancel-"]').first.click(timeout=2000)
        except Exception:
            break

    det = page.locator('[data-testid="case-details-toggle"]')
    mobile_details = await det.count() and await det.is_visible()
    if mobile_details:
        await step(page, "09_details_open", vp, lambda: det.click())
    if await page.locator('[data-testid="case-route-toggle"]').count():
        await step(page, "09_route_open", vp, lambda: click("case-route-toggle"))
        await click("case-route-toggle")
    if mobile_details:
        await det.click()

    await step(page, "10_status_select", vp, lambda: click("case-status-select"))
    await close_popup(page)
    await step(page, "11_edit_dialog", vp, lambda: click("edit-case-btn"))
    await close_popup(page)
    await step(page, "12_library_dialog", vp, lambda: click("library-btn"))
    await close_popup(page)
    async def image():
        if await page.locator('[data-testid="generate-image-btn"]').is_visible():
            return await click("generate-image-btn")
        await click("case-tools-btn")
        await page.wait_for_timeout(250)
        await click("tools-image-btn")
    await step(page, "13_image_dialog", vp, image)
    await close_popup(page)
    await step(page, "14_tools_menu", vp, lambda: click("case-tools-btn"))
    await close_popup(page)

    for i, t in enumerate(TOOLS):
        async def open_tool(t=t):
            await click("case-tools-btn")
            await page.wait_for_timeout(250)
            await click(t)
            await page.wait_for_selector("[role=dialog]", timeout=6000)
            await page.wait_for_timeout(700)
        await step(page, f"2{i}_{t}", vp, open_tool)
        if t == "calculators-btn":
            opts = await page.eval_on_selector_all('[data-testid="calc-type-select"] option', "o => o.map(x => x.value)")
            for o in opts:
                await page.select_option('[data-testid="calc-type-select"]', o)
                await check(page, f"2{i}_calc_{o}", vp, shot=vp[0] in (320, 390, 768))
        if t in ("timeline-btn", "facts-btn", "ledger-btn", "uploads-btn", "bundle-btn", "checklist-btn"):
            for k in (1, 2, 3):
                await page.evaluate(f"const d=document.querySelector('[role=dialog]'); if(d) d.scrollTop = d.clientHeight*0.8*{k}")
                await check(page, f"2{i}_{t}_scroll{k}", vp, shot=vp[0] in (320, 390, 768, 1280))
            await page.evaluate("const d=document.querySelector('[role=dialog]'); if(d) d.scrollTop = d.scrollHeight")
            await check(page, f"2{i}_{t}_bottom", vp)
        await close_popup(page)
        await close_popup(page)

    if vp[0] < 1024:
        await page.fill('[data-testid="case-chat-input"]', "Texto largo de prueba para ver cómo se comporta el cuadro de escritura en pantallas pequeñas " * 3)
        await check(page, "31_fullscreen_typing", vp)
        await page.fill('[data-testid="case-chat-input"]', "")

        async def hw_back():
            await page.go_back()
            await page.wait_for_timeout(500)
            assert "/panel" in page.url, page.url
            assert await page.locator('[data-testid="cases-list"]').is_visible(), "lista no visible"
            assert not await page.locator('[data-testid="case-chat-panel"]').is_visible(), "chat sigue visible"
        await step(page, "32_browser_back_to_list", vp, hw_back)

    for path, name in [("/asesoria-legal", "40_legal_service"), ("/acceso", "41_auth"), (f"/caso/compartido/{share_token}", "42_shared")]:
        if not share_token and "compartido" in path:
            continue
        await page.goto(f"{BASE}{path}", wait_until="domcontentloaded")
        await page.wait_for_timeout(2500)
        await check(page, name, vp)
        h = await page.evaluate("document.documentElement.scrollHeight")
        for j, y in enumerate(range(vp[1], min(h, vp[1] * 14), vp[1])):
            await page.evaluate(f"window.scrollTo(0,{y})")
            await check(page, f"{name}_s{j:02d}", vp, shot=vp[0] in (320, 390, 768))
    await ctx.close()


async def main():
    os.makedirs(OUT, exist_ok=True)
    widths = [int(a) for a in sys.argv[1:]]
    os.system(f'rm -rf {OUT}'); os.makedirs(OUT)
    vps = [v for v in VIEWPORTS if not widths or v[0] in widths]
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/pw-browsers/chromium_headless_shell-1255/chrome-headless-shell-linux-arm64/chrome-headless-shell")
        ctx = await browser.new_context()
        await ctx.request.post(f"{BASE}/api/auth/login", data={"email": EMAIL, "password": PWD})
        r = await ctx.request.post(f"{BASE}/api/cases/{PAID}/share")
        token = ""
        if r.ok:
            j = await r.json()
            token = j.get("token") or (j.get("url", "").rstrip("/").split("/")[-1])
        print("share token:", token or await r.text())
        await ctx.close()
        sem = asyncio.Semaphore(3)

        async def guarded(vp):
            async with sem:
                try:
                    await run(vp, browser, token)
                except Exception as e:
                    results.setdefault(f"{vp[0]}x{vp[1]}", {})["FATAL"] = [str(e)[:300]]
        await asyncio.gather(*[guarded(v) for v in vps])
        await browser.close()
    json.dump(results, open(f"{OUT}/results.json", "w"), indent=1, ensure_ascii=False)
    for vp, steps in results.items():
        print(f"\n=== {vp} ===")
        for s, iss in steps.items():
            print(f" [{s}]")
            for i in iss[:6]:
                print("    ", i)
    if not results:
        print("SIN HALLAZGOS")


if __name__ == "__main__":
    asyncio.run(main())
