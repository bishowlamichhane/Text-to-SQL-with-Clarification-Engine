"""Record the walkthrough video and the link-preview image from docs/index.html. Needs ffmpeg and Playwright:

uv run --no-project --with playwright python scripts/record_demo.py
"""

import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

PAGE = Path("docs/index.html")
OUT = Path("docs/media")
ZOOM = 1.25
SETUP = """zoom => {
  document.documentElement.style.zoom = zoom;
  document.head.insertAdjacentHTML('beforeend', `<style>
    #rec-caption { position: fixed; left: 0; right: 0; bottom: 0; background: #1b1e22; color: #fff; z-index: 9;
           font-size: 23px; font-weight: 600; text-align: center; padding: 14px 24px; min-height: 64px; }
    #rec-cursor { position: fixed; width: 20px; height: 20px; border-radius: 50%; background: #1b1e22aa;
           border: 2px solid #fff; z-index: 10; left: 900px; top: 520px; margin: -10px 0 0 -10px;
           opacity: 0; pointer-events: none; transition: left .7s ease, top .7s ease, opacity .2s; }
  </style>`);
  document.body.insertAdjacentHTML('beforeend', '<div id="rec-caption"></div><div id="rec-cursor"></div>');
}"""


def say(page: Page, text: str, seconds: float) -> None:
    page.evaluate("t => document.getElementById('rec-caption').textContent = t", text)
    page.wait_for_timeout(int(seconds * 1000))


def click(page: Page, selector: str, index: int = 0) -> None:
    target = page.locator(selector).nth(index)
    x, y = target.evaluate(
        """(node, zoom) => { const r = node.getBoundingClientRect(), c = document.getElementById('rec-cursor');
        c.style.opacity = 1;
        c.style.left = (r.left + Math.min(r.width / 2, 420)) / zoom + 'px';
        c.style.top = (r.top + r.height / 2) / zoom + 'px';
        return [r.left + Math.min(r.width / 2, 420), r.top + r.height / 2]; }""",
        ZOOM,
    )
    page.wait_for_timeout(850)
    page.mouse.click(x, y)


def scroll_to(page: Page, selector: str, above: int = 30) -> None:
    page.evaluate("document.getElementById('rec-cursor').style.opacity = 0")
    page.locator(selector).first.evaluate(
        """(node, above) => window.scrollTo({
        top: scrollY + node.getBoundingClientRect().top - above, behavior: 'smooth' })""",
        above,
    )


def preview(browser: Browser) -> None:
    """The picture LinkedIn shows for the link: the first screen, at the size link previews use."""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
    page.goto(PAGE.resolve().as_uri(), wait_until="networkidle")
    fit = ".bar, #proof { display: none; } .hero { min-height: 630px; padding-top: 40px; } .strip svg { height: 48px; }"
    fit += ".tally { margin-top: 26px; } .strip { padding-block: 14px; } .sum { margin-top: 26px; }"
    page.add_style_tag(content=fit)
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / "preview.png"))
    page.close()


def walkthrough(page: Page) -> None:
    page.locator("#first .options input").first.evaluate("node => { node.click(); document.activeElement.blur(); }")
    page.evaluate("document.querySelectorAll('.tally').forEach((row) => row.replaceWith(row.cloneNode(true)))")
    say(page, "A shop asks: how many products did we sell in 2017?", 4)
    say(page, "Both answers are right. It depends on what you count.", 4)
    scroll_to(page, "#first .said")
    say(page, "Without asking, the AI guesses: 50,864.", 4.5)
    say(page, "My version works out both answers. They differ, so it asks.", 4.5)
    click(page, "#first .options label", 1)
    if not page.locator("#first .options input").nth(1).is_checked():
        raise SystemExit("The click on the second option did not register")
    say(page, "You meant different products? That’s 17,273. The guess was almost 3 times that.", 6)
    scroll_to(page, "section:has(#rules) h2")
    say(page, "If every meaning gives the same answer, it just answers.", 5)
    scroll_to(page, "#test h2")
    say(page, "Tested on 24 questions with more than one meaning. Green = the number you meant.", 5)
    say(page, "Right number: 43.8% without asking, 82.6% when it asks first.", 4.5)
    say(page, "It still misses some. Every miss is on the page.", 3.5)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = next(Path.home().glob("AppData/Local/ms-playwright/chromium-*/chrome-win*/chrome.exe"), None)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=str(chrome) if chrome else None)
        preview(browser)
        size = {"width": 1920, "height": 1080}
        context = browser.new_context(viewport=size, record_video_dir=tmp, record_video_size=size)
        page = context.new_page()
        page.goto(PAGE.resolve().as_uri(), wait_until="networkidle")
        page.evaluate(SETUP, ZOOM)
        walkthrough(page)
        video = page.video
        context.close()
        ff = ["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.8", "-i", str(video.path())]
        x264 = ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        gif = "fps=8,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none"
        jobs = [
            subprocess.Popen([*ff, *x264, str(OUT / "demo.mp4")]),
            subprocess.Popen([*ff, "-t", "26", "-vf", gif, str(OUT / "demo.gif")]),
        ]
        if any(job.wait() for job in jobs):
            raise SystemExit("ffmpeg failed")
        browser.close()
    for file in sorted(OUT.iterdir()):
        print(file.as_posix(), f"{file.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
