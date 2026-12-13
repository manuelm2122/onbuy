"""SOLO PARA PREVIEW: crea y borra usuarios de prueba audit.*@ejemplo.com. No ejecutar contra producción.
Auditoría responsive de flujos de punta a punta (registro, verificación, herramientas, páginas públicas).
Uso: THEME=light|dark python responsive_flows.py [anchos]"""
import asyncio, json, os, sys
from datetime import datetime, timezone
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient
from playwright.async_api import async_playwright
from responsive_audit import CHECK, BASE, VIEWPORTS

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
THEME = os.environ.get("THEME", "light")
OUT = f"/tmp/flows_{THEME}"
PWD = "Cliente2026!"
CHROME = "/pw-browsers/chromium_headless_shell-1255/chrome-headless-shell-linux-arm64/chrome-headless-shell"
SHOTS = (320, 390, 768, 844, 1280)
LONG = "Remuneración pendiente de " + "Supercalifragilisticoespialidoso_" * 2 + "con bonificación extraordinaria"
PUBLIC = ["/", "/terminos", "/privacidad", "/uso-ia", "/libro-de-reclamaciones", "/blog", "/auditorias-condominios"]
results = {}


def cleanup():
    users = list(db.users.find({"email": {"$regex": r"^audit\."}}))
    ids = [str(u["_id"]) for u in users]
    for c in db.cases.find({"user_id": {"$in": ids}}):
        cid = str(c["_id"])
        for coll in ("case_messages", "case_events", "case_facts", "case_ledger", "case_proposals", "case_files", "case_shares"):
            db[coll].delete_many({"case_id": cid})
        db.cases.delete_one({"_id": c["_id"]})
    db.users.delete_many({"email": {"$regex": r"^audit\."}})
    db.login_attempts.delete_many({"identifier": {"$regex": r"audit\."}})


def seed_user(email, verified):
    base = db.users.find_one({"email": "cliente.prueba@ejemplo.com"})
    db.users.insert_one({"_id": ObjectId(), "email": email, "name": "Auditoría Visual De Nombre Bastante Largo", "password_hash": base["password_hash"],
                         "role": "cliente", "email_verified": verified, "created_at": datetime.now(timezone.utc).isoformat(), "trial_used": True})


async def run(vp, browser):
    key = f"{vp[0]}x{vp[1]}"
    ctx = await browser.new_context(viewport={"width": vp[0], "height": vp[1]}, has_touch=vp[0] < 1024)
    page = await ctx.new_page()
    await page.add_init_script(f"localStorage.setItem('obs-theme', '{THEME}')")
    page.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
    T = lambda tid: page.locator(f'[data-testid="{tid}"]')

    async def check(name, shot=True):
        await page.wait_for_timeout(400)
        issues = await page.evaluate(CHECK)
        if issues:
            results.setdefault(key, {})[name] = issues
        if shot and vp[0] in SHOTS:
            await page.screenshot(path=f"{OUT}/{key}_{name}.jpeg", type="jpeg", quality=45)

    async def step(name, fn, shot=True):
        try:
            await fn()
            await check(name, shot)
        except Exception as e:
            results.setdefault(key, {})[name] = [f"STEP-ERROR {str(e)[:220]}"]
            if vp[0] in SHOTS:
                await page.screenshot(path=f"{OUT}/{key}_{name}_ERROR.jpeg", type="jpeg", quality=45)

    async def scan(path, name, max_screens=10):
        await page.goto(f"{BASE}{path}", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        await check(name)
        h = await page.evaluate("document.documentElement.scrollHeight")
        for j, y in enumerate(range(vp[1], min(h, vp[1] * max_screens), vp[1])):
            await page.evaluate(f"window.scrollTo(0,{y})")
            await check(f"{name}_s{j:02d}", shot=vp[0] in (320, 768) and j < 6)

    async def esc():
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(300)

    # ---------- Páginas públicas
    for i, path in enumerate(PUBLIC):
        await step(f"A{i}_pub{path.replace('/', '_')}", lambda: scan(path, f"A{i}_pub{path.replace('/', '_')}"), shot=False)
    post = db.blog_posts.find_one({}, {"slug": 1})
    if post:
        await step("A8_blogpost", lambda: scan(f"/blog/{post['slug']}", "A8_blogpost", 6), shot=False)

    async def nav_menu():
        await page.goto(f"{BASE}/asesoria-legal", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        if await T("nav-menu-btn").is_visible():
            await T("nav-menu-btn").click()
            await T("nav-mobile-menu").wait_for(timeout=4000)
    await step("A9_nav_menu", nav_menu)

    async def widget():
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await T("chat-launcher-btn").click()
        await T("chat-panel").wait_for(timeout=5000)
        await T("chat-input").fill("Hola, ¿cuánto cuesta la asesoría? " * 4)
    await step("A9_web_chat", widget)

    async def faq():
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        q = T("faq-question-0")
        if await q.count():
            await q.scroll_into_view_if_needed()
            await q.click()
    await step("A9_faq_open", faq)

    # ---------- Acceso: login, error, registro, verificación, recuperación
    await page.goto(f"{BASE}/acceso", wait_until="domcontentloaded")
    await T("auth-email-input").wait_for(timeout=20000)
    await check("B0_login")

    async def bad_login():
        await T("auth-email-input").fill(f"audit.reset.{key}.{THEME}@ejemplo.com")
        await T("auth-password-input").fill("clave-incorrecta-123")
        await T("auth-submit-btn").click()
        await page.wait_for_timeout(1500)
    await step("B1_login_error", bad_login)

    async def register_form():
        await T("auth-toggle-mode-btn").click()
        await T("auth-name-input").fill("María Fernanda de los Ángeles Gutiérrez-Santisteban Villavicencio")
        await T("auth-email-input").fill("maria.fernanda.gutierrez.santisteban.villavicencio@correo-corporativo-muy-largo.com.pe")
        await T("auth-password-input").fill("corta")
        await T("auth-submit-btn").click()
    await step("B2_register_form", register_form)

    async def verify_mode():
        await page.goto(f"{BASE}/acceso", wait_until="domcontentloaded")
        await T("auth-email-input").fill(f"audit.verify.{key}.{THEME}@ejemplo.com")
        await T("auth-password-input").fill(PWD)
        await T("auth-submit-btn").click()
        await T("auth-otp-input").wait_for(timeout=10000)
    await step("B3_verify_mode", verify_mode)

    async def verify_wrong():
        await T("auth-otp-input").fill("000000")
        await T("auth-verify-btn").click()
        await page.wait_for_timeout(1500)
    await step("B4_verify_wrong_code", verify_wrong)

    async def verify_ok():
        u = db.users.find_one({"email": f"audit.verify.{key}.{THEME}@ejemplo.com"})
        db.users.update_one({"_id": u["_id"]}, {"$set": {"verification_attempts": 0}})
        await T("auth-otp-input").fill(str(u["verification_code"]))
        await T("auth-verify-btn").click()
        await T("consulting-panel").wait_for(timeout=20000)
    await step("B5_verified_lands_in_panel", verify_ok)
    await step("B6_logout", lambda: T("panel-logout-btn").click())

    async def forgot():
        await page.goto(f"{BASE}/acceso", wait_until="domcontentloaded")
        await T("auth-forgot-link").click()
        await T("auth-forgot-email-input").fill(f"audit.reset.{key}.{THEME}@ejemplo.com")
    await step("B7_forgot_form", forgot)

    async def reset_mode():
        await T("auth-forgot-submit-btn").click()
        await T("auth-reset-code-input").wait_for(timeout=10000)
        await T("auth-reset-code-input").fill("000000")
        await T("auth-reset-password-input").fill("NuevaClave2026!")
        await T("auth-reset-submit-btn").click()
        await page.wait_for_timeout(1500)
    await step("B8_reset_wrong_code", reset_mode)

    async def reset_ok():
        u = db.users.find_one({"email": f"audit.reset.{key}.{THEME}@ejemplo.com"})
        db.users.update_one({"_id": u["_id"]}, {"$set": {"reset_attempts": 0}})
        await T("auth-reset-code-input").fill(str(u["reset_code"]))
        await T("auth-reset-submit-btn").click()
        await T("auth-password-input").wait_for(timeout=10000)
        await T("auth-email-input").fill(u["email"])
        await T("auth-password-input").fill("NuevaClave2026!")
        await T("auth-submit-btn").click()
        await T("consulting-panel").wait_for(timeout=20000)
    await step("B9_reset_ok_and_login", reset_ok)

    # ---------- Caso nuevo de punta a punta (usuario recién recuperado)
    title = f"AUDIT {key} {THEME}"
    await step("C0_empty_panel", lambda: T("empty-cases").wait_for(timeout=10000))

    async def new_case():
        await T("new-case-btn").click()
        await T("case-type-laboral").click()
        await T("case-title-input").fill(title)
        await T("case-description-input").fill("Caso creado por la auditoría visual")
        await T("case-create-submit-btn").click()
        await T("case-chat-panel").wait_for(timeout=15000)
        await page.wait_for_timeout(1200)
    await step("C1_case_created_unpaid", new_case)
    case = db.cases.find_one({"title": title})
    if not case:
        results.setdefault(key, {})["FATAL"] = ["no se creó el caso"]
        return await ctx.close()
    cid = str(case["_id"])
    db.cases.update_one({"_id": case["_id"]}, {"$set": {"payment_status": "autorizada", "credits_limit": 875, "credits_used": 0}})
    await page.reload(wait_until="domcontentloaded")
    await T(f"case-item-{cid}").click(timeout=20000)
    await T("case-tools-btn").wait_for(timeout=15000)
    await page.wait_for_timeout(1500)
    await check("C2_case_enabled")

    async def tool(t):
        await esc()
        await T("case-tools-btn").click()
        await page.wait_for_timeout(300)
        await T(t).click()
        await page.locator("[role=dialog]").wait_for(timeout=6000)
        await page.wait_for_timeout(700)

    mobile = vp[0] < 640

    async def ledger():
        await tool("ledger-btn")
        for kind, amount, concept in (("cargo", "123456789.55", LONG), ("pago", "1500.50", "Pago parcial por transferencia"), ("pago", "99.99", "Pago a borrar")):
            await T("ledger-type-select").select_option(kind)
            await T("ledger-date-input").fill("2026-11-05")
            await T("ledger-amount-input").fill(amount)
            await T("ledger-concept-input").fill(concept)
            if kind == "cargo":
                await T("ledger-repeat-input").fill("2027-01")
            await T("ledger-add-btn").click()
            await page.wait_for_timeout(1200)
        n = await page.locator(f'[data-testid^="{"ledger-card-" if mobile else "ledger-entry-"}"]:not([data-testid*="delete"])').count()
        assert n == 5, f"esperaba 5 movimientos visibles, hay {n}"
    await step("D1_ledger_added", ledger)

    async def ledger_delete():
        before = await T("ledger-total-1").inner_text()
        row = page.locator(f'[data-testid^="{"ledger-card-" if mobile else "ledger-entry-"}"]:not([data-testid*="delete"])').filter(has_text="Pago a borrar")
        await row.locator('button[title="Eliminar"]').click()
        await page.wait_for_timeout(1500)
        after = await T("ledger-total-1").inner_text()
        assert before != after and "1,500.50" in after, f"total pagado no cambió bien: {before} -> {after}"
        saldo = await T("ledger-total-2").inner_text()
        assert "370,368,868.15" in saldo, f"saldo inesperado {saldo}"
    await step("D2_ledger_deleted_totals_ok", ledger_delete)

    async def ledger_export():
        await T("ledger-export-btn").click()
        await page.wait_for_timeout(2500)
    await step("D3_ledger_exported_to_chat", ledger_export)

    async def timeline():
        await tool("timeline-btn")
        await T("timeline-title-input").fill("Presentar la demanda de indemnización por despido arbitrario ante el juzgado")
        await T("timeline-date-input").fill("2027-02-15")
        await T("timeline-note-input").fill("Llevar copias legalizadas y " + LONG)
        await T("timeline-add-btn").click()
        await page.locator('[data-testid^="timeline-event-"]').first.wait_for(timeout=6000)
        await page.locator('[data-testid^="timeline-toggle-"]').first.click()
        await page.wait_for_timeout(900)
    await step("D4_timeline_added_done", timeline)

    async def facts():
        await tool("facts-btn")
        await T("fact-date-input").fill("2026-11-20")
        await T("fact-text-input").fill("El empleador me entregó la carta de despido sin expresión de causa. " + LONG)
        await T("fact-add-btn").click()
        await page.locator('[data-testid^="fact-item-"]').first.wait_for(timeout=6000)
    await step("D5_fact_added", facts)

    async def checklist():
        await tool("checklist-btn")
        await T("checklist-item-0").check()
        await T("checklist-new-input").fill("Requisito propio: " + LONG)
        await T("checklist-add-btn").click()
        await page.wait_for_timeout(900)
        await page.evaluate("const d=document.querySelector('[role=dialog]'); d.scrollTop=d.scrollHeight")
    await step("D6_checklist_edited", checklist)

    async def calc():
        await tool("calculators-btn")
        await T("calc-type-select").select_option("intereses")
        await T("calc-field-capital").fill("123456789.55")
        await T("calc-field-fecha_inicio").fill("2024-01-01")
        await T("calc-field-fecha_fin").fill("2026-11-20")
        await T("calc-field-tasa_anual").fill("3.5")
        await T("calc-submit-btn").click()
        await page.wait_for_timeout(3000)
    await step("D7_calc_result_in_chat", calc)

    async def uploads():
        await tool("uploads-btn")
        files = [{"name": f"{'escaneo_de_la_carta_de_despido_con_nombre_larguisimo_' * 2}{i}.txt", "mimeType": "text/plain", "buffer": f"Documento de prueba {i}".encode()} for i in range(2)]
        await T("case-uploads-input").set_input_files(files)
        await page.locator('[data-testid^="case-upload-name-"]').nth(1).wait_for(timeout=20000)
        await page.wait_for_timeout(1500)
        await page.locator('[data-testid^="rename-btn-"]').first.click()
    await step("D8_uploads_rename_open", uploads)

    async def bundle():
        await tool("bundle-btn")
        await T("bundle-select-all-checkbox").check()
        await T("bundle-facts-checkbox").check()
    await step("D9_bundle_selected", bundle)

    async def share():
        await tool("share-btn")
        await T("case-share-create-btn").click()
        await T("case-share-url").wait_for(timeout=8000)
    await step("E0_share_created", share)
    await step("E1_share_revoked", lambda: T("case-share-revoke-btn").click())

    async def scroll_chat():
        await esc()
        await page.evaluate("const m=document.querySelector('[data-testid=case-messages]'); m.scrollTop=m.scrollHeight")
    await step("E2_chat_with_records", scroll_chat)

    async def edit():
        await T("edit-case-btn").click()
        await T("case-edit-title-input").fill(title + " (editado)")
        await T("case-edit-submit-btn").click()
        await page.wait_for_timeout(1500)
        assert "(editado)" in await T("case-title").inner_text()
    await step("E3_case_edited", edit)
    db.cases.update_one({"_id": case["_id"]}, {"$set": {"title": title}})

    async def guide():
        det = T("case-details-toggle")
        if await det.is_visible():
            await det.click()
        await T("credits-guide-btn").first.click()
        await T("credits-guide-dialog").wait_for(timeout=6000)
        await page.wait_for_timeout(1500)
    await step("E4_credits_guide", guide)

    # ---------- Pago: cupón inválido, datos de facturación y transferencia
    db.cases.update_one({"_id": case["_id"]}, {"$set": {"payment_status": "pendiente_pago", "credits_limit": 0}})

    async def pay():
        await esc()
        await page.reload(wait_until="domcontentloaded")
        await T(f"case-item-{cid}").click(timeout=20000)
        await T("case-pay-btn").click(timeout=15000)
        await T("payment-dialog").wait_for(timeout=8000)
        await page.wait_for_timeout(2500)
        await T("coupon-input").fill("CUPONINVALIDO123456")
        await T("coupon-apply-btn").click()
        await page.wait_for_timeout(1500)
    await step("F1_payment_coupon_error", pay)

    async def manual():
        await page.locator('[data-testid^="pay-method-"]').last.click()
        await T("manual-payment-panel").wait_for(timeout=6000)
        await T("manual-payment-panel").scroll_into_view_if_needed()
    await step("F2_payment_manual_panel", manual)

    async def pay_bottom():
        await page.evaluate("const d=document.querySelector('[data-testid=payment-dialog]'); d.scrollTop=d.scrollHeight")
    await step("F3_payment_bottom", pay_bottom)

    async def delete_case():
        await esc()
        if await T("chat-back-btn").is_visible():
            await T("chat-back-btn").click()
            await page.wait_for_timeout(400)
        await T(f"delete-case-btn-{cid}").click()
        await T("empty-cases").wait_for(timeout=10000)
    await step("G1_case_deleted", delete_case)
    await ctx.close()


async def main():
    if not os.environ.get("KEEP"):
        os.system(f"rm -rf {OUT}")
    os.makedirs(OUT, exist_ok=True)
    widths = [int(a) for a in sys.argv[1:]]
    vps = [v for v in VIEWPORTS if not widths or v[0] in widths]
    cleanup()
    for v in vps:
        seed_user(f"audit.verify.{v[0]}x{v[1]}.{THEME}@ejemplo.com", False)
        seed_user(f"audit.reset.{v[0]}x{v[1]}.{THEME}@ejemplo.com", True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME)
        sem = asyncio.Semaphore(3)

        async def guarded(vp):
            async with sem:
                try:
                    await run(vp, browser)
                except Exception as e:
                    results.setdefault(f"{vp[0]}x{vp[1]}", {})["FATAL"] = [str(e)[:300]]
        await asyncio.gather(*[guarded(v) for v in vps])
        await browser.close()
    cleanup()
    path = f"{OUT}/results.json"
    merged = json.load(open(path)) if os.environ.get("KEEP") and os.path.exists(path) else {}
    for v in vps:
        merged.pop(f"{v[0]}x{v[1]}", None)
    merged.update(results)
    json.dump(merged, open(path, "w"), indent=1, ensure_ascii=False)
    print("HALLAZGOS" if results else "SIN HALLAZGOS")


if __name__ == "__main__":
    asyncio.run(main())
