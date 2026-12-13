from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True) # Set headless=False to see the browser UI
    page = browser.new_page()
    page.goto("https://www.pucp.edu.pe")
    print(page.title())
    browser.close()
