# Development

Use Python 3.13 on Linux or macOS with SQLite supporting STRICT tables, JSON checks and trusted_schema off. The Docker build uses Debian trixie. An older system SQLite may reject the JSON constraints. Use the image instead of relaxing validation.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m playwright install chromium webkit
python -m tests.browser
```

On macOS the browser suite uses installed Google Chrome alongside Playwright WebKit. On Linux install browser system dependencies with Playwright's --with-deps option. Browser tests use disposable loopback databases. Pass --screenshots to regenerate the six README images from fictional fixtures. CI runs the Compose drill only on an isolated runner with disposable projects.

## Layout

* `journal/db.py` owns schema version 2, calendar arithmetic, validation and revision-checked writes. SQLite stores date labels and UTC timestamps.
* `journal/app.py` mounts the single-owner journal routes and static shell. This internal function expects an authenticated host. Never expose it directly.
* `journal/auth.py` constructs the public application with password and session enforcement. There is no anonymous deployment mode.
* `journal/__main__.py` handles first use, password reset, verification and consistent snapshots. Run one worker per volume.
* `journal/static/` contains the UI and icons. No frontend build is needed.

The UI waits 550 ms after an edit, submits the expected revision and only marks the entry saved after confirmation. The server rejects stale writes with HTTP 409. Journal writes are limited to 2 MiB per JSON request. Keep the editor, session recovery and safe text rendering covered when changing the interface.

Before releasing, review pinned dependencies, third-party notices and the image base. Check new, upgraded and restored volumes separately. Keep personal data and configuration out of fixtures and build contexts.
