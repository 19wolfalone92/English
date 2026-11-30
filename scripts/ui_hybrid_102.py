"""Real host Chromium regression, intentionally no Android bridge/model simulation."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--allow-file-access-from-files'])
    for width in (360,700):
        page=browser.new_page(viewport={'width':width,'height':900});errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto((root/'app/src/main/assets/index.html').as_uri());page.locator('#local-tools-button').click()
        page.locator('#hybrid-input').fill("He don't work here; she don't live nearby.")
        page.locator('#hybrid-review').click()
        text=page.locator('#hybrid-result').inner_text()
        assert "He doesn't work here; she doesn't live nearby." in text,text
        assert 'Нейросетевое предложение отсутствует' in text,text
        assert 'Оценки и прогресс не меняются' in text,text
        page.locator('#hybrid-result').scroll_into_view_if_needed();page.screenshot(path=str(out/f'hybrid-host-{width}.png'))
        page.locator('#hybrid-cancel').click();assert 'отменён' in page.locator('#hybrid-result').inner_text()
        page.locator('#local-close').click();assert page.locator('.local-tools-panel').is_hidden()
        assert not errors,errors
        print(f'PASS {width}px: actual host Chromium fallback, clause correction, cancellation, close, no page errors')
        page.close()
    browser.close()
