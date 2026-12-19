from __future__ import annotations

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

PROD_URL = os.getenv("FOGGUARD_E2E_URL", "https://fogguard.amplify.app")
EXPECTED_API_HOST = "82p97ju36j.execute-api.ap-south-1.amazonaws.com"
SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "assets" / "screenshots"


def run_prod_e2e() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        console_errors: list[str] = []
        network_errors: list[str] = []
        api_calls: list[str] = []

        page.on("pageerror", lambda err: console_errors.append(str(err)))
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text)
            if msg.type == "error"
            else None,
        )
        page.on(
            "requestfailed",
            lambda req: network_errors.append(f"FAILED {req.url}: {req.failure}"),
        )
        page.on(
            "response",
            lambda res: api_calls.append(f"{res.status} {res.url}")
            if EXPECTED_API_HOST in res.url
            else None,
        )

        # 1. Verify HashRouter direct route navigation (/#/planner, /#/methodology, /#/about)
        for route, expected in [
            ("/#/planner", "Scenario A: Safe Connection"),
            ("/#/methodology", "Risk vs. Confidence Separation"),
            ("/#/about", "About FogGuard"),
        ]:
            page.goto(f"{PROD_URL}{route}", wait_until="networkidle")
            page.wait_for_selector(f"text={expected}")

        # 2. Landing page + EN/HI/TE
        page.goto(PROD_URL, wait_until="networkidle")
        assert page.get_by_text("Navigate uncertainty. Arrive with confidence.").is_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "prod_01_landing_desktop.png"), full_page=True)

        lang_select = page.get_by_label("Interface language")
        lang_select.select_option("hi")
        assert page.get_by_text("यात्रा शुरू करें").is_visible()
        lang_select.select_option("te")
        assert page.get_by_text("ప్రణాళిక ప్రారంభించండి").is_visible()
        lang_select.select_option("en")

        # 3. Scenario A (Safe + Live Weather)
        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Scenario A: Safe Connection")
        page.get_by_role("button", name="Launch Scenario").nth(0).click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=LOW RISK")

        # 4. Scenario B (Tight/High) -> Delay Simulation -> Reload Persistence -> Alternatives -> Monitoring
        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Scenario B: Tight Connection")
        page.get_by_role("button", name="Launch Scenario").nth(1).click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=HIGH RISK")
        journey_url = page.url
        journey_id = journey_url.rstrip("/").split("/")[-1]
        page.screenshot(path=str(SCREENSHOT_DIR / "prod_02_dashboard_desktop.png"), full_page=True)

        # Simulate delay -> CRITICAL
        page.get_by_role("button", name="Simulate Delay Update").click()
        page.wait_for_selector("text=CRITICAL RISK")

        # Reload persistence (DynamoDB + Amplify Gen 3 SPA fallback)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("text=CRITICAL RISK")

        # Alternatives (SPA client-side navigation)
        page.get_by_role("link", name="Alternatives").click()
        page.wait_for_url("**/alternatives")
        page.wait_for_selector("text=Alternative Connections")

        # Monitoring
        page.get_by_role("link", name="Monitoring").click()
        page.wait_for_url("**/monitoring")
        page.get_by_role("button", name="Save & Enable Monitoring").click()
        page.wait_for_selector("text=ACTIVE")
        page.get_by_role("button", name="Trigger Monitoring Sweep Now").click()
        page.wait_for_selector("text=Monitoring sweep completed")
        page.screenshot(path=str(SCREENSHOT_DIR / "prod_03_monitoring_desktop.png"), full_page=True)

        # 5. Scenarios C, D (Stale), E (Weather Unavailable), F (Midnight)
        for idx, expected_text in [
            (2, "CRITICAL RISK"),
            (3, "CONFIDENCE: LOW"),
            (4, "UNAVAILABLE"),
            (5, "MODERATE RISK"),
        ]:
            page.get_by_role("link", name="Planner").click()
            page.wait_for_url("**/planner")
            page.wait_for_selector("text=Scenario A: Safe Connection")
            page.get_by_role("button", name="Launch Scenario").nth(idx).click()
            page.wait_for_url("**/dashboard/**")
            page.wait_for_selector(f"text={expected_text}")

        # 6. Session Isolation Check from a second browser context (via Planner -> API or direct check)
        ctx2 = browser.new_context()
        page2 = ctx2.new_page()
        page2.goto(PROD_URL, wait_until="networkidle")
        res_403 = page2.evaluate(
            f"""async () => {{
                const r = await fetch('https://{EXPECTED_API_HOST}/api/v1/journeys/{journey_id}', {{
                    headers: {{ 'X-Session-Token': 'other-browser-session-token-99999' }}
                }});
                return r.status;
            }}"""
        )
        assert res_403 == 403, f"Expected 403 from second session, got {res_403}"
        ctx2.close()

        # 7. Mobile 390x844 layout & no horizontal overflow
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(PROD_URL, wait_until="networkidle")
        overflow = page.evaluate(
            "document.documentElement.scrollWidth > document.documentElement.clientWidth"
        )
        assert not overflow, "Mobile horizontal overflow detected"
        page.screenshot(path=str(SCREENSHOT_DIR / "prod_04_landing_mobile.png"), full_page=True)

        assert len(api_calls) >= 10, f"Expected live AWS API calls, saw: {api_calls}"
        assert not network_errors, f"Network errors: {network_errors}"
        assert not console_errors, f"Console errors: {console_errors}"
        browser.close()
        print(f"PROD_E2E_ALL_PASSED api_calls={len(api_calls)}")


if __name__ == "__main__":
    run_prod_e2e()
