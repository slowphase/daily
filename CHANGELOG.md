# Releases

## 1.1.2

- Softened the rating colours across check-ins, Trends and Archive. Burnt orange (2) and soft lemon (3) separate the middle ratings. Fern green (4) and lighter sky blue (5) are easier to tell apart in dense calendars.
- The five colours in order are `#C96868`, `#D98450`, `#E5D878`, `#52A568` and `#82BCF0`. Unrated days stay grey.
- Existing scores, entries and settings are unchanged. No migration is required from v1.1.0 or v1.1.1.

## 1.1.1

- Distinguish 4 (green) from 5 (blue) across check-ins, Trends and Archive. Ratings 1–5 now use `#D64545`, `#F08A3C`, `#F5D547`, `#5CC46A` and `#2F9BD6`. Unset days stay grey.
- Existing scores keep their original meaning. No migration or settings changes are needed from v1.1.0.

## 1.1.0

- Optional reflections on Today, with autosave, conflict review and revision history.
- Searchable two-line Archive previews only when a reflection contains text.
- JSON, Markdown and database backups include reflections. Existing installations require the [offline schema upgrade](INSTALL.md#upgrading-an-existing-v100-journal-for-reflections).

## 1.0.0

First public release of daily.

- Today, Trends and Archive in a responsive dark interface.
- Ordered bullets, three optional ratings, autosave, conflict review and revision history.
- Search, month filters, JSON and Markdown exports.
- Single-owner passphrase, configurable timezone and Home Screen icons.
- Docker Compose installation, persistent SQLite storage and verified snapshot commands.

The app requires a live server connection. It does not schedule or encrypt backups.
