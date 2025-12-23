import os
from typing import Optional

import httpx
from fastapi import FastAPI, Request, Response
from starlette.responses import StreamingResponse, PlainTextResponse

from .rule_engine import RuleEngine
from .storage import RuleStore
from .utils import filter_headers


def create_proxy_app(store: RuleStore) -> FastAPI:
    app = FastAPI()
    engine = RuleEngine(store)
    timeout_s = float(os.getenv("GATEWAY_TIMEOUT", "10"))

    async def forward(req: Request, method: str) -> Response:
        host = req.headers.get("host")
        path = req.url.path
        q = req.url.query
        rule = engine.match(host, path)
        if not rule:
            return PlainTextResponse("Not Found", status_code=404)
        target_url = engine.build_target(rule, path, q)
        headers = filter_headers(dict(req.headers))
        headers.pop("host", None)
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_s)) as client:
            try:
                if method == "GET":
                    r = await client.request("GET", target_url, headers=headers, params=req.query_params)
                elif method == "POST":
                    body = await req.body()
                    r = await client.request("POST", target_url, headers=headers, params=req.query_params, content=body)
                else:
                    return PlainTextResponse("Method Not Allowed", status_code=405)
            except httpx.ConnectTimeout:
                return PlainTextResponse("Gateway Timeout", status_code=504)
            except httpx.HTTPError:
                return PlainTextResponse("Bad Gateway", status_code=502)
        resp_headers = filter_headers(dict(r.headers))
        return StreamingResponse(r.aiter_bytes(), status_code=r.status_code, headers=resp_headers)

    @app.get("/{full_path:path}")
    async def proxy_get(full_path: str, req: Request):
        return await forward(req, "GET")

    @app.post("/{full_path:path}")
    async def proxy_post(full_path: str, req: Request):
        return await forward(req, "POST")

    return app

