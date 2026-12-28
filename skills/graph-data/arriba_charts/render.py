"""Render SVGs to PNGs at their own size with headless Chrome, to look one over.

    render-svg [--dark] FILE.svg...
    python3 arriba_charts/render.py [--dark] FILE.svg...

Prints the path of each PNG, written to the temp folder.
"""

import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

BROWSERS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
            "msedge",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def size(svg):
    """Width and height from the attributes of the root element."""
    root = re.search(r"<svg\b[^>]*>", svg.read_text(encoding="utf-8"))
    found = [re.search(rf'\s{name}="([\d.]+)', root[0]) if root else None
             for name in ("width", "height")]
    if None in found:
        sys.exit(f"{svg}: no width and height on its <svg> element")
    return [round(float(m[1])) for m in found]


def main():
    parser = argparse.ArgumentParser(description="Render SVGs to PNGs with headless Chrome.")
    parser.add_argument("--dark", action="store_true", help="render the dark mode")
    parser.add_argument("files", nargs="+", type=pathlib.Path, metavar="FILE.svg")
    args = parser.parse_args()
    browser = next(filter(None, map(shutil.which, BROWSERS)), None)
    if not browser:
        sys.exit("No Chrome, Chromium, or Edge found")
    out = pathlib.Path(tempfile.mkdtemp(prefix="render-svg-"))
    for svg in args.files:
        width, height = size(svg)
        png = out / f"{svg.stem}{'-dark' if args.dark else ''}.png"
        profile = tempfile.mkdtemp(prefix="render-svg-profile-")
        run = subprocess.run(
            [browser, "--headless", "--disable-gpu", "--hide-scrollbars",
             f"--user-data-dir={profile}", f"--window-size={width},{height}",
             f"--blink-settings=preferredColorScheme={0 if args.dark else 1}",
             f"--screenshot={png}", svg.resolve().as_uri()],
            capture_output=True, text=True, timeout=60)
        shutil.rmtree(profile, ignore_errors=True)
        if not png.exists():
            sys.exit(f"{os.path.basename(browser)} drew nothing for {svg}:\n{run.stderr.strip()}")
        print(png)


if __name__ == "__main__":
    main()
