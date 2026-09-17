#!/usr/bin/env python3
"""Render option-1 style stills at locked 1920x1080."""

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
SLIDES = ("cover", "toc", "ch01", "work")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    html = ROOT / "stills.html"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=1,
        )
        for slide in SLIDES:
            url = html.resolve().as_uri() + f"?slide={slide}"
            page.goto(url, wait_until="load")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(300)
            dest = OUT / f"{slide}.png"
            page.screenshot(
                path=str(dest),
                type="png",
                clip={"x": 0, "y": 0, "width": 1920, "height": 1080},
            )
            print(dest)
        browser.close()


if __name__ == "__main__":
    main()
