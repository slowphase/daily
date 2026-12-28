"""Exercise two temporary Compose projects with an interactive passphrase prompt."""

import os
import pty
import secrets
import select
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

import httpx2 as httpx

origin = "http://localhost:8000"
password = secrets.token_urlsafe(28)
project = "smoke" + secrets.token_hex(5)


def cmd(*args):
    return ["docker", "compose", "-p", project, *args]


def run(*args, **kwargs):
    return subprocess.run(cmd(*args), check=True, timeout=150, **kwargs)


def prompt(operation):
    pid, fd = pty.fork()
    if pid == 0:
        argv = cmd("run", "--rm", "app", operation)
        os.execvp(argv[0], argv)
    try:
        for marker in (b"characters):", b"Confirm passphrase:"):
            buf = b""
            while marker not in buf:
                if not select.select([fd], [], [], 45)[0]:
                    raise TimeoutError(operation)
                buf += os.read(fd, 4096)
            os.write(fd, (password + "\n").encode())
        assert os.waitpid(pid, 0)[1] == 0
    finally:
        os.close(fd)


@contextmanager
def open_journal():
    run("up", "-d", "--wait", "--wait-timeout", "100")
    with httpx.Client(
        base_url=origin, headers={"Origin": origin, "X-Daily": "1"}, trust_env=False
    ) as client:
        assert client.get("/ready").status_code == 401
        assert client.post("/login", json={"password": password}).status_code == 204
        assert client.get("/ready").status_code == 204
        yield client


if __name__ == "__main__":
    if os.environ.get("CI") != "true":
        raise SystemExit("Use a disposable CI runner")
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "test.sqlite3"
        entry = "/entry/2024-01-01"
        try:
            prompt("init")
            with open_journal() as client:
                for revision in range(2):
                    assert (
                        client.put(
                            entry,
                            json={
                                "t": ["Fiction"],
                                "reflection": f"Daylight {revision}",
                                "r": [3, None, 4],
                                "revision": revision,
                            },
                        ).status_code
                        == 200
                    )
                with file.open("xb") as out:
                    run(
                        "exec",
                        "-T",
                        "app",
                        "python",
                        "-m",
                        "journal",
                        "backup",
                        stdout=out,
                    )
            run("down")
            with open_journal() as client:
                assert client.get(entry).json()["revision"] == 2
        finally:
            run("down", "-v")
        project += "restore"
        try:
            with file.open("rb") as data:
                run("run", "--rm", "-T", "app", "restore", stdin=data)
            prompt("password")
            with open_journal() as client:
                assert client.get(entry).json()["r"] == [3, None, 4]
                assert [
                    e["reflection"] for e in client.get("/history/2024-01-01").json()
                ] == ["Daylight 1", "Daylight 0"]
        finally:
            run("down", "-v")
