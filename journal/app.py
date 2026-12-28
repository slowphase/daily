import re
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from . import db

WEB = Path(__file__).parent / "static"
Rating = Annotated[StrictInt, Field(ge=1, le=5)]


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: StrictInt = Field(ge=0)
    t: list[str] = Field(min_length=1)
    r: list[Rating | None] = Field(min_length=3, max_length=3)


class Query(BaseModel):
    q: str = ""
    month: str = Field(default="", pattern=r"^(?:\d{4}-\d{2})?$")
    before: str = Field(default="", pattern=r"^(?:\d{4}-\d{2}-\d{2})?$")


def valid(day, zone):
    try:
        when = date.fromisoformat(day)
        if when.isoformat() == day and when <= db.today(zone) and when.year >= 2:
            return day
    except ValueError:
        pass
    raise HTTPException(422)


def install_journal(
    app: FastAPI, path: Path, zone, *, local_login=False, instance="journal"
):
    """Mount the journal on a host application that already enforces identity."""

    @app.get("/session")
    def session():
        return {"instance": instance, "localLogin": local_login}

    @app.get("/")
    def root():
        return FileResponse(WEB / "index.html")

    app.mount("/assets", StaticFiles(directory=WEB))

    @app.get("/ready")
    def ready():
        with db.connect(path) as con:
            db.validate(con)
        return Response(status_code=204)

    @app.get("/calendar")
    def calendar():
        with db.connect(path) as con:
            days = {
                r["day"]: [r["mood"], r["energy"], r["calmness"]]
                for r in con.execute(
                    """select day,mood,energy,calmness from entries where mood or energy or calmness or exists
              (select 1 from json_each(bullets) where trim(value,char(9,10,13,32))!='')"""
                )
            }
        return dict(today=db.today(zone), days=days, timezone=zone.key)

    @app.get("/entry/{day}")
    def entry(day: str):
        with db.connect(path) as con:
            return db.read(con, valid(day, zone))

    @app.put("/entry/{day}")
    def write(day: str, item: Edit):
        saved = db.save(path, valid(day, zone), item)
        if saved is None:
            raise HTTPException(409)
        return saved

    @app.get("/history/{day}")
    def history(day: str, before: int = 2**62):
        with db.connect(path) as con:
            return [
                db.unpack(row)
                for row in con.execute(
                    "select * from revisions where day=? and revision<? order by revision desc limit 10",
                    (valid(day, zone), before),
                )
            ]

    @app.post("/archive")
    def archive(query: Query):
        results = []
        term = query.q.strip().casefold()
        with db.connect(path) as con:
            for row in con.execute(
                "select * from entries where day like ? and day<? order by day desc",
                (query.month + "%", query.before or "z"),
            ):
                e = db.unpack(row)
                text = " ".join(e["t"])
                if (text.strip() or any(e["r"])) and term in text.casefold():
                    results.append(e)
                    if len(results) == 11:
                        break
        return dict(entries=results[:10], more=len(results) > 10)

    @app.get("/export/{kind}")
    def export(kind: str):
        if kind not in ("json", "md"):
            raise HTTPException(404)
        with db.connect(path) as con:
            rows = [
                db.unpack(r)
                for r in con.execute("select * from revisions order by day,revision")
            ]
        headers = {"Content-Disposition": f'attachment; filename="daily.{kind}"'}
        if kind == "json":
            return JSONResponse(
                {
                    "version": 1,
                    "timezone": zone.key,
                    "metrics": ["Mood", "Energy", "Calmness"],
                    "revisions": rows,
                },
                headers=headers,
            )
        md = ["# daily.", ""]
        for e in {r["day"]: r for r in rows}.values():
            md.extend(
                [
                    "## " + e["day"],
                    "",
                    " · ".join(
                        f"{n} {v or '–'}"
                        for n, v in zip(("Mood", "Energy", "Calmness"), e["r"])
                    ),
                    "",
                ]
            )
            for s in e["t"]:
                if s:
                    md.append(
                        "- " + re.sub(r"([^\w\s])", r"\\\1", s).replace("\n", "  \n  ")
                    )
            md.append("")
        return Response("\n".join(md), media_type="text/plain", headers=headers)
