# Backup and recovery

The named Docker volume holds the journal and a separate password verifier. A volume is persistence, not an independent backup. Choose a schedule you can live with, keep several generations and encrypt copies kept away from the host. There is no scheduled upload.

## Take a consistent snapshot

After the first saved entry, run this from the installation directory in a POSIX shell. Pick a new filename every time. The helper uses the SQLite online backup API, checks the schema, integrity and revision history, then streams only the SQLite file. The server can stay up. Leave room in the volume for a temporary copy.

```sh
(
  set -eC
  umask 077
  file="daily-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
  docker compose exec -T app python -m journal backup > "$file"
  test -s "$file"
  echo "Snapshot written to $file"
)
```

The file is **plaintext**. Move it to protected storage outside the checkout. Require a successful exit and a successful restore drill before trusting it. Discard partial output after errors. An empty history is rejected. A journal with cleared entries still has history. Snapshots include all reflection revisions. The reflections build also validates and upgrades v1.0.0 snapshots on restore into an empty volume, leaving the original snapshot intact. External validators must support schema 3 and the reflections table. The snapshot excludes credentials and timezone settings. Record the timezone separately. Browser exports are for reading and portability, not for the restore command.

## Restore privately

Use only your own trusted snapshot. A restore always needs a **new, empty volume**. Keep the original project and volume intact. These commands use an independent Compose project named `daily-recovery` and a separate loopback port. Choose an unused name and port for each rehearsal. Run each step only if the previous one succeeded.

```sh
docker compose build
docker compose -p daily-recovery run --rm -T app restore < /private/path/to/snapshot.sqlite3
docker compose -p daily-recovery run --rm app password
docker compose -p daily-recovery run --rm app verify
DAILY_PORT=8010 DAILY_ORIGIN=http://127.0.0.1:8010 docker compose -p daily-recovery up -d
```

Open http://127.0.0.1:8010 on the host. Verify multiple dates, ordered bullets, ratings, cleared days and an older revision. Check the timezone. Test two backup generations periodically. Stop the rehearsal with `docker compose -p daily-recovery down`. Its volume remains private data. Manage it as carefully as your original.

For a real recovery freeze editing first. Compare the restored state with any later records in the original. Keep the newer records and the original volume until you are satisfied. To use the restored project, stop the old listener and run `docker compose -p daily-recovery up -d` with your normal settings. Keep using that project name for future operations, for example by setting `COMPOSE_PROJECT_NAME=daily-recovery` in its own installation directory.
