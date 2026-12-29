# Install daily.

Use a current Docker Engine (28 or newer) with Compose v2, or current Docker Desktop with Linux containers. Start with a local disk, a free port 8000 and at least 512 MiB of available memory. The first build downloads the Python base image and pinned packages. Normal use needs no internet connection to a vendor service.

## First start

Download and extract the [release](https://github.com/slowphase/daily/releases/tag/v1.1.2), or clone the tag below. Keep the same directory name for upgrades. Compose uses it to identify your volume.

```sh
git clone --branch v1.1.2 https://github.com/slowphase/daily.git
cd daily
```

### Timezone

Optionally copy `.env.example` to `.env` beside `docker-compose.yml`. Choose your IANA timezone, for example `DAILY_TIMEZONE=Europe/Paris` or `DAILY_TIMEZONE=America/Toronto`. The default is UTC. Your journal uses this zone even when you travel. Changing it affects today's date and displayed times. Existing dates stay fixed. If you move the clock back a day, a later entry becomes editable again when that day arrives.

### Initialise once

```sh
docker compose build
docker compose run --rm app init
docker compose up -d
docker compose ps
```

Set a unique 15–512 character passphrase at the hidden prompt and save it in your password manager. There is no default login or web-based enrolment. Open **http://localhost:8000** on the Docker host. Use that exact hostname. An empty journal is normal. Write a test bullet, wait for ✓ Saved, reload and try the [recovery drill](BACKUP.md). Use a disposable project if you want a test entry to leave no history.

| Setting | Default | When to change |
|---|---|---|
| DAILY_TIMEZONE | UTC | Set the journal's calendar zone. |
| DAILY_PORT | 8000 | If the host port is busy. The container always uses 8000. |
| DAILY_ORIGIN | http://localhost:8000 | Set the exact browser origin, including a non-default port. No path or trailing slash. |

After editing `.env`, run `docker compose up -d`. For a local port change, update both port and origin. A 403 usually means the browser address, proxy Host header or origin differs from this configuration. Startup refuses missing or invalid data. Check your Compose project, volume and permissions before attempting recovery. Never initialise another journal to fix a missing one.

## Phone and remote access

The default binding is limited to the Docker host. For another device, use a trusted HTTPS reverse proxy on the host. Keep the journal on its own hostname. Private network access is preferable. Do not publish the plain HTTP listener on your LAN or the internet.

For example, point a hostname you control at a host running Caddy. Configure DNS, firewall access and a trusted certificate for that hostname. Set `DAILY_ORIGIN=https://journal.example.org` in `.env`, substituting your real address, and recreate the app with `docker compose up -d`. A host-installed Caddy can use this Caddyfile block with the same hostname.

```caddy
journal.example.org {
    reverse_proxy 127.0.0.1:8000
}
```

Keep the original Host and Origin headers. A proxy running in a separate container needs its own network configuration because its loopback address belongs to that container. Never trust arbitrary identity headers. Avoid logging request bodies, cookies or private URL paths. Verify a private browsing window shows the sign-in screen and cannot open `/export/json` before login.

On iPhone open the HTTPS site in Safari, sign in and choose Share → Add to Home Screen. Enable Open as Web App if offered. On Android use the browser's installation menu. You may need to sign in separately on the Home Screen. The app requires the server to save and load entries.

## Change a forgotten passphrase

Stop the web process first. The command requires control of the Docker host. It keeps your journal intact and invalidates sessions. Save drafts in every tab before changing credentials.

```sh
docker compose stop app
docker compose run --rm app password
docker compose up -d
```

## Upgrading an existing v1.0.0 journal for reflections

These steps apply to the move from v1.0.0 to v1.1.2. Fresh installations already use the new schema. Wait for saved edits, close all tabs, record the current project name and make a verified backup with the old release. If the journal has never been used, keep a private copy of the stopped volume instead. Preserve your existing settings and project name.

After checking out v1.1.2 in the same directory, run one step at a time. Stop on any error.

```sh
docker compose stop app
docker compose build
docker compose run --rm app upgrade
docker compose run --rm app verify
docker compose up -d
```

The offline upgrade validates the database and adds a revision-linked reflections table in a single transaction. It can be repeated. Reopen the site in a fresh tab, check earlier entries and history, and test a new backup. Version 1.0.0 cannot open schema 3. If you need to go back before resuming edits, restore the verified pre-upgrade copy in a separate project with the old release. If you have written anything since the upgrade, preserve the newer volume and reconcile those edits before switching. Never downgrade the live file in place.

## Update

To update from v1.1.0 or v1.1.1 to v1.1.2, follow the steps below. All three versions use schema 3. Skip the reflections migration and keep your existing volume and settings.

1. Wait for saved edits in all tabs. Record your installed tag, Compose directory and settings. Make and verify a [current backup](BACKUP.md).
2. Read the target release notes. For a Git checkout run `git fetch --tags` and `git switch --detach TAG` with the actual tag. For a downloaded release replace the application files in the same directory, preserving `.env` and the project name.
3. Run `docker compose build --pull`, then `docker compose up -d`. Check `docker compose ps`, sign in again and confirm recent entries and history.
4. If the schema remains compatible, check out the previous tag and rebuild against the **current volume**. If the schema changed, keep both generations and follow the release-specific migration guide. Never restore an older snapshot over later writing.

The application does not auto-migrate an unknown schema. Never run `docker compose down -v` on a journal you want to keep.
