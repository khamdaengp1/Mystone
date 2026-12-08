import sys
from playwright.sync_api import sync_playwright

def capture(urls, output_dir="captures", width=1440, height=900):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        for i, url in enumerate(urls, 1):
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
            except Exception:
                page.goto(url, wait_until="load", timeout=30000)
            page.screenshot(path=f"{output_dir}/{i:02d}.png", full_page=False)
        browser.close()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        capture(sys.argv[1:])
    else:
        print("Usage: python capture_web.py <url1> [url2 ...]")
