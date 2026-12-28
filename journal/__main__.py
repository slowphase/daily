"""Console operations are local to the host. No web setup or recovery tokens."""

import argparse
import fcntl
import getpass
import json
import os
import secrets
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import uvicorn

from . import db
from .auth import application, check_origin, derive


def credentials():
    if not sys.stdin.isatty():
        raise ValueError("Use an interactive terminal")
    password = getpass.getpass("Choose a passphrase (15–512 characters): ")
    if not 15 <= len(password) <= 512 or not password.strip():
        raise ValueError("Use 15–512 characters")
    if getpass.getpass("Confirm passphrase: ") != password:
        raise ValueError("Passphrases differ")
    salt = secrets.token_hex(16)
    return dict(salt=salt, hash=derive(password, salt), instance=secrets.token_hex(16))


def write_account(root, account):
    tmp = root / (secrets.token_hex(16) + ".tmp")
    with tmp.open("x") as file:
        json.dump(account, file)
        file.flush()
        os.fsync(file.fileno())
    tmp.replace(root / "owner.json")


def copy_database(src, dest, *, require_data=False, restore=False):
    if not src.is_file() or src.is_symlink() or not src.stat().st_size:
        raise ValueError("Invalid source")
    with dest.open("xb"):
        pass
    try:
        with db.connect(src) as source, db.connect(dest, "rw") as target:
            source.backup(target)
            if restore:
                db.upgrade(target)
            db.validate(target, require_data=require_data)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


def initialise(root, account):
    if any(root.iterdir()):
        raise ValueError("Initialisation needs an empty volume")
    path = root / "journal.sqlite3"
    db.migrate(path, True)
    write_account(root, account)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(prog="daily")
    parser.add_argument(
        "command",
        choices=["init", "serve", "verify", "password", "backup", "restore", "upgrade"],
        nargs="?",
        default="serve",
    )
    command = parser.parse_args().command
    root = Path(os.environ.get("DAILY_DATA", "/data"))
    origin = os.environ.get("DAILY_ORIGIN", "http://localhost:8000")
    check_origin(origin)
    zone = ZoneInfo(os.environ.get("DAILY_TIMEZONE", "UTC"))
    path = root / "journal.sqlite3"
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Missing data directory")
    # Directory lock avoids creating a lockfile in an empty volume.
    fd = os.open(root, os.O_RDONLY)
    if command not in ("backup", "verify"):
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if command == "restore":
        if any(root.iterdir()) or sys.stdin.isatty():
            raise ValueError("Pipe a verified snapshot into a fresh, empty volume")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            src = Path(tmp) / "restore.sqlite3"
            with src.open("xb") as handle:
                shutil.copyfileobj(sys.stdin.buffer, handle)
            copy_database(src, path, require_data=True, restore=True)
        print("Restored. Set the passphrase with the password command before starting.")
        return
    if command == "init":
        if any(root.iterdir()):
            raise ValueError("Use a fresh, empty volume")
        initialise(root, credentials())
        print("Ready. Calendar timezone:", zone.key)
        return
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise ValueError(
            "Journal missing. Check the volume. Use init only on a new installation."
        )
    if command == "upgrade":
        with db.connect(path, "rw") as con:
            db.upgrade(con)
        print("Journal schema verified and up to date")
        return
    if command == "backup":
        if sys.stdout.isatty():
            raise ValueError("Redirect backup output to a new, private file")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            snapshot = Path(tmp) / "snapshot.sqlite3"
            copy_database(path, snapshot, require_data=True)
            with snapshot.open("rb") as handle:
                shutil.copyfileobj(handle, sys.stdout.buffer)
        print("Snapshot validated", file=sys.stderr)
        return
    with db.connect(path) as con:
        db.validate(con)
    if command == "password":
        write_account(root, credentials())
        print("Passphrase changed")
        return
    account = json.loads((root / "owner.json").read_text())
    for key, length in (("salt", 16), ("hash", 64), ("instance", 16)):
        if len(bytes.fromhex(account[key])) != length:
            raise ValueError("Invalid owner file")
    if command == "verify":
        print("Journal and owner configuration verified")
        return
    uvicorn.run(
        application(path, origin, zone, account),
        host="0.0.0.0",
        port=8000,
        proxy_headers=False,
        access_log=False,
        log_level="warning",
        server_header=False,
    )


if __name__ == "__main__":
    try:
        main()
    except BlockingIOError:
        sys.exit("Stop the running application before this operation.")
    except ZoneInfoNotFoundError:
        sys.exit("Invalid DAILY_TIMEZONE")
    except (ValueError, OSError, sqlite3.Error, KeyError) as exc:
        if type(exc) is ValueError:
            sys.exit(str(exc))
        sys.exit(
            "Operation stopped. Check the volume, schema, permissions and available space."
        )
