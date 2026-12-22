"""Record the walkthrough video from docs/index.html (needs ffmpeg and a Playwright Chromium):

uv run --no-project --with playwright python scripts/record_demo.py
"""

import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

OUT = Path("docs/media")
SETUP = """() => {
  document.documentElement.style.zoom = 1.5;
  document.head.insertAdjacentHTML('beforeend', `<style>
    .picker, .stage { height: 590px !important; } html { scroll-behavior: smooth; }
    #cap { position: fixed; left: 0; right: 0; bottom: 0; background: #16202b; color: #fff; z-index: 9;
           font-size: 22px; font-weight: 600; text-align: center; padding: 14px 24px; min-height: 62px; }
    #cur { position: fixed; width: 20px; height: 20px; border-radius: 50%; background: #16202baa;
           border: 2px solid #fff; z-index: 10; left: 760px; top: 420px; margin: -10px 0 0 -10px;
           transition: left .7s ease, top .7s ease; }
  </style>`);
  document.body.insertAdjacentHTML('beforeend', '<div id="cap"></div><div id="cur"></div>');
}"""


def say(page: Page, text: str, seconds: float) -> None:
    page.evaluate("t => document.getElementById('cap').textContent = t", text)
    page.wait_for_timeout(int(seconds * 1000))


def click(page: Page, selector: str, index: int = 0) -> None:
    target = page.locator(selector).nth(index)
    target.evaluate("""node => { const r = node.getBoundingClientRect(), c = document.getElementById('cur'), z = 1.5;
        c.style.left = (r.left + Math.min(r.width / 2, 260)) / z + 'px';
        c.style.top = (r.top + r.height / 2) / z + 'px'; }""")
    page.wait_for_timeout(850)
    target.evaluate("node => node.click()")


def scroll_to(page: Page, selector: str) -> None:
    page.locator(selector).first.evaluate("node => node.scrollIntoView({block: 'start'})")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    chrome = next(Path.home().glob("AppData/Local/ms-playwright/chromium-*/chrome-win*/chrome.exe"), None)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=str(chrome) if chrome else None)
        size = {"width": 1920, "height": 1080}
        context = browser.new_context(viewport=size, record_video_dir=tmp, record_video_size=size)
        page = context.new_page()
        page.goto(Path("docs/index.html").resolve().as_uri(), wait_until="networkidle")
        page.evaluate(SETUP)
        click(page, "input[value=never]")
        say(page, "I ask an AI: what was our revenue in November 2017?", 3.5)
        scroll_to(page, ".app")
        say(page, "It answers right away: R$1.01 million.", 4)
        say(page, "But “revenue” has three meanings here, and three right answers.", 5)
        click(page, "input[value=asks]")
        say(page, "My engine tries every meaning. The answers differ, so it asks.", 4.5)
        click(page, ".options button", 2)
        page.locator("#answer").evaluate("node => node.scrollIntoView({block: 'center'})")
        say(page, "I meant the money customers paid: R$1.19 million.", 5)
        scroll_to(page, ".results")
        say(page, "Tested on 60 held-back questions, with and without asking.", 4)
        say(page, "Ambiguous questions, averaged over every meaning: 43.8% → 82.6%", 5)
        say(page, "It still makes mistakes. They’re all on the page.", 3.5)
        video = page.video
        context.close()
        webm = video.path()
        ff = ["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.8", "-i", str(webm)]
        x264 = ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        subprocess.run([*ff, *x264, str(OUT / "demo.mp4")], check=True)
        gif = "fps=8,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none"
        subprocess.run([*ff, "-t", "27", "-vf", gif, str(OUT / "demo.gif")], check=True)
        browser.close()
    for file in sorted(OUT.iterdir()):
        print(file.as_posix(), f"{file.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
