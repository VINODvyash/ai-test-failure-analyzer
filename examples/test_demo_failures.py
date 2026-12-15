"""Intentionally failing demo tests. Run: pytest examples --aitf -p no:cacheprovider"""

from playwright.sync_api import Page

HTML = """<h1>Demo shop</h1><button id=buy>Buy now</button>
<script>console.error('TypeError: price is undefined'); fetch('/api/missing');</script>"""


def test_title_mismatch(page: Page):
    page.set_content(HTML)
    assert "Checkout" in page.title()


def test_missing_button(page: Page):
    page.set_content(HTML)
    page.locator("#does-not-exist").click(timeout=1000)
