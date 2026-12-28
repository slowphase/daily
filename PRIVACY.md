# What daily. remembers

Your installation stores journal dates, ordered bullets, optional reflections, ratings, timestamps and all saved revisions in SQLite. Your password verifier is kept separately. The application makes no calls to a hosted account, analytics platform, AI service or third-party content server. Your browser talks to your installation. Docker needs network access to fetch dependencies during a build.

**Clearing a day removes it from the archive and trends. Its previous revisions remain readable.** Restoring appends a revision. JSON includes the full history. Markdown includes the latest state. Downloads, the database and snapshots are plaintext. Protect storage with disk encryption and private permissions. Anyone with sufficient control of the host can read the data or reset the password.

The application uses an HttpOnly session cookie. Open tabs can hold a plaintext draft in session storage until a save is confirmed. Closing a tab, resetting credentials or clearing storage may lose unsaved changes. Wait for ✓ Saved in every tab before signing out. Use a private browser profile on shared devices. Lock your screen when away. Signing out cannot remove exports, screenshots, older backups or copies retained by your device.

Journal responses request private, no-store caching. No service worker caches entries. Archive search uses a POST body. Dates occur in request paths. The supplied server disables access logs. A proxy, browser extension, keyboard or host backup tool can still observe data. Review those settings yourself.
