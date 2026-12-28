"""Immutable revisions. The latest revision, including an empty one, is the head."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def today(zone: ZoneInfo):
    return datetime.now(zone).date()


MIGRATIONS = [
    """CREATE TABLE revisions(
 day TEXT NOT NULL CHECK(day=date(day) AND length(day)=10),
 revision INTEGER NOT NULL CHECK(revision>0),
 bullets TEXT NOT NULL CHECK(json_valid(bullets) AND json_type(bullets)='array'),
 mood INTEGER CHECK(mood BETWEEN 1 AND 5),
 energy INTEGER CHECK(energy BETWEEN 1 AND 5),
 calmness INTEGER CHECK(calmness BETWEEN 1 AND 5),
 created TEXT NOT NULL, modified TEXT NOT NULL,
 PRIMARY KEY(day,revision)) STRICT""",
    """CREATE VIEW entries AS SELECT r.* FROM revisions r WHERE
 revision=(SELECT max(revision) FROM revisions WHERE day=r.day)""",
    """CREATE TABLE reflections(
 day TEXT NOT NULL, revision INTEGER NOT NULL,
 body TEXT NOT NULL CHECK(length(body)>0),
 PRIMARY KEY(day,revision),
 FOREIGN KEY(day,revision) REFERENCES revisions(day,revision)) STRICT""",
]

# An absent row means this particular revision has no reflection.
CURRENT = (
    "select e.*, f.body from entries e left join reflections f using(day,revision)"
)
HISTORY = (
    "select r.*, f.body from revisions r left join reflections f using(day,revision)"
)


@contextmanager
def connect(path, mode="ro"):
    db = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=" + mode, uri=True, timeout=5
    )
    db.row_factory = sqlite3.Row
    db.execute("pragma trusted_schema=off")
    if db.execute("pragma trusted_schema").fetchone()[0] != 0:
        raise ValueError("unsafe SQLite configuration")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            yield db
    finally:
        db.close()


def validate(db, require_data=False, *, version=len(MIGRATIONS)):
    if version not in (2, 3):
        raise ValueError("unsupported schema")
    objects = set(
        db.execute(
            "select type,name from sqlite_schema where name not like 'sqlite_%'"
        ).fetchall()
    )
    expected = {("table", "revisions"), ("view", "entries")}
    if version == 3:
        expected.add(("table", "reflections"))
    if {tuple(x) for x in objects} != expected:
        raise ValueError("unexpected schema")
    if (
        db.execute("pragma user_version").fetchone()[0] != version
        or db.execute("pragma journal_mode").fetchone()[0] != "delete"
        or db.execute("pragma integrity_check").fetchone()[0] != "ok"
        or db.execute("pragma foreign_key_check").fetchone()
        or set(
            x[0]
            for x in db.execute(
                "select sql from sqlite_schema where name in ('entries','revisions','reflections')"
            )
        )
        != set(MIGRATIONS[:version])
    ):
        raise ValueError("database contract")
    if require_data and not db.execute("select 1 from entries limit 1").fetchone():
        raise ValueError("empty history")
    if db.execute(
        "select 1 from revisions group by day having count(*)!=max(revision)"
    ).fetchone():
        raise ValueError("incomplete history")
    if db.execute(
        "select 1 from revisions,json_each(bullets) where json_each.type!='text' limit 1"
    ).fetchone():
        raise ValueError("invalid bullets")


def upgrade(con):
    """Validate the old contract and apply the upgrade in one exclusive transaction."""
    con.execute("begin exclusive")
    version = con.execute("pragma user_version").fetchone()[0]
    validate(con, version=version)
    if version == 2:
        con.execute(MIGRATIONS[2])
        con.execute("pragma user_version=3")
    validate(con)


def migrate(path, create=False):
    with connect(path, "rwc" if create else "rw") as db:
        if db.execute("pragma journal_mode").fetchone()[0] != "delete":
            raise ValueError("unexpected journal mode")
        db.execute("begin exclusive")
        version = db.execute("pragma user_version").fetchone()[0]
        if not version and (
            not create or db.execute("select 1 from sqlite_schema").fetchone()
        ):
            raise ValueError("unrecognised database")
        for idx, sql in enumerate(MIGRATIONS[version:], version + 1):
            db.execute(sql)
            db.execute(f"pragma user_version={idx}")
        validate(db)


def unpack(row):
    if not row:
        return dict(revision=0, t=[""], r=[None] * 3, reflection="")
    return dict(
        day=row["day"],
        reflection=row["body"] or "",
        revision=row["revision"],
        t=json.loads(row["bullets"]),
        r=[row[k] for k in ("mood", "energy", "calmness")],
        created=row["created"],
        modified=row["modified"],
    )


def read(db, day):
    return unpack(db.execute(CURRENT + " where e.day=?", (day,)).fetchone())


def save(path, day, item):
    with connect(path, "rw") as db:
        db.execute("begin immediate")
        old = read(db, day)
        if old["revision"] != item.revision:
            return None
        now = datetime.now(UTC).isoformat()
        db.execute(
            "insert into revisions values (?,?,?,?,?,?,?,?)",
            (
                day,
                item.revision + 1,
                json.dumps(item.t, ensure_ascii=False),
                *item.r,
                old.get("created", now),
                now,
            ),
        )
        # Older clients omit this field. Only an explicit blank clears it.
        reflection = (
            item.reflection
            if "reflection" in item.model_fields_set
            else old["reflection"]
        )
        if reflection.strip():
            db.execute(
                "insert into reflections values (?,?,?)",
                (day, item.revision + 1, reflection),
            )
        return read(db, day)
