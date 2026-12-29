"""Run with python -m tests.browser. --screenshots writes only synthetic surfaces."""

import random
import secrets
import socket
import sys
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import uvicorn
from playwright.sync_api import expect, sync_playwright

from journal import db
from journal.app import Edit
from journal.auth import application, derive

password = secrets.token_urlsafe(28)
zone = ZoneInfo("Europe/Paris")
samples = [
    [
        "The first peaches of summer at the market.",
        "Tried sketching the old lighthouse from the pier.",
        "Tea on the balcony while the sky turned pink.",
    ],
    [
        "A slow start. Finished the last chapter on the train.",
        "Made enough soup for tomorrow.",
    ],
    ["Rain against the kitchen window.", "Found a new route through the park."],
    ["Baked a loaf with a surprisingly good crust.", "A long call with an old friend."],
    ["The tide was out this morning.", "Planted basil in the blue pot."],
    ["Put a record on and sorted the bookshelf."],
]


def seed(path):
    db.migrate(path, True)
    rng = random.Random(17)
    for i in range(110):
        if i > 6 and rng.random() < 0.15:
            continue
        ratings = (
            [4, 3, 5]
            if i == 0
            else rng.choices([None, 1, 2, 3, 4, 5], weights=[2, 1, 3, 5, 8, 6], k=3)
        )
        db.save(
            path,
            str(db.today(zone) - timedelta(days=i)),
            Edit(t=samples[i % 6], r=ratings, revision=0),
        )


def signin(p):
    p.locator("#pass").fill(password)
    p.locator("#signin button").click()
    p.wait_for_selector(".writing textarea")


def ready(p, url):
    p.goto(url)
    signin(p)


def surfaces(browser, url, engine):
    for label, width, height in [
        ("desktop", 1280, 720),
        ("mobile", 390, 844),
        ("tablet", 768, 1024),
        ("small", 320, 720),
    ]:
        p = browser.new_page(
            viewport=dict(width=width, height=height),
            device_scale_factor=2,
            timezone_id="America/Los_Angeles",
            has_touch=width < 1000,
            is_mobile=width < 1000,
        )
        p.set_default_timeout(7000)
        ready(p, url)
        assert p.evaluate("""async () => {
          const manifest = document.querySelector('link[rel=manifest]').href
          const data=await (await fetch(manifest)).json()
          for(const [src,size] of [[document.querySelector('link[rel=apple-touch-icon]').href,180],
             ...data.icons.map(i=>[new URL(i.src,manifest),parseInt(i.sizes)])]){
             const img=new Image(); img.src=src; await img.decode()
             if(img.naturalWidth!==size || img.naturalHeight!==size)return false
          }
          return data.display==='standalone'
        }""")
        for i, name in enumerate(["today", "trends", "archive"]):
            if i:
                p.locator("nav button").nth(i).click()
                p.wait_for_selector(".map" if i == 1 else ".entry")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if (
                "--screenshots" in sys.argv
                and engine == "webkit"
                and label in ("desktop", "mobile")
            ):
                p.screenshot(
                    path=f"docs/assets/{label}-{name}.png", full_page=name == "trends"
                )
            if i == 1:
                colours = ["rgb(201, 104, 104)", "rgb(217, 132, 80)", "rgb(229, 216, 120)",
                           "rgb(114, 181, 128)", "rgb(87, 155, 196)"]
                assert p.locator(".legend b").evaluate_all(
                    "els => els.map(el => getComputedStyle(el).backgroundColor)"
                ) == colours * 3
                expect(p.locator(".map button")).to_have_count(270)
                p.get_by_text("365 days").click()
                expect(p.locator(".map button")).to_have_count(1095)
                assert p.locator(".maps").first.evaluate(
                    "e=>e.scrollWidth-e.scrollLeft-e.clientWidth<2"
                )
            if i == 2:
                p.locator(".more").click()
                expect(p.locator(".entry")).to_have_count(20)
                p.locator("input[type=search]").fill("fictional-missing-word")
                expect(p.locator(".archive")).to_have_text("No matching entries")
                assert p.url == url
        p.close()
        print(engine, label, "passed", flush=True)


def interactions(browser, url, engine):
    p = browser.new_page()
    p.set_default_timeout(6000)
    ready(p, url)
    a = p.locator("textarea").first
    a.fill("One🌱two")
    a.evaluate("el => el.setSelectionRange(el.value.length,el.value.length)")
    for _ in range(3):
        a.press("ArrowLeft")
    a.press("Enter")
    expect(p.locator("textarea").nth(1)).to_have_value("two")
    p.keyboard.press("Backspace")
    expect(a).to_have_value("One🌱two")
    a.evaluate("el => el.setSelectionRange(el.value.length,el.value.length)")
    a.press("Shift+Enter")
    p.keyboard.insert_text("next")
    expect(a).to_have_value("One🌱two\nnext")
    p.locator('[data-metric="0"][data-rating="4"]').click()
    expect(p.locator("#status")).to_have_text("✓ Saved")
    p.reload()
    expect(a).to_have_value("One🌱two\nnext")
    expect(p.locator('[data-metric="0"][aria-pressed=true]')).to_have_count(0)
    other = browser.new_page()
    ready(other, url)
    a.fill("updated")
    expect(p.locator("#status")).to_have_text("✓ Saved")
    other.locator("textarea").first.fill("different")
    other.get_by_text("Review", exact=True).click(timeout=5000)
    expect(other.locator("dialog")).to_contain_text("updated")
    other.get_by_text("Save my draft as a new revision").click()
    expect(other.locator("#status")).to_have_text("✓ Saved")
    other.close()
    p.reload()
    expect(a).to_have_value("different")

    def offline(route):
        if route.request.method == "PUT":
            route.abort()
        else:
            route.continue_()

    p.route("**/entry/*", offline)
    a.fill("unsent")
    p.get_by_text("Trends", exact=True).click()
    expect(p.locator("#status")).to_have_text("Save failed")
    expect(a).to_have_value("unsent")

    p.unroute("**/entry/*")
    p.reload()
    expect(a).to_have_value("unsent")
    expect(p.locator("#status")).to_have_text("✓ Saved")
    p.locator("#history").click()
    p.get_by_text("Restore as new revision").first.click()
    expect(a).to_have_value("different")
    expect(p.locator("#status")).to_have_text("✓ Saved")
    p.locator('[aria-label="Previous week"]').click()
    expect(p.locator(".sel")).to_have_attribute("data-date", "-7")
    a.fill("x" * 7000)
    assert a.evaluate("e=>e.scrollHeight<=e.clientHeight+1")
    p.locator("button.logo").click()
    expect(p.locator(".sel")).to_have_attribute("data-date", "0")
    p.get_by_text("Trends", exact=True).click()
    p.locator(".map button").first.click()
    expect(p.locator(".sel")).to_have_attribute("data-date", "-89")
    p.locator("button.logo").click()
    expect(p.locator(".sel")).to_have_attribute("data-date", "0")
    p.context.clear_cookies()
    p.locator("textarea").first.fill("Recover this draft")
    expect(p.locator("#pass")).to_be_visible()
    signin(p)
    expect(p.locator("#status")).to_have_text("✓ Saved")
    p.reload()
    expect(p.locator("textarea").first).to_have_value("Recover this draft")
    p.locator("#logout").click()
    expect(p.locator("#pass")).to_be_visible()
    p.close()
    phone = browser.new_page(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    ready(phone, url)
    phone.locator("#add").tap()
    last = phone.locator(".writing textarea").last
    last.fill("Mobile🌿")
    count = phone.locator(".writing textarea").count()
    last.evaluate(
        """e=>{e.setSelectionRange(3,3);e.dispatchEvent(new InputEvent("beforeinput",{inputType:"insertLineBreak",cancelable:true}))}"""
    )
    expect(phone.locator(".writing textarea")).to_have_count(count + 1)
    last.evaluate(
        """e=>e.dispatchEvent(new InputEvent("beforeinput",{inputType:"deleteContentBackward",cancelable:true}))"""
    )
    expect(last).to_have_value("Mobile🌿")
    phone.locator('[data-metric="1"][data-rating="5"]').tap()
    expect(phone.locator("#status")).to_have_text("✓ Saved")
    phone.locator("nav button").last.tap()
    phone.locator(".entry").first.tap()
    expect(phone.locator(".writing textarea").last).to_have_value("Mobile🌿")
    phone.close()
    print(engine, "editing, recovery and navigation passed", flush=True)


def reflections(browser, url, engine):
    # A different viewport per tab also exercises optimistic conflict resolution.
    p = browser.new_page(viewport={"width": 1280, "height": 720})
    other = browser.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    for page in (p, other):
        ready(page, url)
        expect(page.locator(".note")).to_have_count(0)
        page.get_by_text("Add a reflection").click()
        expect(page.locator(".note")).to_be_focused()
        expect(page.locator(".note")).to_have_attribute(
            "placeholder", "Anything else on your mind?"
        )
    note = p.locator(".note")
    toggle = p.locator(".reflect")
    text = "Two quiet minutes. 🌙\nA little longer than I expected."
    note.fill(text.split("\n")[0])
    note.press("End")
    note.press("Enter")
    note.press("End")
    p.keyboard.insert_text(text.split("\n")[1])
    expect(note).to_have_value(text)
    toggle.click()
    expect(toggle).to_have_text("Show reflection")
    expect(p.locator("#status")).to_have_text("✓ Saved")
    p.reload()
    expect(note).to_have_value(text)
    mobile = other.locator(".note")
    mobile.fill("A different thought.")
    other.get_by_text("Review", exact=True).click(timeout=6000)
    expect(other.locator("dialog")).to_contain_text("Two quiet minutes.")
    other.get_by_text("Discard draft and use saved").click()
    expect(mobile).to_have_value(text)

    def interrupt(route):
        if route.request.method == "PUT":
            route.abort()
        else:
            route.continue_()

    other.route("**/entry/*", interrupt)
    mobile.fill("The paper boats floated under the bridge. " * 14)
    assert mobile.evaluate("e=>e.scrollHeight <= e.clientHeight+1")
    other.locator("nav button").last.tap()
    expect(other.locator("#status")).to_have_text("Save failed")
    other.unroute("**/entry/*")
    other.reload()
    expect(mobile).to_have_value("The paper boats floated under the bridge. " * 14)
    expect(other.locator("#status")).to_have_text("✓ Saved")
    other.locator("nav button").last.tap()
    excerpt = other.locator(".entry .excerpt")
    expect(excerpt).to_have_count(1)
    assert excerpt.evaluate(
        "e=>e.scrollHeight>e.clientHeight && e.clientHeight<=2*parseFloat(getComputedStyle(e).lineHeight)+1"
    )
    other.locator("input[type=search]").fill("paper boats")
    expect(other.locator(".entry")).to_have_count(1)
    excerpt.tap()
    expect(mobile).to_be_visible()
    mobile.fill("")
    expect(other.locator("#status")).to_have_text("✓ Saved")
    other.locator("nav button").last.tap()
    expect(other.locator(".entry")).to_have_count(10)
    expect(excerpt).to_have_count(0)
    other.locator(".entry").first.tap()
    expect(other.locator(".reflect")).to_have_text("Add a reflection")
    other.locator("#history").tap()
    other.get_by_text("Restore as new revision").first.tap()
    expect(mobile).to_have_value("The paper boats floated under the bridge. " * 14)
    expect(other.locator("#status")).to_have_text("✓ Saved")
    p.close()
    other.close()
    print(
        engine, "reflections, conflict, draft, archive and history passed", flush=True
    )


def run():
    with sync_playwright() as pw:
        for engine in ["webkit", "chromium"]:
            with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
                path = Path(tmp) / "test.sqlite3"
                seed(path)
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
                origin = f"http://127.0.0.1:{port}"
                salt = secrets.token_hex(16)
                account = dict(salt=salt, hash=derive(password, salt), instance="test")
                app = application(path, origin, zone, account)
                server = uvicorn.Server(
                    uvicorn.Config(app, access_log=False, log_level="warning")
                )
                thread = threading.Thread(
                    target=server.run, kwargs={"sockets": [sock]}, daemon=True
                )
                thread.start()
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(0.05)
                browser = getattr(pw, engine).launch(
                    **(
                        {"channel": "chrome"}
                        if engine == "chromium" and sys.platform == "darwin"
                        else {}
                    )
                )
                try:
                    surfaces(browser, origin + "/", engine)
                    interactions(browser, origin + "/", engine)
                    reflections(browser, origin + "/", engine)
                finally:
                    browser.close()
                    server.should_exit = True
                    thread.join(5)


if __name__ == "__main__":
    run()
