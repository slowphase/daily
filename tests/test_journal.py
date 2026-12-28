import secrets
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from journal import db
from journal.__main__ import copy_database, initialise
from journal.auth import application, check_origin, derive

url = "https://journal.example"
headers = {"origin": url, "x-daily": "1"}
day = "2025-12-31"
item = dict(t=["🌙", "two\nlines", "<script>"], r=[5, None, 2], revision=0)
password = secrets.token_urlsafe(24)


@pytest.fixture(scope="session")
def account():
    salt = secrets.token_hex(16)
    return dict(instance="fixture", salt=salt, hash=derive(password, salt))


@pytest.fixture
def guest(tmp_path, account):
    initialise(tmp_path, account)
    app = application(
        tmp_path / "journal.sqlite3", url, ZoneInfo("Europe/London"), account
    )
    return TestClient(app, base_url=url, headers=headers)


@pytest.fixture
def client(guest):
    res = guest.post("/login", json={"password": password})
    assert res.status_code == 204
    assert all(
        s in res.headers["set-cookie"].lower()
        for s in ["secure", "httponly", "samesite=strict"]
    )
    return guest


def test_migrate(tmp_path):
    path = tmp_path / "db"
    with db.connect(path, "rwc") as con:
        con.execute(db.MIGRATIONS[0])
        con.execute("pragma user_version=1")
    db.migrate(path)
    db.migrate(path)
    with db.connect(path) as con:
        db.validate(con)


def test_calendar(client, monkeypatch):
    assert datetime(2025, 12, 31, 14, tzinfo=UTC).astimezone(
        ZoneInfo("Pacific/Guam")
    ).date() == date(2026, 1, 1)
    monkeypatch.setattr(db, "today", lambda zone: date(2026, 1, 1))
    assert client.get("/calendar").json()["today"] == "2026-01-01"
    for bad in ["2026-01-02", "2025-02-29", "20260101"]:
        assert client.put("/entry/" + bad, json=item).status_code == 422
    assert client.put("/entry/2024-02-29", json=item).is_success


def test_journal(client):
    path = "/entry/" + day
    assert client.get(path).json()["revision"] == 0
    first = client.put(path, json=item).json()
    assert first["revision"] == 1 and first["t"] == item["t"]
    assert client.put(path, json=item).status_code == 409
    assert client.put(path, json=dict(t=[""], revision=1, r=[None] * 3)).is_success
    assert not client.get("/calendar").json()["days"]
    history = client.get("/history/" + day).json()
    assert history[1] == first
    assert (
        client.put(path, json={**item, "revision": 2}).json()["created"]
        == first["created"]
    )
    assert len(client.get("/export/json").json()["revisions"]) == 3
    assert "🌙" in client.get("/export/md").text
    assert "<script>" not in client.get("/export/md").text
    assert client.get("/calendar").json()["days"][day] == item["r"]


@pytest.mark.parametrize("bad", [0, 6, True, 2.3, "3"])
def test_checkin(client, bad):
    res = client.put("/entry/" + day, json={**item, "r": [None, bad, 1]})
    assert res.status_code == 422 and not res.content


def test_archive(client):
    for n in range(1, 15):
        assert client.put(
            f"/entry/2025-12-{n:02}", json={**item, "t": ["straße " + str(n)]}
        ).is_success

    def find(**kw):
        return client.post("/archive", json=kw).json()

    hits = find(q="STRASSE", month="2025-12")
    assert hits["more"] and hits["entries"][0]["day"] == "2025-12-14"
    assert len(find(before=hits["entries"][-1]["day"])["entries"]) == 4
    assert not find(month="2025-11")["entries"]
    assert not find(q="' OR 1=1")["entries"]
    client.put("/entry/" + day, json={**item, "t": [""]})
    assert find()["entries"][0]["day"] == day


@pytest.mark.parametrize(
    "route",
    [
        "/calendar",
        "/session",
        "/entry/" + day,
        "/history/" + day,
        "/ready",
        "/export/json",
        "/export/md",
    ],
)
def test_anonymous(guest, route):
    res = guest.get(route)
    assert res.status_code == 401
    assert "no-store" in res.headers["cache-control"]


@pytest.mark.parametrize(
    "origin",
    [
        "http://example.org",
        "https://a/path",
        "https://x@a",
        "ftp://localhost",
        "https://a/",
        "https://a#",
    ],
)
def test_invalid_origin(origin):
    with pytest.raises(ValueError):
        check_origin(origin)


def test_protection(client):
    for h in [
        {"host": "elsewhere"},
        {"origin": "https://other.example"},
        {"x-daily": ""},
        {"sec-fetch-site": "cross-site"},
    ]:
        assert client.put("/entry/" + day, json=item, headers=h).status_code == 403
    assert client.get("/ready").status_code == 204
    assert client.get("/export/json").json()["timezone"] == "Europe/London"
    cookie = client.headers.get("cookie") or client.cookies.get("__Host-daily")
    assert client.post("/logout", json={}).status_code == 204
    assert (
        client.get(
            "/calendar", headers={"cookie": "__Host-daily=" + cookie}
        ).status_code
        == 401
    )


def test_limits(guest):
    for _ in range(5):
        assert guest.post("/login", json={"password": "incorrect"}).status_code == 401
    assert guest.post("/login", json={"password": password}).status_code == 429


def test_snapshot(client, tmp_path, account):
    with pytest.raises(ValueError):
        initialise(tmp_path, account)
    src = tmp_path / "journal.sqlite3"
    with pytest.raises(ValueError):
        copy_database(src, tmp_path / "empty", require_data=True)
    for i in range(2):
        assert client.put("/entry/" + day, json={**item, "revision": i}).is_success
        target = tmp_path / f"copy{i}"
        copy_database(src, target, require_data=True)
        with pytest.raises(FileExistsError):
            copy_database(src, target)
    for i in range(2):
        with db.connect(tmp_path / f"copy{i}") as c:
            db.validate(c, require_data=True)
            assert db.read(c, day)["revision"] == i + 1
    bad = tmp_path / "broken"
    bad.write_bytes(b"not a database")
    import sqlite3

    with pytest.raises(sqlite3.DatabaseError):
        copy_database(bad, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()


def test_recreate_without_identity(tmp_path, account):
    initialise(tmp_path, account)
    with pytest.raises(ValueError):
        initialise(tmp_path, account)
    with db.connect(tmp_path / "journal.sqlite3") as con:
        assert con.execute("pragma trusted_schema").fetchone()[0] == 0


def test_session_expiry(guest, monkeypatch):
    from journal import auth

    monkeypatch.setattr(auth, "TTL", 0)
    assert guest.post("/login", json={"password": password}).status_code == 204
    assert guest.put("/entry/" + day, json=item).status_code == 401


def test_zone_switch(tmp_path, account):
    initialise(tmp_path, account)
    path = tmp_path / "journal.sqlite3"
    for zone in ("Asia/Tokyo", "America/New_York"):
        with TestClient(
            application(path, url, ZoneInfo(zone), account),
            base_url=url,
            headers=headers,
        ) as c:
            assert c.post("/login", json={"password": password}).status_code == 204
            if zone == "Asia/Tokyo":
                assert c.put("/entry/2025-03-09", json=item).is_success
            assert c.get("/entry/2025-03-09").json()["t"] == item["t"]
            assert c.get("/calendar").json()["timezone"] == zone


def test_reflection_only(client):
    route = "/entry/" + day
    note = "Paper boats 🌙\nStraße <script>"
    blank = dict(t=[""], r=[None] * 3, revision=0)
    first = client.put(route, json={**blank, "reflection": note}).json()
    assert first["reflection"] == note
    assert client.get("/calendar").json()["days"][day] == [None] * 3
    assert (
        client.post("/archive", json={"q": "STRASSE"}).json()["entries"][0]["day"]
        == day
    )
    assert (
        client.put(route, json={**blank, "reflection": "conflict"}).status_code == 409
    )
    assert client.put(route, json={**blank, "revision": 1}).json()["reflection"] == note
    assert "Paper boats 🌙" in client.get("/export/md").text
    assert "<script>" not in client.get("/export/md").text
    cleared = client.put(
        route, json={**blank, "revision": 2, "reflection": " \n\t "}
    ).json()
    assert cleared["reflection"] == ""
    assert client.post("/archive", json={}).json()["entries"] == []
    assert day not in client.get("/calendar").json()["days"]
    assert "Reflection" not in client.get("/export/md").text
    assert [e["reflection"] for e in client.get("/history/" + day).json()] == [
        "",
        note,
        note,
    ]
    assert [
        e["reflection"] for e in client.get("/export/json").json()["revisions"]
    ] == [note, note, ""]


def test_backup_reflection(tmp_path, client):
    route = "/entry/" + day
    note = "🌿 " * 700 + "searchable ending"
    client.put(route, json={**item, "reflection": note}).raise_for_status()
    hits = client.post("/archive", json={"q": "searchable ending"}).json()["entries"]
    assert len(hits) == 1 and len(hits[0]["reflection"]) <= 500
    copy_database(tmp_path / "journal.sqlite3", tmp_path / "backup", require_data=True)
    copy_database(
        tmp_path / "backup", tmp_path / "restore", restore=True, require_data=True
    )
    with db.connect(tmp_path / "restore") as c:
        assert db.read(c, day)["reflection"] == note


def test_v2_upgrade(tmp_path, monkeypatch):
    path = tmp_path / "old"
    with db.connect(path, "rwc") as c:
        for sql in db.MIGRATIONS[:2]:
            c.execute(sql)
        c.execute("pragma user_version=2")
        for rev in (1, 2):
            c.execute(
                "insert into revisions values(?,?,?,5,null,3,'original','later')",
                (day, rev, '["first","second"]'),
            )
    copy_database(path, tmp_path / "copy", restore=True, require_data=True)
    with db.connect(path) as c:
        db.validate(c, version=2)
    with monkeypatch.context() as patch:

        def interrupted(con, **kwargs):
            if not kwargs:
                raise RuntimeError()

        patch.setattr(db, "validate", interrupted)
        with pytest.raises(RuntimeError), db.connect(path, "rw") as c:
            db.upgrade(c)
    with db.connect(path) as c:
        db.validate(c, version=2)
    for target in (path, tmp_path / "copy"):
        for _ in range(2):
            with db.connect(target, "rw") as c:
                db.upgrade(c)
        with db.connect(target) as c:
            assert db.read(c, day) == dict(
                day=day,
                t=["first", "second"],
                r=[5, None, 3],
                reflection="",
                created="original",
                modified="later",
                revision=2,
            )
            assert c.execute("select count(*) from revisions").fetchone()[0] == 2
            assert c.execute("select count(*) from reflections").fetchone()[0] == 0
