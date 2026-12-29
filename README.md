![daily. — A journal of your own.](docs/assets/daily-hero.png)

<p align="center">
  <a href="https://github.com/slowphase/daily/releases/latest"><img src="docs/assets/release.svg" alt="Release v1.1.2"></a>
  <a href="LICENSE"><img src="docs/assets/licence.svg" alt="MIT licence"></a>
  <a href="INSTALL.md"><img src="docs/assets/docker.svg" alt="Docker Compose"></a>
  <a href="#your-server-your-data"><img src="docs/assets/hosting.svg" alt="Self-hosted"></a>
</p>

**daily. is a quiet, self-hosted bullet journal for one person.** Write a few thoughts before bed. Check in with yourself if you feel like it. Come back to a day through a word, a date or a square of colour.

[Download v1.1.2](https://github.com/slowphase/daily/releases/tag/v1.1.2) · [Installation](INSTALL.md) · [Backup and recovery](BACKUP.md) · [Privacy](PRIVACY.md)

![Today on desktop, showing a fictional entry and three optional ratings](docs/assets/desktop-today.png)

## Three views

**Today** · Type one thought per bullet. Enter splits a line, Shift+Enter adds a line break and Backspace joins bullets. Select a day to edit it. Choose **Add a reflection** beside the bullet controls for longer thoughts. Hiding a reflection keeps the text. When you revisit the day, a saved reflection opens automatically. Mood, Energy and Calmness are optional. Tap a selected rating again to clear it. The same five colours follow each rating across all three views, from dusty red (1) through burnt orange, soft lemon and sage green to coastal blue (5).

**Trends** · Browse 30, 90 or 365 days. Each measure has its own calendar and average. Blank days stay blank. Select any square to open that date.

**Archive** · Search bullets and reflections or browse a month. Only entries with reflections include a short preview. Open an entry to keep writing or restore a previous version. Restoring creates a new revision so you can still go back.

| [Today](docs/assets/mobile-today.png) | [Trends](docs/assets/mobile-trends.png) | [Archive](docs/assets/mobile-archive.png) |
|:---:|:---:|:---:|
| ![Weekly selector and bullets](docs/assets/mobile-today.png) | ![Three calendar heatmaps](docs/assets/mobile-trends.png) | ![Search and monthly archive](docs/assets/mobile-archive.png) |

<details>
<summary>Desktop screenshots · Trends and Archive</summary>

![Trends on desktop](docs/assets/desktop-trends.png)

![Archive on desktop](docs/assets/desktop-archive.png)

</details>

All screenshots use fictional entries. A fresh installation starts empty.

## Getting started

Install Docker with Compose v2. On the computer where you want to run daily., use

```sh
git clone --branch v1.1.2 https://github.com/slowphase/daily.git
cd daily
docker compose build
docker compose run --rm app init
docker compose up -d
```

Choose a private passphrase when prompted. Open [localhost:8000](http://localhost:8000) on that computer. The default journal timezone is **UTC**. Set your [local timezone](INSTALL.md#timezone) before your first entry. For a phone or another computer, follow the [HTTPS instructions](INSTALL.md#phone-and-remote-access).

## Your server, your data

One Python container, one local SQLite journal and one owner. No external account, trackers, analytics, subscriptions or cloud services. The application serves its own scripts, artwork and icons. Text uses system fonts.

Edits save automatically. Wait for **✓ Saved** before closing. If two tabs edit the same day, review the conflict before saving another revision. Export the latest entries as Markdown or the complete history as JSON.

The journal and its exports are **plaintext** on disk. Clearing a day preserves its history. Keep your storage private and [test a backup](BACKUP.md) before relying on it. Home Screen installation requires a connection to your server.

## Development

Python 3.13, FastAPI, SQLite with JSON and STRICT support, and ordinary browser JavaScript. See [development and testing](docs/development.md), [security](SECURITY.md) and the [changelog](CHANGELOG.md).

## Licence

[MIT](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.txt) · Made by [slowphase](https://github.com/slowphase).
