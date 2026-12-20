"""Exercise the Quarto site under its production subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading

from playwright.sync_api import sync_playwright


def check(page):
    def visit(path):
        response = page.goto(root + path, wait_until="domcontentloaded")
        assert response.ok, path
        assert page.locator('meta[property="og:image"]').count(), path
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), path

    visit('index.html')
    assert page.locator('.tb-era').count() == 3
    for name in ['sol-beyond-earth','frontier-beyond-sol','orion-beyond-the-frontier']:
        visit(f'docs/{name}.html')
        assert page.locator('.tb-plate').count() == 3
        assert name.split('-')[0] + '.jpg' in page.locator('meta[property="og:image"]').first.get_attribute('content')
    visit('docs/terra_beyond_timeline.html')
    assert page.locator('.tb-event').count() == page.locator('section.level2 li').count() > 0
    page.locator('.tb-tools select').select_option(index=1)
    assert '#era-' in page.url
    visit('docs/gallery.html')
    assert page.locator('.plate').count() == 18
    page.locator('.plate').first.click()
    page.keyboard.press('ArrowRight')
    assert 'NASA' in page.locator('dialog span').inner_text()
    page.keyboard.press('Escape')
    visit('docs/maps.html')
    assert page.locator('.tb-map').count() == 4
    page.locator('.tb-map').first.click()
    page.get_by_label('Zoom in', exact=True).click()
    assert page.locator('.tb-atlas img').evaluate("img => img.style.width") == '200%'
    page.keyboard.press('Escape')


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    Path(tmp, 'terra_beyond').symlink_to(Path('_site').resolve(), target_is_directory=True)
    handler = partial(SimpleHTTPRequestHandler, directory=tmp)
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        root = f'http://127.0.0.1:{server.server_port}/terra_beyond/'
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        for width, scheme in [(1366,'light'), (390,'dark')]:
            page = browser.new_page(viewport={'width': width, 'height': 850}, color_scheme=scheme)
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(root) else route.abort())
            check(page)
            page.close()
        browser.close()
        server.shutdown()
