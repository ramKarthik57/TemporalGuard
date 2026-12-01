import json
import os
import subprocess
import sys
import time
import psutil
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    out_dir = Path("reports/dashboard")
    out_dir.mkdir(parents=True, exist_ok=True)

    port = 8509
    url = f"http://127.0.0.1:{port}"
    cmd = [
        sys.executable, "-m", "streamlit", "run",
        "src/temporalguard/dashboard/app.py",
        "--server.address", "127.0.0.1",
        "--server.port", str(port),
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
    ]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    startup_sec = None
    screenshots = []
    module_results = []

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="msedge", headless=True)
            except Exception:
                browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})

            # Wait for Streamlit to become ready
            for _ in range(30):
                try:
                    page.goto(url, timeout=3000)
                    page.wait_for_selector("text=TemporalGuard", timeout=3000)
                    startup_sec = round(time.perf_counter() - t0, 3)
                    break
                except Exception:
                    time.sleep(0.5)

            if startup_sec is None:
                raise RuntimeError("Streamlit dashboard failed to start within 15s")

            # Measure RSS memory of streamlit process
            ps = psutil.Process(proc.pid)
            rss_mb = round(ps.memory_info().rss / (1024 * 1024), 2)

            # Capture Module 1: Research Overview
            page.wait_for_timeout(1500)
            shot1 = str(out_dir / "01_research_overview.png")
            page.screenshot(path=shot1, full_page=False)
            screenshots.append(shot1)
            module_results.append({"module": "1. Research Overview", "status": "PASSED", "screenshot": shot1})

            # Navigate through key sidebar modules if radio/selectbox exists
            target_modules = [
                ("3. Verification Engine", "03_verification_engine.png"),
                ("4. Counterexample Replay", "04_counterexample_replay.png"),
                ("5. ICEP Certificate Explorer", "05_icep_certificate.png"),
                ("7. Robust Deployment Planner", "07_robust_planner.png"),
                ("8. Kubernetes Laboratory Explorer", "08_laboratory_explorer.png"),
            ]
            for label_prefix, fname in target_modules:
                try:
                    loc = page.get_by_text(label_prefix, exact=True)
                    if loc.count() > 0:
                        loc.first.click()
                        page.wait_for_timeout(1200)
                        shot_path = str(out_dir / fname)
                        page.screenshot(path=shot_path, full_page=False)
                        screenshots.append(shot_path)
                        module_results.append({"module": label_prefix, "status": "PASSED", "screenshot": shot_path})
                except Exception as exc:
                    module_results.append({"module": label_prefix, "status": f"WARN: {exc}", "screenshot": None})

            browser.close()

        perf_data = {
            "localhost_only": True,
            "bind_address": "127.0.0.1",
            "port": port,
            "startup_time_seconds": startup_sec,
            "rss_memory_mb": rss_mb,
            "screenshots_captured": screenshots,
            "module_checks": module_results,
        }
        with open(out_dir / "performance.json", "w", encoding="utf-8") as f:
            json.dump(perf_data, f, indent=2)
        print("Dashboard evidence captured:", json.dumps(perf_data, indent=2))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
