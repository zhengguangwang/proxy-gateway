import os
from typing import Optional

from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from .models import RouteRule
from .storage import RuleStore


def _need_auth() -> bool:
    return bool(os.getenv("ADMIN_BASIC_AUTH_USER")) and bool(os.getenv("ADMIN_BASIC_AUTH_PASS"))


def _check(credentials: HTTPBasicCredentials):
    user = os.getenv("ADMIN_BASIC_AUTH_USER")
    pw = os.getenv("ADMIN_BASIC_AUTH_PASS")
    if not _need_auth():
        return True
    if not credentials or credentials.username != user or credentials.password != pw:
        raise HTTPException(status_code=401)
    return True


def create_admin_app(store: RuleStore, templates_dir: str, static_dir: str) -> FastAPI:
    app = FastAPI()
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    templates = Jinja2Templates(directory=templates_dir)
    basic = HTTPBasic()

    def guard(credentials: Optional[HTTPBasicCredentials] = Depends(basic) if _need_auth() else None):
        if _need_auth():
            _check(credentials)
        return True

    @app.get("/")
    async def index(req: Request, _=Depends(guard)):
        rules = store.list()
        return templates.TemplateResponse("index.html", {"request": req, "rules": rules, "need_auth": _need_auth()})

    @app.get("/create")
    async def create(req: Request, _=Depends(guard)):
        return templates.TemplateResponse("create.html", {"request": req})

    @app.post("/create")
    async def create_post(
        source_url: str = Form(...),
        target_url: str = Form(...),
        description: str = Form(...),
        priority: int = Form(100),
        enabled: bool = Form(True),
        _=Depends(guard),
    ):
        rule = RouteRule(source_url=source_url, target_url=target_url, description=description, priority=priority, enabled=enabled)
        store.add(rule)
        return RedirectResponse("/", status_code=303)

    @app.get("/edit/{rid}")
    async def edit(req: Request, rid: str, _=Depends(guard)):
        rule = store.get(rid)
        if not rule:
            raise HTTPException(status_code=404)
        return templates.TemplateResponse("edit.html", {"request": req, "rule": rule})

    @app.post("/edit/{rid}")
    async def edit_post(
        rid: str,
        source_url: str = Form(...),
        target_url: str = Form(...),
        description: str = Form(...),
        priority: int = Form(100),
        enabled: bool = Form(False),
        _=Depends(guard),
    ):
        store.update(
            rid,
            {"source_url": source_url, "target_url": target_url, "description": description, "priority": priority, "enabled": enabled},
        )
        return RedirectResponse("/", status_code=303)

    @app.post("/toggle/{rid}")
    async def toggle(rid: str, _=Depends(guard)):
        r = store.get(rid)
        if not r:
            raise HTTPException(status_code=404)
        store.set_enabled(rid, not r.enabled)
        return RedirectResponse("/", status_code=303)

    @app.post("/delete/{rid}")
    async def delete(rid: str, _=Depends(guard)):
        ok = store.delete(rid)
        if not ok:
            raise HTTPException(status_code=404)
        return RedirectResponse("/", status_code=303)

    return app

