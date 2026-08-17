from urllib.parse import urlparse
from playwright.async_api import async_playwright
from credential_store import load_credential

class VpnAdapterError(RuntimeError):
    pass

# Agent 本身是常駐程序，因此 Playwright 與瀏覽器也可保持常駐。
# 這避免送出登入後，函式結束時瀏覽器視窗立刻被關閉。
_PLAYWRIGHT = None
_BROWSERS = []

async def _get_playwright():
    global _PLAYWRIGHT
    if _PLAYWRIGHT is None:
        _PLAYWRIGHT = await async_playwright().start()
    return _PLAYWRIGHT

async def demo_login(profile: dict):
    return {
        "ok": True,
        "mode": "demo",
        "message": "Web → Local Agent 核心鏈路驗證成功；尚未送出真實 VPN 帳密。"
    }

async def web_form_login(profile: dict):
    cred = load_credential(profile["credential_service"], profile["credential_key"])
    if not cred:
        raise VpnAdapterError(
            "找不到本機憑證。請先執行 save_credential.py。"
        )
    username, password = cred

    login_url = profile["login_url"]
    parsed = urlparse(login_url)
    allowed_hosts = set(profile.get("allowed_hosts", []))
    if parsed.hostname not in allowed_hosts:
        raise VpnAdapterError("login_url 不在 allowed_hosts 中，拒絕輸入憑證。")

    s = profile["selectors"]
    pw = await _get_playwright()
    browser = await pw.chromium.launch(headless=False)
    _BROWSERS.append(browser)

    page = await browser.new_page()
    await page.goto(login_url, wait_until="domcontentloaded")

    # 在輸入秘密前再檢查實際頁面 host，避免被導向非允許網域。
    current_host = urlparse(page.url).hostname
    if current_host not in allowed_hosts:
        await browser.close()
        _BROWSERS.remove(browser)
        raise VpnAdapterError(
            f"頁面已導向未允許的 host: {current_host}；未輸入帳密。"
        )

    await page.locator(s["username"]).fill(username)
    await page.locator(s["password"]).fill(password)
    await page.locator(s["submit"]).click()

    return {
        "ok": True,
        "mode": "web_form",
        "message": "已由本機 Agent 填入憑證並送出登入；瀏覽器視窗會保留至使用者關閉或 Agent 結束。",
        "username_hint": (username[:2] + "***") if len(username) >= 2 else "***"
    }

async def execute_login(profile: dict):
    adapter = profile.get("adapter", "demo")
    if adapter == "demo":
        return await demo_login(profile)
    if adapter == "web_form":
        return await web_form_login(profile)
    raise VpnAdapterError(f"不支援的 adapter: {adapter}")
