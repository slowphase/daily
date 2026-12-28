# Security

daily. is for one person on a trusted host. Host administrators have access to all files. Use an updated Docker installation, a strong unique passphrase and trusted HTTPS for access beyond the host. Prefer a private network. Apply security updates to the OS and reverse proxy too.

The local password verifier uses salted scrypt with N=131072, r=8 and p=1. One process limits concurrent password checks and allows five failed attempts per minute across the installation. A public attacker could temporarily block sign-in. Use additional rate limiting at the edge if exposing the service.

Random opaque sessions are held in memory for up to seven days. Restarting invalidates them. Cookies are HttpOnly and SameSite Strict, with Secure enabled on HTTPS. The HTTP exception is for loopback trials only. Use a dedicated hostname. The application checks Host, Origin and a same-origin request header. The sign-in shell and static assets are public. Journal endpoints, history, exports and database readiness require authentication. The Compose health check only tests the local listener.

## Reporting

Use GitHub's private vulnerability reporting option if available. Otherwise open a minimal issue requesting a private channel without disclosing sensitive details. Never attach real entries, screenshots of your journal, credentials, cookies, databases, backups or unredacted logs. Include the release version and a fictional reproduction privately. Maintenance is best effort for the latest release.
