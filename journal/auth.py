"""One password, one process, revocable in-memory sessions."""

import asyncio
import hashlib
import secrets
import time
from collections import deque
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from pydantic import BaseModel, SecretStr

from .app import install_journal

TTL = 7 * 86400
LIMIT = 2 * 1024 * 1024


def derive(password, salt):
    return hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=2**17,
        r=8,
        p=1,
        maxmem=192 * 1024**2,
    ).hex()


def check_origin(origin):
    u = urlsplit(origin)
    if (
        not u.hostname
        or u.username is not None
        or u.password is not None
        or origin != f"{u.scheme}://{u.netloc}"
        or not origin.isascii()
        or any(c.isspace() or c in "\\%," for c in origin)
        or u.port == 0
        or u.netloc.endswith(":")
        or (
            u.scheme != "https"
            and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1"))
        )
    ):
        raise ValueError("Use an HTTPS origin or HTTP on localhost")
    return u


class Login(BaseModel):
    password: SecretStr


def application(path, origin, zone, account):
    url = check_origin(origin)
    secure = url.scheme == "https"
    cookie = "__Host-daily" if secure else "daily-local"
    sessions = {}
    failures = deque()
    lock = asyncio.Lock()
    app = FastAPI(
        docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False
    )

    @app.exception_handler(RequestValidationError)
    async def invalid(*args):
        return Response(status_code=422)

    @app.middleware("http")
    async def protect(req: Request, call_next):
        try:
            h = req.headers
            write = req.method not in ("GET", "HEAD")
            route = req.scope["path"]
            public = route in ("/", "/login") or route.startswith("/assets/")
            token = req.cookies.get(cookie)
            if h.getlist("host") != [url.netloc] or (
                write
                and (
                    h.getlist("origin") != [origin]
                    or h.getlist("x-daily") != ["1"]
                    or h.getlist("content-type") != ["application/json"]
                    or h.get("sec-fetch-site") == "cross-site"
                )
            ):
                res = Response(status_code=403)
            elif not public and sessions.get(token, 0) <= time.monotonic():
                res = Response(status_code=401)
            elif write and (
                h.get("transfer-encoding")
                or not h.get("content-length", "").isdigit()
                or int(h["content-length"]) > (8192 if route == "/login" else LIMIT)
            ):
                res = Response(status_code=413)
            else:
                res = await call_next(req)
        except Exception:
            res = Response(status_code=503)
        res.headers.update(
            {
                "Cache-Control": "private, no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; manifest-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'",
            }
        )
        return res

    @app.post("/login")
    async def login(data: Login, request: Request):
        if lock.locked():
            return Response(status_code=429)
        async with lock:
            now = time.monotonic()
            while failures and failures[0] < now - 60:
                failures.popleft()
            if len(failures) >= 5:
                return Response(status_code=429)
            value = await asyncio.to_thread(
                derive, data.password.get_secret_value(), account["salt"]
            )
            if not secrets.compare_digest(value, account["hash"]):
                failures.append(now)
                return Response(status_code=401)
            failures.clear()
            sessions.pop(request.cookies.get(cookie), None)
            for key in list(sessions):
                if sessions[key] <= now:
                    del sessions[key]
            if len(sessions) >= 32:
                del sessions[next(iter(sessions))]
            token = secrets.token_urlsafe(32)
            sessions[token] = now + TTL
            response = Response(status_code=204)
            response.set_cookie(
                cookie,
                token,
                max_age=TTL,
                httponly=True,
                secure=secure,
                samesite="strict",
                path="/",
            )
            return response

    @app.post("/logout")
    async def logout(request: Request):
        sessions.pop(request.cookies.get(cookie), None)
        res = Response(status_code=204)
        res.delete_cookie(cookie, secure=secure, httponly=True, samesite="strict")
        return res

    install_journal(app, path, zone, local_login=True, instance=account["instance"])
    return app
