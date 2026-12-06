"""Dues dashboard: a small local web app over the same PostgreSQL data the voice agent uses.

    python -m dashboard.app          then open http://127.0.0.1:8000
"""

from contextlib import asynccontextmanager
from pathlib import Path

import base64
import secrets

from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
import urllib.parse
from fastapi.staticfiles import StaticFiles
import time

import certifi
import os as _os
_os.environ.setdefault("SSL_CERT_FILE", certifi.where())  # macOS Python has no CA bundle; pipecat's Plivo hang-up needs one

from app import auth, config, dealer_calls, db
from dashboard import live

STATIC = Path(__file__).resolve().parent / "static"  # legacy pages, used only when the React build is missing
WEB = Path(__file__).resolve().parent.parent / "frontend" / "dist"  # React app (npm run build in frontend/)
SPA = WEB / "index.html"


def _page(legacy: str, status_code: int = 200) -> FileResponse:
    """One React index.html serves every page; client-side routing picks the screen."""
    return FileResponse(SPA if SPA.exists() else STATIC / legacy, status_code=status_code)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await db.init_pool()
    await db.apply_schema(seed=False)  # adds any new columns; never touches existing data
    yield
    await live.close()
    await db.close_pool()


app = FastAPI(title="DukaanDost", lifespan=lifespan)
app.include_router(live.router)
app.mount("/assets", StaticFiles(directory=(WEB / "assets") if SPA.exists() else (STATIC / "assets")), name="assets")

PAGES = {"/": "index.html", "/dues": "dues.html", "/settings": "settings.html", "/orders": "orders.html"}
_fails: dict[str, list[float]] = {}  # login attempts per client address, for a simple brute-force limit


def shop_of(request: Request) -> int | None:
    """The shop whose owner is logged in on this request, from the signed cookie."""
    return auth.read_token(request.cookies.get(auth.COOKIE))


@app.middleware("http")
async def require_login(request: Request, call_next):
    """Pages send you to /login; the API answers 401. /api/auth, /assets and the public pages stay open.
    Every other request carries `request.state.shop_id`, and the handlers work on that shop only."""
    path = request.url.path
    request.state.shop_id = shop_of(request)
    if path.startswith(("/api/auth/", "/assets/", "/plivo/")) or path in ("/", "/login", "/register", "/favicon.ico"):  # "/" shows the welcome page to visitors
        return await call_next(request)
    if request.state.shop_id is None:
        if path.startswith("/api/"):
            return JSONResponse({"detail": "Please log in."}, status_code=401)
        if path in PAGES:
            return RedirectResponse("/login")
    return await call_next(request)


@app.middleware("http")
async def access_code(request: Request, call_next):
    """Optional shared password for public demos: set ACCESS_CODE and the browser asks for it once."""
    if config.ACCESS_CODE:
        sent = ""
        header = request.headers.get("authorization", "")
        if header.lower().startswith("basic "):
            try:
                sent = base64.b64decode(header[6:]).decode().partition(":")[2]
            except Exception:
                sent = ""
        if not secrets.compare_digest(sent.encode(), config.ACCESS_CODE.encode()):
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="DukaanDost demo"'})
    return await call_next(request)


@app.exception_handler(db.ToolError)
async def tool_error(_request: Request, exc: db.ToolError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(404)
async def not_found(request: Request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": getattr(exc, "detail", "Not found")}, status_code=404)
    return _page("error.html", status_code=404)


@app.get("/")
async def index(request: Request):
    """The Counter for a logged-in owner, the product overview page for everyone else."""
    if shop_of(request) is not None:
        return _page("index.html")
    return _page("landing.html")


@app.get("/login")
async def login_page(request: Request):
    if shop_of(request) is not None:
        return RedirectResponse("/")
    return _page("login.html")


@app.get("/register")
async def register_page(request: Request):
    if shop_of(request) is not None:
        return RedirectResponse("/")
    return _page("register.html")


def _need_header(request: Request) -> None:
    if request.headers.get("x-requested-with") != "dashboard":  # blocks cross-site form posts
        raise HTTPException(status_code=403, detail="Missing dashboard header")


def _session(response: Response, request: Request, shop_id: int) -> None:
    response.set_cookie(auth.COOKIE, auth.make_token(shop_id), max_age=auth.SESSION_DAYS * 86400, httponly=True,
                        samesite="lax", secure=request.url.scheme == "https", path="/")


@app.get("/api/auth/me")
async def me(request: Request):
    shop_id = shop_of(request)
    acct = await auth.account(shop_id) if shop_id is not None else None
    if not acct:
        raise HTTPException(status_code=401, detail="Please log in.")
    info = await db.shop_info(shop_id)
    return {"shop": info["shop"], "owner": info["owner"], "phone": acct["phone"]}


@app.post("/api/auth/register")
async def register(request: Request):
    _need_header(request)
    b = await request.json()
    shop_id = await auth.register(b.get("owner"), b.get("shop"), b.get("phone"), b.get("password"))
    resp = JSONResponse({"ok": True})
    _session(resp, request, shop_id)
    return resp


@app.post("/api/auth/login")
async def login(request: Request):
    _need_header(request)
    ip = request.client.host if request.client else "?"
    recent = [t for t in _fails.get(ip, []) if t > time.time() - 600]
    if len(recent) >= 10:
        raise HTTPException(status_code=429, detail="Too many attempts. Please wait a few minutes and try again.")
    b = await request.json()
    try:
        shop_id = await auth.login(b.get("phone"), b.get("password"))
    except db.ToolError:
        _fails[ip] = recent + [time.time()]
        raise
    _fails.pop(ip, None)
    resp = JSONResponse({"ok": True})
    _session(resp, request, shop_id)
    return resp


@app.post("/api/auth/logout")
async def logout(request: Request):
    _need_header(request)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE, path="/")
    return resp


@app.get("/settings")
async def settings_page():
    return _page("settings.html")


@app.get("/orders")
async def orders_page():
    return _page("orders.html")


@app.get("/dues")
async def dues_page():
    return _page("dues.html")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)


@app.get("/api/dues")
async def dues(request: Request):
    return await db.dues_overview(request.state.shop_id)


@app.get("/api/customers/{customer_id}/ledger")
async def ledger(customer_id: int, request: Request):
    return await db.customer_ledger(request.state.shop_id, customer_id)


@app.get("/api/pending")
async def pending(request: Request):
    shop = request.state.shop_id
    return {**await db.list_pending(shop), **await db.recent_outbox(shop)}


# ----------------------------------------------------------------------------- dealers and their orders
@app.get("/api/dealers")
async def dealers(request: Request):
    return {"dealers": await db.list_dealers(request.state.shop_id)}


@app.post("/api/dealers")
async def dealer_add(request: Request):
    _need_header(request)
    b = await request.json()
    return await db.add_dealer(request.state.shop_id, b.get("name"), b.get("phone"), b.get("language") or "hi-IN", b.get("supplies") or "", b.get("company") or "")


@app.put("/api/dealers/{dealer_id}")
async def dealer_edit(dealer_id: int, request: Request):
    _need_header(request)
    b = await request.json()
    return await db.update_dealer(request.state.shop_id, dealer_id, b.get("name"), b.get("phone"), b.get("language"), b.get("supplies"), b.get("company"))


@app.delete("/api/dealers/{dealer_id}")
async def dealer_delete(dealer_id: int, request: Request):
    _need_header(request)
    await db.delete_dealer(request.state.shop_id, dealer_id)
    return {"deleted": True}


@app.get("/api/orders")
async def orders(request: Request):
    """Orders placed with dealers, newest first (the history on the Orders page)."""
    return {"orders": [dealer_calls.public(o) for o in await db.list_orders(request.state.shop_id)],
            "calling": {"ready": not config.calling_missing(), "missing": config.calling_missing()}}


# ----------------------------------------------------------------------------- Plivo callbacks (no login: signed per order)
def _plivo_order(request: Request) -> int:
    try:
        order_id = int(request.query_params.get("order", ""))
    except ValueError:
        raise HTTPException(status_code=403, detail="Bad link")
    if not dealer_calls.valid_token(order_id, request.query_params.get("t")):
        raise HTTPException(status_code=403, detail="Bad link")
    return order_id


async def _plivo_fields(request: Request) -> dict:
    fields = dict(request.query_params)
    if request.method == "POST":
        fields.update({k: v[0] for k, v in urllib.parse.parse_qs((await request.body()).decode("utf-8", "ignore")).items()})
    return fields


@app.api_route("/plivo/answer", methods=["GET", "POST"], include_in_schema=False)
async def plivo_answer(request: Request):
    """Plivo asks what to do when the dealer picks up: stream the call audio to our websocket."""
    order_id = _plivo_order(request)
    order = await db.get_order(order_id)
    if not order or order["status"] != "calling" or not config.PUBLIC_BASE_URL:
        return Response('<?xml version="1.0" encoding="UTF-8"?>\n<Response><Hangup/></Response>', media_type="application/xml")
    ws = config.PUBLIC_BASE_URL.replace("https://", "wss://").replace("http://", "ws://")
    url = f"{ws}/plivo/ws?order={order_id}&amp;t={dealer_calls.token(order_id)}"
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Response>\n'
           f'<Stream bidirectional="true" keepCallAlive="true" contentType="audio/x-mulaw;rate=8000">{url}</Stream>\n</Response>')
    return Response(xml, media_type="application/xml")


@app.post("/plivo/ring", include_in_schema=False)
async def plivo_ring(request: Request):
    await dealer_calls.on_ring(_plivo_order(request))
    return Response(status_code=204)


@app.post("/plivo/hangup", include_in_schema=False)
async def plivo_hangup(request: Request):
    order_id = _plivo_order(request)
    f = await _plivo_fields(request)
    await dealer_calls.on_hangup(order_id, f.get("CallStatus", ""), f.get("HangupCauseName", ""))
    return Response(status_code=204)


@app.websocket("/plivo/ws")
async def plivo_ws(websocket: WebSocket):
    try:
        order_id = int(websocket.query_params.get("order", ""))
    except ValueError:
        await websocket.close(code=1008)
        return
    if not dealer_calls.valid_token(order_id, websocket.query_params.get("t")):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    import dealer_bot
    await dealer_bot.run_dealer_call(websocket, order_id)


@app.get("/api/summary")
async def summary(request: Request):
    """Today's summary text and a WhatsApp link to the owner's own number."""
    return await db.owner_summary(request.state.shop_id)


@app.post("/api/customers/{customer_id}/reminder")
async def remind(customer_id: int, request: Request):
    _need_header(request)
    return await db.remind_customer(request.state.shop_id, customer_id)


@app.post("/api/outbox/{outbox_id}/sent")
async def outbox_sent(outbox_id: int, request: Request):
    _need_header(request)
    return await db.mark_outbox_sent(request.state.shop_id, outbox_id)


@app.post("/api/pending/{action_id}")
async def decide(action_id: int, request: Request):
    # A custom header cannot be sent by a cross-site form post, so this blocks drive-by approvals.
    if request.headers.get("x-requested-with") != "dashboard":
        raise HTTPException(status_code=403, detail="Missing dashboard header")
    body = await request.json()
    if not isinstance(body.get("approve"), bool):
        raise HTTPException(status_code=422, detail="approve must be true or false")
    return await db.decide_pending(request.state.shop_id, action_id, body["approve"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.HOST, port=config.PORT, proxy_headers=True)
