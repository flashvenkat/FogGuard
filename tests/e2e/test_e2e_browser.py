from __future__ import annotations

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = os.getenv("FOGGUARD_E2E_URL", "http://127.0.0.1:5173")
SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "assets" / "screenshots"


def run_e2e() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        console_errors: list[str] = []
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        # 1. Landing Page + Desktop 1440x900 Screenshot
        page.goto(BASE_URL, wait_until="networkidle")
        assert page.get_by_text("Navigate uncertainty. Arrive with confidence.").is_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "01_landing_desktop_1440x900.png"), full_page=True)

        # 2. Language switching (EN -> HI -> TE -> EN) + High Contrast
        lang_select = page.get_by_label("Interface language")
        lang_select.select_option("hi")
        assert page.get_by_text("यात्रा शुरू करें").is_visible()
        lang_select.select_option("te")
        assert page.get_by_text("ప్రణాళిక ప్రారంభించండి").is_visible()
        lang_select.select_option("en")

        contrast_btn = page.get_by_role("button", name="Contrast")
        contrast_btn.click()
        assert page.evaluate("document.documentElement.classList.contains('high-contrast')")
        contrast_btn.click()

        # 3. Planner + 6 Demo Scenarios
        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Scenario A: Safe Connection")
        assert page.get_by_text("Scenario F: Midnight Crossing Connection").is_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "02_planner_desktop_1440x900.png"), full_page=True)

        # 4. Launch Scenario B (Tight/High, index 1) -> Dashboard
        page.get_by_role("button", name="Launch Scenario").nth(1).click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=Journey Intelligence Dashboard")
        assert page.get_by_text("Recommended Next Action").is_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "03_dashboard_desktop_1440x900.png"), full_page=True)

        # 5. Simulate Delay Update -> Risk Reassessment
        page.get_by_role("button", name="Simulate Delay Update").click()
        page.wait_for_timeout(500)
        assert page.get_by_text("Connection Transfer Timeline").is_visible()

        # 6. Page Refresh Persistence
        page.reload(wait_until="networkidle")
        assert page.get_by_text("Journey Intelligence Dashboard").is_visible()

        # 7. Alternatives Page
        page.set_viewport_size({"width": 1366, "height": 768})
        page.get_by_role("link", name="Alternatives").click()
        page.wait_for_url("**/alternatives")
        page.wait_for_selector("text=Alternative Connections")
        page.screenshot(path=str(SCREENSHOT_DIR / "04_alternatives_laptop_1366x768.png"), full_page=True)
        page.set_viewport_size({"width": 1440, "height": 900})

        # 8. Monitoring Activation + Manual Sweep + Alert History
        page.get_by_role("link", name="Monitoring").click()
        page.wait_for_url("**/monitoring")
        page.get_by_role("button", name="Save & Enable Monitoring").click()
        page.wait_for_selector("text=ACTIVE")
        page.get_by_role("button", name="Trigger Monitoring Sweep Now").click()
        page.wait_for_selector("text=Monitoring sweep completed")
        page.screenshot(path=str(SCREENSHOT_DIR / "05_monitoring_desktop_1440x900.png"), full_page=True)

        # 9. Scenario D (Stale Data, index 3) & Scenario E (Weather Unavailable, index 4)
        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Scenario D: Stale Railway Information")
        page.get_by_role("button", name="Launch Scenario").nth(3).click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=CONFIDENCE: LOW")

        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Scenario E: Weather API Unavailable")
        page.get_by_role("button", name="Launch Scenario").nth(4).click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=UNAVAILABLE")

        # 10. Manual Journey Creation
        page.get_by_role("link", name="Planner").click()
        page.wait_for_url("**/planner")
        page.wait_for_selector("text=Manual Connecting Journey Entry")
        page.get_by_role("button", name="Assess Connection Risk").click()
        page.wait_for_url("**/dashboard/**")
        page.wait_for_selector("text=MANUAL")

        # 11. Methodology & About Pages
        page.get_by_role("link", name="Transparency").click()
        page.wait_for_url("**/methodology")
        page.wait_for_selector("text=Risk vs. Confidence Separation")

        page.get_by_role("link", name="About").click()
        page.wait_for_url("**/about")
        page.wait_for_selector("text=About FogGuard")

        # 12. Responsive Viewports (Laptop 1366x768, Tablet 768x1024, Mobile 390x844) + No Overflow
        for name, w, h in [
            ("laptop_1366x768", 1366, 768),
            ("tablet_768x1024", 768, 1024),
            ("mobile_390x844", 390, 844),
        ]:
            page.set_viewport_size({"width": w, "height": h})
            page.goto(BASE_URL, wait_until="networkidle")
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth"
            )
            assert not overflow, f"Horizontal overflow detected at {name}"
            page.screenshot(path=str(SCREENSHOT_DIR / f"06_landing_{name}.png"), full_page=True)

        assert not console_errors, f"Uncaught page errors: {console_errors}"
        browser.close()
        print("E2E_ALL_PASSED")


if __name__ == "__main__":
    run_e2e()
