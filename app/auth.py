"""Owner login: phone + password, a signed session cookie. Standard library only.

Any number of shopkeepers can register, each with their own mobile number, and each gets their own shop with its
own customers, ledger, stock, faces, settings and voice calls. The cookie carries the shop id; every request
works on that shop only. Everything under /api (except /api/auth) needs the cookie.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

import asyncpg

from app import config, db

COOKIE = "dd_session"
SESSION_DAYS = 30
MIN_PASSWORD = 6
_SECRET_FILE = Path(config.SERVICE_ACCOUNT_FILE).parent / "session-secret"


def _secret() -> bytes:
    env = os.getenv("SESSION_SECRET")
    if env:
        return env.encode()
    if not _SECRET_FILE.exists():  # generated once so logins survive a restart
        _SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        _SECRET_FILE.write_text(secrets.token_hex(32))
        _SECRET_FILE.chmod(0o600)
    return _SECRET_FILE.read_text().strip().encode()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${h.hex()}"


def check_password(password: str, stored: str | None) -> bool:
    try:
        _, salt, h = (stored or "").split("$")
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got, bytes.fromhex(h))
    except Exception:
        hashlib.scrypt(b"x", salt=b"x" * 16, n=2**14, r=8, p=1, dklen=32)  # keep timing similar
        return False


def make_token(shop_id: int) -> str:
    body = base64.urlsafe_b64encode(json.dumps({"s": shop_id, "e": int(time.time()) + SESSION_DAYS * 86400}).encode()).decode()
    sig = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def read_token(token: str | None) -> int | None:
    """The shop id in a valid, unexpired token, else None."""
    try:
        body, sig = (token or "").rsplit(".", 1)
        if not hmac.compare_digest(sig, hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()):
            return None
        data = json.loads(base64.urlsafe_b64decode(body))
        return int(data["s"]) if data["e"] > time.time() else None
    except Exception:
        return None


async def account(shop_id: int):
    pool = await db.init_pool()
    return await pool.fetchrow("SELECT id, name, owner_name, phone, password_hash FROM shops WHERE id=$1", shop_id)


def _phone(phone: str | None) -> str:
    try:
        n = db.normalise_phone(phone)
    except db.ToolError:
        n = None
    if not n:
        raise db.ToolError("Enter a 10-digit mobile number.")
    return n


async def register(owner: str, shop: str, phone: str, password: str) -> int:
    """Create a new shop for this owner and return its id.

    The very first owner on a database that already holds an unclaimed shop (the demo shop, or a shop from before
    logins existed) takes that shop over, so existing data is kept. Every later owner gets a fresh, empty shop.
    """
    owner, shop = (owner or "").strip(), (shop or "").strip()
    if not owner or not shop:
        raise db.ToolError("Please enter your name and your shop name.")
    if len(password or "") < MIN_PASSWORD:
        raise db.ToolError(f"Use at least {MIN_PASSWORD} characters for the password.")
    phone = _phone(phone)
    pool = await db.init_pool()
    pw = hash_password(password)
    # A new owner starts with Hinglish (Hindi in English letters) and the voice "Rahul"; both can be changed in Settings.
    try:
        async with pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(7001)")  # two first-time sign-ups must not both inherit the data
            row = await conn.fetchrow("SELECT id FROM shops s WHERE password_hash IS NULL AND NOT EXISTS "
                                      "(SELECT 1 FROM shops WHERE password_hash IS NOT NULL) ORDER BY id LIMIT 1")
            if row:
                await conn.execute("UPDATE shops SET name=$2, owner_name=$3, phone=$4, password_hash=$5, preferred_language=$6, voice=$7 WHERE id=$1",
                                   row["id"], shop[:80], owner[:60], phone, pw, "hi-IN-roman", "Fenrir")
                return row["id"]
            return await conn.fetchval("INSERT INTO shops (name, owner_name, phone, password_hash, preferred_language, voice) "
                                       "VALUES ($1,$2,$3,$4,$5,$6) RETURNING id", shop[:80], owner[:60], phone, pw, "hi-IN-roman", "Fenrir")
    except asyncpg.UniqueViolationError:
        raise db.ToolError("This mobile number is already registered. Please log in.") from None


async def login(phone: str, password: str) -> int:
    try:
        phone = _phone(phone)
    except db.ToolError:
        phone = None
    pool = await db.init_pool()
    r = await pool.fetchrow("SELECT id, password_hash FROM shops WHERE phone=$1", phone) if phone else None
    if not (r and check_password(password or "", r["password_hash"])):
        if not r:
            check_password("x", None)  # keep timing similar whether or not the number exists
        raise db.ToolError("Mobile number or password is incorrect.")
    return r["id"]
