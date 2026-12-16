"""Dev-only: screenshot every page and time the app. The app never imports this file.

Run from the project folder:  python scripts/shoot.py --label baseline
Starts Streamlit on port 8599, drives headless Edge or Chrome over the DevTools protocol (using websockets, which
Streamlit already installs) and writes to shots/<label>/: <page>-<width>.png, console.txt and timing.txt (seconds).
"""
import argparse
import asyncio
import base64
import contextlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[1]
PORT = 8599
URL = f"http://127.0.0.1:{PORT}/"
PAGES = ["race-card", "race-replay", "data", "models", "mean-race", "volatility-race", "method", "beat-the-model"]
SIZES = [(1440, 900), (390, 844)]  # CSS pixels
SETTLE = 2  # extra seconds after the app stops running
TIMEOUT = 120  # seconds
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]
# True once the script has finished and everything it drew is in place
IDLE_JS = """(() => {
  const app = document.querySelector('[data-testid="stApp"]');
  return !!app && app.dataset.testScriptState === 'notRunning'
    && !!document.querySelector('[data-testid="stMain"] h1')
    && !document.querySelector('[data-stale="true"], [data-testid="stSpinner"]');
})()"""
# Streamlit scrolls inside its own container, so a full page needs the window made this much taller
EXTRA_JS = """Math.max(0, ...[...document.querySelectorAll('[data-testid="stMain"], [data-testid="stApp"], html')]
  .map(e => e.scrollHeight - e.clientHeight))"""


def launch(profile):
    """Start headless Edge or Chrome with an empty profile, on a free debugging port."""
    exe = next((p for p in BROWSERS if Path(p).exists()), None)
    if exe is None:
        raise SystemExit("No Edge or Chrome found.")
    command = [exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={profile}",
               "--no-first-run", "--hide-scrollbars", "about:blank"]
    return subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tab_address(port):
    """The websocket address of the browser's one tab."""
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
    return next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"]


class Browser:
    """One headless browser tab, driven over the DevTools protocol."""

    def __init__(self, errors):
        self.count, self.errors, self.where = 0, errors, "start"

    async def start(self):
        self.profile = tempfile.mkdtemp(prefix="shoot-")
        self.process = launch(self.profile)
        port_file = Path(self.profile) / "DevToolsActivePort"
        await wait_for(lambda: port_file.exists() and port_file.read_text().strip())
        port = port_file.read_text().split()[0]
        self.socket = await websockets.connect(tab_address(port), max_size=None, max_queue=None)
        for domain in ("Runtime", "Page", "Log"):
            await self.send(f"{domain}.enable")

    async def send(self, method, **params):
        """Send one command and return its result, noting any console errors that arrive first."""
        self.count += 1
        await self.socket.send(json.dumps({"id": self.count, "method": method, "params": params}))
        while True:
            reply = json.loads(await asyncio.wait_for(self.socket.recv(), TIMEOUT))
            self._note(reply)
            if reply.get("id") == self.count:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply.get("result", {})

    def _note(self, message):
        method, params = message.get("method"), message.get("params", {})
        text = None
        if method == "Runtime.exceptionThrown":
            details = params["exceptionDetails"]
            text = details.get("exception", {}).get("description") or details.get("text")
        elif method == "Runtime.consoleAPICalled" and params["type"] == "error":
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in params["args"])
        elif method == "Log.entryAdded" and params["entry"]["level"] == "error":
            text = f"{params['entry']['text']} {params['entry'].get('url', '')}"
        if text:
            self.errors.append(f"[{self.where}] {' '.join(text.split())[:400]}")

    async def js(self, expression):
        result = await self.send("Runtime.evaluate", expression=expression, returnByValue=True)
        return result["result"].get("value")

    async def until(self, expression):
        """Wait until the JavaScript expression is true."""
        end = time.monotonic() + TIMEOUT
        while not await self.js(expression):
            if time.monotonic() > end:
                raise TimeoutError(f"[{self.where}] timed out waiting for the app")
            await asyncio.sleep(0.05)

    async def resize(self, width, height):
        await self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1,
                        mobile=width < 600)

    async def stop(self):
        try:
            await self.send("Browser.close")
            self.process.wait(10)
        finally:
            if self.process.poll() is None:
                self.process.kill()
            shutil.rmtree(self.profile, ignore_errors=True)


@contextlib.asynccontextmanager
async def browser_tab(errors):
    """A fresh headless browser, closed afterwards. Console errors are added to the errors list."""
    browser = Browser(errors)
    await browser.start()
    try:
        yield browser
    finally:
        await browser.stop()


async def wait_for(ready):
    """Poll ready() until it returns something true."""
    end = time.monotonic() + TIMEOUT
    while not ready():
        if time.monotonic() > end:
            raise TimeoutError("timed out while starting up")
        await asyncio.sleep(0.05)


def port_open():
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", PORT)) == 0


def healthy():
    try:
        return urllib.request.urlopen(f"{URL}_stcore/health", timeout=2).status == 200
    except OSError:
        return False


def start_app(log):
    """Start Streamlit headless. On Windows it gets its own process group so it can be asked to stop."""
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    command = [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(PORT),
               "--server.headless", "true", "--browser.gatherUsageStats", "false"]
    return subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)


def stop_app(app):
    app.send_signal(signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGTERM)
    try:
        app.wait(15)
    except subprocess.TimeoutExpired:
        app.kill()
        app.wait(5)
    if port_open():
        print(f"Warning: something is still listening on port {PORT}.")


async def timings(browser, started):
    """Seconds from launching Streamlit to the Race card, then from picking the 5-day horizon to its rerun."""
    browser.where = "timing"
    await browser.resize(*SIZES[0])
    await browser.send("Page.navigate", url=URL)
    await browser.until(IDLE_JS)
    cold = time.monotonic() - started
    await asyncio.sleep(SETTLE)
    clicked = time.monotonic()
    await browser.js("""[...document.querySelectorAll('[data-testid="stSidebar"] :is(label, button)')]
        .find(control => control.innerText.trim() === '5 days').click()""")
    await browser.until("document.querySelector('[data-testid=\"stMain\"]').innerText.includes('5 days ahead')")
    await browser.until(IDLE_JS)
    rerun = time.monotonic() - clicked
    return f"cold_start_seconds {cold:.2f}\nrerun_after_horizon_change_seconds {rerun:.2f}\n"


async def shoot(browser, page, width, height, folder):
    """Open a page in a fresh session and save the whole of it as one PNG."""
    browser.where = f"{page}-{width}"
    await browser.resize(width, height)
    await browser.send("Page.navigate", url="about:blank")
    await browser.send("Page.navigate", url=URL if page == PAGES[0] else URL + page)
    await browser.until(IDLE_JS)
    await asyncio.sleep(SETTLE)
    for _ in range(3):  # the page can grow while its charts redraw, so measure again
        extra = await browser.js(EXTRA_JS)
        if not extra:
            break
        height += int(extra)
        await browser.resize(width, height)
        await asyncio.sleep(SETTLE)  # let the charts redraw
        await browser.until(IDLE_JS)
    if await browser.js("!!document.querySelector('[data-testid=\"stException\"]')"):
        browser.errors.append(f"[{browser.where}] the page shows a Python exception")
    image = await browser.send("Page.captureScreenshot", format="png", optimizeForSpeed=True)
    (folder / f"{browser.where}.png").write_bytes(base64.b64decode(image["data"]))
    print(f"saved {browser.where}.png")


async def run(folder, app, started):
    """Time the app, then screenshot every page at every size."""
    await wait_for(lambda: app.poll() is not None or healthy())
    if app.poll() is not None:
        raise SystemExit(f"Streamlit stopped early, see {folder / 'server.log'}")
    errors = []
    try:
        async with browser_tab(errors) as browser:
            (folder / "timing.txt").write_text(await timings(browser, started), encoding="utf-8")
        for width, height in SIZES:
            for page in PAGES:
                async with browser_tab(errors) as browser:  # a reused browser gets slower with every capture
                    await shoot(browser, page, width, height, folder)
    finally:
        text = "\n".join(errors) or "no console errors"
        (folder / "console.txt").write_text(text + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Screenshot and time the app.")
    parser.add_argument("--label", required=True, help="folder name under shots/, e.g. baseline")
    folder = ROOT / "shots" / parser.parse_args().label
    if port_open():
        raise SystemExit(f"Port {PORT} is already in use. Stop that server first.")
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "server.log").open("w") as log:
        started = time.monotonic()  # the browser start is included in the cold-start time
        app = start_app(log)
        try:
            asyncio.run(run(folder, app, started))
        finally:
            stop_app(app)
    print((folder / "timing.txt").read_text(), (folder / "console.txt").read_text(), sep="")


if __name__ == "__main__":
    main()
