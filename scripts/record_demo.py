"""Record the walkthrough video and the link-preview image from docs/index.html. Needs ffmpeg and Playwright:

uv run --no-project --with playwright python scripts/record_demo.py

The voice is AI: "Miles" from Fish Audio, model s3-pro, one clip per line in scripts/voice. Changed a line? Make its
clip again, or the caption and the voice will differ.
"""

import re
import subprocess
import tempfile
import time
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

PAGE = Path("docs/index.html")
OUT = Path("docs/media")
ZOOM = 1.25
VOICE = Path("scripts/voice")
PAUSE = 0.3  # seconds of quiet after each line
NARRATION = [  # line 1 is spoken in 1.mp3, and so on
    "Say you run a shop, and you ask: how many products did we sell in 2017?",
    "There are two right answers. You can count every item sold, or count each product once.",
    "Normally, an AI just guesses. Here, it counted every item sold.",
    "So I built one that asks. It works out both answers, sees they’re different, and asks which one you meant.",
    "I meant different products, so I get 17,273. The guess was almost three times that.",
    "And if every meaning gives the same answer, it doesn’t bother you. It just answers.",
    "I tested it on 24 questions like this one. Green means you got the number you meant.",
    "Guessing was right 43.8% of the time. Asking first was right 82.6% of the time.",
    "It still misses some, and every miss is on the page. Take a look.",
]
SETUP = """zoom => {
  document.documentElement.style.zoom = zoom;
  document.head.insertAdjacentHTML('beforeend', `<style>
    #rec-caption { position: fixed; left: 0; right: 0; bottom: 0; background: #1b1e22; color: #fff; z-index: 9;
           font-size: 23px; font-weight: 600; text-align: center; padding: 14px 24px; min-height: 64px; }
    #rec-cursor { position: fixed; width: 20px; height: 20px; border-radius: 50%; background: #1b1e22aa;
           border: 2px solid #fff; z-index: 10; left: 900px; top: 520px; margin: -10px 0 0 -10px;
           opacity: 0; pointer-events: none; transition: left .7s ease, top .7s ease, opacity .2s; }
    #rec-cover { position: fixed; inset: 0; background: #000; z-index: 11; }
  </style>`);
  document.body.insertAdjacentHTML('beforeend', 
    '<div id="rec-caption"></div><div id="rec-cursor"></div><div id="rec-cover"></div>');
}"""


def clip(line: int) -> Path:
    return VOICE / f"{line}.mp3"


def seconds(file: Path) -> float:
    probe = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(file)]
    return float(subprocess.run(probe, capture_output=True, text=True, check=True).stdout)


def say(page: Page, line: int) -> float:
    """Show one line of the narration for as long as its clip lasts. Returns the moment it started."""
    page.evaluate("t => document.getElementById('rec-caption').textContent = t", NARRATION[line - 1])
    started = time.monotonic()
    page.wait_for_timeout(int((seconds(clip(line)) + PAUSE) * 1000))
    return started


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


def walkthrough(page: Page) -> list[float]:
    """Play the demo. Returns when each line starts, in seconds from the moment the black cover goes away."""
    page.locator("#first .options input").first.evaluate("node => { node.click(); document.activeElement.blur(); }")
    page.wait_for_timeout(700)
    page.evaluate("""() => { document.getElementById('rec-cover').remove();
        document.querySelectorAll('.tally').forEach((row) => row.replaceWith(row.cloneNode(true))); }""")
    zero = time.monotonic()
    page.wait_for_timeout(300)
    starts = [say(page, 1), say(page, 2)]
    scroll_to(page, "#first .said")
    starts += [say(page, 3), say(page, 4)]
    click(page, "#first .options label", 1)
    if not page.locator("#first .options input").nth(1).is_checked():
        raise SystemExit("The click on the second option did not register")
    starts.append(say(page, 5))
    scroll_to(page, "section:has(#rules) h2")
    starts.append(say(page, 6))
    scroll_to(page, "#test h2")
    starts += [say(page, 7), say(page, 8), say(page, 9)]
    page.wait_for_timeout(1200)
    return [start - zero for start in starts]


def cover_end(video: Path) -> float:
    """Where the black cover ends in the recording: the zero that the voice is lined up with."""
    detect = ["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "blackdetect=d=0.2:pix_th=0.05", "-f", "null", "-"]
    log = subprocess.run(detect, capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"black_end:([\d.]+)", log)[0])


def encode(video: Path, starts: list[float]) -> None:
    """The video with the voice, and a silent GIF of the first part for the README."""
    ff = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(cover_end(video)), "-i", str(video)]
    lines = range(1, len(NARRATION) + 1)
    clips = [arg for line in lines for arg in ("-i", str(clip(line)))]
    placed = "".join(f"[{n}:a]adelay={int(starts[n - 1] * 1000)}:all=1[a{n}];" for n in lines)
    mixed = "".join(f"[a{n}]" for n in lines) + f"amix=inputs={len(NARRATION)}:normalize=0"
    voice = f"{placed}{mixed},loudnorm=I=-16:TP=-1.5,aresample=44100,apad[voice]"
    x264 = ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    end = str(starts[-1] + seconds(clip(len(NARRATION))) + 1)
    aac = ["-c:a", "aac", "-b:a", "128k", "-t", end]
    gif = "fps=8,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none"
    sound = ["-filter_complex", voice, "-map", "0:v", "-map", "[voice]"]
    jobs = [
        subprocess.Popen([*ff, *clips, *sound, *x264, *aac, str(OUT / "demo.mp4")]),
        subprocess.Popen([*ff, "-t", str(starts[5]), "-vf", gif, str(OUT / "demo.gif")]),
    ]
    if any([job.wait() for job in jobs]):
        raise SystemExit("ffmpeg failed")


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
        starts = walkthrough(page)
        video = page.video
        context.close()
        encode(Path(video.path()), starts)
        browser.close()
    print("Lines start at", " ".join(f"{start:.2f}" for start in starts))
    for file in sorted(OUT.iterdir()):
        print(file.as_posix(), f"{file.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
