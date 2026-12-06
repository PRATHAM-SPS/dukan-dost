"""PostgreSQL data layer (asyncpg). All business logic that touches the database lives here."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import asyncpg

from app import config, whatsapp

_pool: asyncpg.Pool | None = None
_DB_DIR = Path(__file__).resolve().parent.parent / "db"


class ToolError(Exception):
    """A problem the voice agent can explain to the shopkeeper (not a crash)."""


def _num(v):
    """JSON-friendly number: Decimal -> int when whole, else float."""
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    return v


async def init_pool(dsn: str | None = None) -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(dsn or config.DATABASE_URL, min_size=1, max_size=5)
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def apply_schema(seed: bool = True) -> None:
    pool = await init_pool()
    async with pool.acquire() as conn:
        await conn.execute((_DB_DIR / "schema.sql").read_text())
        if seed:
            await conn.execute((_DB_DIR / "seed.sql").read_text())


# --------------------------------------------------------------------- customers
async def _resolve_customer(conn, shop_id: int, name: str, create: bool = False):
    name = name.strip()
    if not name:
        raise ToolError("Customer name is empty.")
    row = await conn.fetchrow(
        "SELECT * FROM customers WHERE shop_id=$1 AND lower(name)=lower($2)", shop_id, name
    )
    if row:
        return row
    rows = await conn.fetch(
        "SELECT * FROM customers WHERE shop_id=$1 AND name ILIKE $2 ORDER BY name",
        shop_id,
        f"%{name}%",
    )
    if len(rows) == 1:
        return rows[0]
    if len(rows) > 1:
        names = ", ".join(r["name"] for r in rows)
        raise ToolError(f"More than one customer matches '{name}': {names}. Ask which one.")
    if create:
        return await conn.fetchrow(
            "INSERT INTO customers (shop_id, name) VALUES ($1, $2) RETURNING *", shop_id, name
        )
    raise ToolError(f"No customer named '{name}' found.")


async def _balance(conn, customer_id: int) -> Decimal:
    return await conn.fetchval(
        """SELECT COALESCE(SUM(CASE WHEN kind='udhaar' THEN amount ELSE -amount END), 0)
           FROM ledger_entries WHERE customer_id=$1""",
        customer_id,
    )


async def record_entry(shop_id: int, customer_name: str, kind: str, amount: float, note: str | None,
                       phone: str | None = None, need_phone: bool = False, phone_unknown: bool = False):
    """Add a ledger line. `phone` (spoken by the shopkeeper) is saved on the customer. With `need_phone` (shops without a
    camera) a NEW customer is refused until a number is given or the shopkeeper says they have none (`phone_unknown`)."""
    if kind not in ("udhaar", "payment"):
        raise ToolError("kind must be udhaar or payment.")
    if amount is None or amount <= 0:
        raise ToolError("Amount must be greater than zero.")
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        number = normalise_phone(phone) if phone else None
        if need_phone and kind == "udhaar" and not number and not phone_unknown and not await _customer_exists(conn, shop_id, customer_name):
            raise ToolError("This is a new customer. Ask the shopkeeper for the customer's 10-digit mobile number, read it back digit by "
                            "digit, wait for a yes, then call record_udhaar again with the phone. If they have no number, call it with phone_unknown true.")
        cust = await _resolve_customer(conn, shop_id, customer_name, create=(kind == "udhaar"))
        if number:
            await conn.execute("UPDATE customers SET phone=$2 WHERE id=$1", cust["id"], number)
        await conn.execute(
            "INSERT INTO ledger_entries (shop_id, customer_id, kind, amount, note) VALUES ($1,$2,$3,$4,$5)",
            shop_id, cust["id"], kind, Decimal(str(amount)), note,
        )
        bal = await _balance(conn, cust["id"])
    return {"_customer_id": cust["id"], "customer": cust["name"], "recorded": kind, "amount": amount, "balance_now": _num(bal),
            **({"phone_saved": number} if number else {})}


async def _customer_exists(conn, shop_id: int, name: str) -> bool:
    try:
        await _resolve_customer(conn, shop_id, name)
        return True
    except ToolError as e:
        return "more than one" in str(e).lower() or "which" in str(e).lower()  # ambiguous = exists; the normal error then asks which


async def set_customer_phone(shop_id: int, customer_name: str, phone: str) -> dict:
    """The shopkeeper told us a customer's number (used for WhatsApp reminders)."""
    number = normalise_phone(phone)
    if not number:
        raise ToolError("A 10-digit mobile number is needed.")
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        cust = await _resolve_customer(conn, shop_id, customer_name)
        await conn.execute("UPDATE customers SET phone=$2 WHERE id=$1", cust["id"], number)
    return {"_customer_id": cust["id"], "customer": cust["name"], "phone_saved": number}


async def get_balance(shop_id: int, customer_name: str):
    pool = await init_pool()
    async with pool.acquire() as conn:
        cust = await _resolve_customer(conn, shop_id, customer_name)
        bal = await _balance(conn, cust["id"])
        last = await conn.fetchrow(
            "SELECT kind, amount, created_at FROM ledger_entries WHERE customer_id=$1 ORDER BY created_at DESC LIMIT 1",
            cust["id"],
        )
    return {
        "customer": cust["name"],
        "balance": _num(bal),
        "credit_limit": _num(cust["credit_limit"]),
        "language": cust["language"],
        "last_entry": None if not last else {
            "kind": last["kind"], "amount": _num(last["amount"]), "date": last["created_at"].date().isoformat()
        },
    }


async def list_overdue(shop_id: int, min_days: int = 7):
    pool = await init_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT c.name, c.language,
                   SUM(CASE WHEN l.kind='udhaar' THEN l.amount ELSE -l.amount END) AS balance,
                   COALESCE(MAX(l.created_at) FILTER (WHERE l.kind='payment'),
                            MIN(l.created_at) FILTER (WHERE l.kind='udhaar')) AS since
            FROM customers c JOIN ledger_entries l ON l.customer_id = c.id
            WHERE c.shop_id = $1
            GROUP BY c.id
            HAVING SUM(CASE WHEN l.kind='udhaar' THEN l.amount ELSE -l.amount END) > 0
            ORDER BY balance DESC
            """,
            shop_id,
        )
    now = date.today()
    out = []
    for r in rows:
        days = (now - r["since"].date()).days
        if days >= min_days:
            out.append({"customer": r["name"], "balance": _num(r["balance"]),
                        "days_since_last_payment_or_first_udhaar": days, "language": r["language"]})
    return {"overdue": out, "min_days": min_days}


async def credit_advice(shop_id: int, customer_name: str):
    pool = await init_pool()
    async with pool.acquire() as conn:
        cust = await _resolve_customer(conn, shop_id, customer_name)
        stats = await conn.fetchrow(
            """SELECT COALESCE(SUM(amount) FILTER (WHERE kind='udhaar'),0) AS given,
                      COALESCE(SUM(amount) FILTER (WHERE kind='payment'),0) AS paid,
                      COUNT(*) FILTER (WHERE kind='payment') AS payments
               FROM ledger_entries WHERE customer_id=$1""",
            cust["id"],
        )
    given, paid = stats["given"], stats["paid"]
    paid_ratio = float(paid / given) if given else 1.0
    balance = given - paid
    base = float(cust["credit_limit"])
    suggested = max(0.0, round(base * (0.4 + 0.6 * paid_ratio) - float(balance)))
    return {
        "customer": cust["name"],
        "total_credit_given": _num(given),
        "total_paid": _num(paid),
        "payments_made": stats["payments"],
        "paid_ratio": round(paid_ratio, 2),
        "balance": _num(balance),
        "current_limit": _num(cust["credit_limit"]),
        "suggested_additional_credit": _num(Decimal(str(suggested))),
        "rule": "limit x (0.4 + 0.6 x paid ratio) minus what is already owed",
    }


# ------------------------------------------------------------------------- stock
async def _resolve_item(conn, shop_id: int, name: str):
    row = await conn.fetchrow(
        "SELECT * FROM items WHERE shop_id=$1 AND lower(name)=lower($2)", shop_id, name.strip()
    )
    if row:
        return row
    rows = await conn.fetch(
        "SELECT * FROM items WHERE shop_id=$1 AND name ILIKE $2", shop_id, f"%{name.strip()}%"
    )
    if len(rows) == 1:
        return rows[0]
    if len(rows) > 1:
        raise ToolError(f"More than one item matches '{name}': {', '.join(r['name'] for r in rows)}.")
    raise ToolError(f"No item named '{name}' in stock list.")


async def change_stock(shop_id: int, item_name: str, change: float | None, set_to: float | None):
    if (change is None) == (set_to is None):
        raise ToolError("Give exactly one of change or set_to.")
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        try:
            item = await _resolve_item(conn, shop_id, item_name)
        except ToolError:
            if set_to is None and (change or 0) <= 0:
                raise
            item = await conn.fetchrow(
                "INSERT INTO items (shop_id, name) VALUES ($1,$2) RETURNING *", shop_id, item_name.strip().lower()
            )
        new_q = Decimal(str(set_to)) if set_to is not None else item["quantity"] + Decimal(str(change))
        if new_q < 0:
            raise ToolError(f"Only {_num(item['quantity'])} {item['unit']} of {item['name']} in stock.")
        await conn.execute("UPDATE items SET quantity=$1 WHERE id=$2", new_q, item["id"])
    return {"item": item["name"], "quantity": _num(new_q), "unit": item["unit"],
            "low": new_q <= item["reorder_level"]}


async def low_stock(shop_id: int):
    pool = await init_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT i.name, i.unit, i.quantity, i.reorder_level, s.name AS supplier, s.language AS supplier_language
               FROM items i LEFT JOIN suppliers s ON s.id = i.supplier_id
               WHERE i.shop_id=$1 AND i.quantity <= i.reorder_level ORDER BY i.name""",
            shop_id,
        )
    return {"low_stock": [
        {"item": r["name"], "unit": r["unit"], "quantity": _num(r["quantity"]),
         "reorder_level": _num(r["reorder_level"]), "supplier": r["supplier"],
         "supplier_language": r["supplier_language"]} for r in rows]}


# ------------------------------------------------------------ approval gate/outbox
async def create_pending(shop_id: int, kind: str, target_name: str, language: str, message: str, payload: dict):
    if not message.strip():
        raise ToolError("Message is empty.")
    pool = await init_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO pending_actions (shop_id, kind, target_name, language, message, payload)
               VALUES ($1,$2,$3,$4,$5,$6::jsonb) RETURNING id""",
            shop_id, kind, target_name, language, message, json.dumps(payload),
        )
    return {"action_id": row["id"], "status": "pending",
            "note": "Read the message to the shopkeeper and ask if it should be sent."}


async def list_pending(shop_id: int):
    pool = await init_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, kind, target_name, language, message FROM pending_actions "
            "WHERE shop_id=$1 AND status='pending' ORDER BY id", shop_id)
    return {"pending": [dict(r) for r in rows]}


async def decide_pending(shop_id: int, action_id: int, approve: bool):
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        row = await conn.fetchrow(
            "SELECT * FROM pending_actions WHERE id=$1 AND shop_id=$2 FOR UPDATE", action_id, shop_id)
        if not row:
            raise ToolError(f"No action with id {action_id}.")
        if row["status"] != "pending":
            raise ToolError(f"Action {action_id} was already {row['status']}.")
        if approve:
            await conn.execute(
                "INSERT INTO outbox (shop_id, action_id, to_name, language, message) VALUES ($1,$2,$3,$4,$5)",
                shop_id, action_id, row["target_name"], row["language"], row["message"])
        await conn.execute(
            "UPDATE pending_actions SET status=$1, decided_at=now() WHERE id=$2",
            "sent" if approve else "rejected", action_id)
    out = {"action_id": action_id, "status": "queued_for_whatsapp" if approve else "rejected", "to": row["target_name"]}
    if approve:
        out["note"] = "Nothing has been sent yet. Tell the shopkeeper to open the Dues page and tap Send on WhatsApp."
    return out


async def log_disposition(shop_id: int, customer_name: str, outcome: str, promised_date: str | None, note: str | None):
    pd = None
    if promised_date:
        try:
            pd = date.fromisoformat(promised_date)
        except ValueError:
            raise ToolError("promised_date must look like 2026-12-12.")
    pool = await init_pool()
    async with pool.acquire() as conn:
        cust = await _resolve_customer(conn, shop_id, customer_name)
        await conn.execute(
            "INSERT INTO dispositions (shop_id, customer_id, outcome, promised_date, note) VALUES ($1,$2,$3,$4,$5)",
            shop_id, cust["id"], outcome, pd, note)
    return {"customer": cust["name"], "outcome": outcome, "promised_date": promised_date}


# --------------------------------------------------------------------- briefing
async def briefing(shop_id: int):
    pool = await init_pool()
    async with pool.acquire() as conn:
        shop = await conn.fetchrow("SELECT name, owner_name FROM shops WHERE id=$1", shop_id)
        total = await conn.fetchval(
            """SELECT COALESCE(SUM(CASE WHEN kind='udhaar' THEN amount ELSE -amount END),0)
               FROM ledger_entries WHERE shop_id=$1""", shop_id)
        pending = await conn.fetchval(
            "SELECT COUNT(*) FROM pending_actions WHERE shop_id=$1 AND status='pending'", shop_id)
        promises = await conn.fetch(
            """SELECT c.name, d.promised_date FROM dispositions d JOIN customers c ON c.id=d.customer_id
               WHERE d.shop_id=$1 AND d.outcome='promised' AND d.promised_date >= current_date
               ORDER BY d.promised_date LIMIT 5""", shop_id)
    overdue = (await list_overdue(shop_id))["overdue"]
    low = (await low_stock(shop_id))["low_stock"]
    return {
        "shop": shop["name"] if shop else None,
        "total_outstanding": _num(total),
        "overdue_customers": overdue,
        "low_stock": low,
        "actions_waiting_for_approval": pending,
        "upcoming_promised_payments": [{"customer": p["name"], "date": p["promised_date"].isoformat()} for p in promises],
    }


# -------------------------------------------------------------------- call logs
async def save_call_log(shop_id: int, mode: str, transcript: list[dict], started_at):
    pool = await init_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO call_logs (shop_id, mode, transcript, started_at, ended_at) VALUES ($1,$2,$3::jsonb,$4,now())",
            shop_id, mode, json.dumps(transcript), started_at)


# -------------------------------------------------------------------- dashboard
def _status(balance, days: int, limit) -> str:
    if balance <= 0:
        return "clear"
    if days >= 30:
        return "critical"
    if days >= 7:
        return "overdue"
    return "ok"


async def dues_overview(shop_id: int):
    """Everything the dues dashboard needs, in one call."""
    pool = await init_pool()
    async with pool.acquire() as conn:
        shop = await conn.fetchrow("SELECT name, owner_name FROM shops WHERE id=$1", shop_id)
        rows = await conn.fetch(
            """
            SELECT c.id, c.name, c.language, c.phone, c.credit_limit,
                   COALESCE(SUM(CASE WHEN l.kind='udhaar' THEN l.amount ELSE -l.amount END), 0) AS balance,
                   MAX(l.created_at) FILTER (WHERE l.kind='payment') AS last_payment,
                   MIN(l.created_at) FILTER (WHERE l.kind='udhaar')  AS first_udhaar,
                   MAX(l.created_at) AS last_entry,
                   (SELECT MAX(o.created_at) FROM outbox o JOIN pending_actions p ON p.id = o.action_id
                     WHERE p.kind='reminder' AND p.shop_id=c.shop_id AND lower(p.target_name)=lower(c.name)) AS last_reminder,
                   (SELECT d.outcome || COALESCE(' ' || d.promised_date::text, '') FROM dispositions d
                     WHERE d.customer_id=c.id ORDER BY d.created_at DESC LIMIT 1) AS last_outcome
            FROM customers c LEFT JOIN ledger_entries l ON l.customer_id = c.id
            WHERE c.shop_id = $1
            GROUP BY c.id
            ORDER BY balance DESC, c.name
            """,
            shop_id,
        )
        pending = await conn.fetchval(
            "SELECT COUNT(*) FROM pending_actions WHERE shop_id=$1 AND status='pending'", shop_id)
    today = date.today()
    customers = []
    for r in rows:
        since = r["last_payment"] or r["first_udhaar"]
        days = (today - since.date()).days if since else 0
        bal = r["balance"]
        customers.append({
            "id": r["id"], "name": r["name"], "language": r["language"], "phone": r["phone"],
            "balance": _num(bal), "credit_limit": _num(r["credit_limit"]),
            "over_limit": bal > r["credit_limit"],
            "days": days if bal > 0 else None,
            "status": _status(bal, days, r["credit_limit"]),
            "last_payment": r["last_payment"].date().isoformat() if r["last_payment"] else None,
            "last_reminder": r["last_reminder"].date().isoformat() if r["last_reminder"] else None,
            "last_outcome": r["last_outcome"],
        })
    owing = [c for c in customers if c["balance"] > 0]
    buckets = {"0-6": 0, "7-14": 0, "15-29": 0, "30+": 0}
    for c in owing:
        d = c["days"]
        key = "0-6" if d < 7 else "7-14" if d < 15 else "15-29" if d < 30 else "30+"
        buckets[key] += c["balance"]
    return {
        "shop": shop["name"] if shop else None,
        "total_outstanding": sum(c["balance"] for c in owing),
        "customers_owing": len(owing),
        "overdue_count": sum(1 for c in owing if c["status"] in ("overdue", "critical")),
        "overdue_amount": sum(c["balance"] for c in owing if c["status"] in ("overdue", "critical")),
        "pending_approvals": pending,
        "aging": buckets,
        "customers": customers,
    }


async def customer_ledger(shop_id: int, customer_id: int):
    pool = await init_pool()
    async with pool.acquire() as conn:
        cust = await conn.fetchrow(
            "SELECT id, name FROM customers WHERE id=$1 AND shop_id=$2", customer_id, shop_id)
        if not cust:
            raise ToolError("No such customer.")
        rows = await conn.fetch(
            "SELECT kind, amount, note, created_at FROM ledger_entries WHERE customer_id=$1 ORDER BY created_at DESC, id DESC",
            customer_id)
    return {"customer": cust["name"], "entries": [
        {"kind": r["kind"], "amount": _num(r["amount"]), "note": r["note"],
         "date": r["created_at"].date().isoformat()} for r in rows]}


async def recent_outbox(shop_id: int, limit: int = 15):
    """Approved messages, newest first, each with a WhatsApp click-to-chat link (see app/whatsapp.py)."""
    pool = await init_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT o.id, o.to_name, o.language, o.message, o.status, o.created_at,
                      COALESCE((SELECT c.phone FROM customers c WHERE c.shop_id=o.shop_id AND lower(c.name)=lower(o.to_name)),
                               (SELECT s.phone FROM suppliers s WHERE s.shop_id=o.shop_id AND lower(s.name)=lower(o.to_name))) AS phone
               FROM outbox o WHERE o.shop_id=$1 ORDER BY o.id DESC LIMIT $2""",
            shop_id, limit)
    return {"outbox": [{"id": r["id"], "to": r["to_name"], "language": r["language"], "message": r["message"],
                        "status": r["status"], "date": r["created_at"].date().isoformat(),
                        "has_number": bool(r["phone"]), "whatsapp_url": whatsapp.link(r["phone"], r["message"])}
                       for r in rows]}


async def mark_outbox_sent(shop_id: int, outbox_id: int) -> dict:
    """The owner tapped Send in WhatsApp for this message."""
    pool = await init_pool()
    n = await pool.fetchval("UPDATE outbox SET status='sent' WHERE id=$1 AND shop_id=$2 RETURNING id", outbox_id, shop_id)
    if n is None:
        raise ToolError("No such message.")
    return {"id": outbox_id, "status": "sent"}


async def remind_customer(shop_id: int, customer_id: int) -> dict:
    """Queue a dues reminder for one customer (in their language) and return it with its WhatsApp link."""
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        c = await conn.fetchrow(
            """SELECT c.id, c.name, c.phone, c.language, s.name AS shop,
                      COALESCE((SELECT SUM(CASE WHEN kind='udhaar' THEN amount ELSE -amount END)
                                FROM ledger_entries WHERE customer_id=c.id), 0) AS balance
               FROM customers c JOIN shops s ON s.id=c.shop_id WHERE c.id=$1 AND c.shop_id=$2""", customer_id, shop_id)
        if not c:
            raise ToolError("No such customer.")
        if c["balance"] <= 0:
            raise ToolError(f"{c['name']} does not owe anything.")
        text = whatsapp.reminder_text(c["shop"], c["name"], c["balance"], c["language"])
        oid = await conn.fetchval("INSERT INTO outbox (shop_id, to_name, language, message) VALUES ($1,$2,$3,$4) RETURNING id",
                                  shop_id, c["name"], c["language"], text)
    return {"id": oid, "to": c["name"], "message": text, "has_number": bool(c["phone"]),
            "whatsapp_url": whatsapp.link(c["phone"], text)}


async def owner_summary(shop_id: int) -> dict:
    """Today's summary for the owner, with a link that opens WhatsApp to the owner's own registered number."""
    info, b = await shop_info(shop_id), await briefing(shop_id)
    pool = await init_pool()
    phone = await pool.fetchval("SELECT phone FROM shops WHERE id=$1", shop_id)
    text = whatsapp.summary_text(b, info["owner"], info["language"])
    return {"text": text, "whatsapp_url": whatsapp.link(phone, text), "has_number": bool(phone)}


# ---------------------------------------------------------------- face recognition (opt-in)

def normalise_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    digits = digits.lstrip("0") if len(digits) == 11 else digits
    if len(digits) != 10:
        raise ToolError(f"The phone number needs 10 digits, but I heard {len(digits)}. Ask the customer to repeat it.")
    return digits


async def face_gallery(shop_id: int) -> list[tuple[int, bytes]]:
    pool = await init_pool()
    rows = await pool.fetch(
        "SELECT f.customer_id, f.embedding FROM face_embeddings f "
        "JOIN customers c ON c.id = f.customer_id WHERE c.shop_id = $1 AND c.face_consent", shop_id)
    return [(r["customer_id"], bytes(r["embedding"])) for r in rows]


async def customer_card(shop_id: int, customer_id: int):
    """Everything the owner needs to know about one customer at the counter."""
    pool = await init_pool()
    async with pool.acquire() as conn:
        c = await conn.fetchrow("SELECT * FROM customers WHERE id=$1 AND shop_id=$2", customer_id, shop_id)
        if not c:
            raise ToolError("No such customer.")
        bal = await _balance(conn, customer_id)
        rows = await conn.fetch(
            "SELECT kind, amount, note, created_at FROM ledger_entries WHERE customer_id=$1 "
            "ORDER BY created_at DESC, id DESC LIMIT 5", customer_id)
        last_pay = await conn.fetchval(
            "SELECT max(created_at) FROM ledger_entries WHERE customer_id=$1 AND kind='payment'", customer_id)
        first_udhaar = await conn.fetchval(
            "SELECT min(created_at) FROM ledger_entries WHERE customer_id=$1 AND kind='udhaar'", customer_id)
    since = last_pay or first_udhaar
    days = (date.today() - since.date()).days if since and bal > 0 else None
    return {
        "customer_id": c["id"], "name": c["name"], "phone": c["phone"],
        "balance": _num(bal), "credit_limit": _num(c["credit_limit"]),
        "over_limit": bool(bal > c["credit_limit"]), "days_since_last_payment": days,
        "has_photo": c["photo"] is not None,
        "recent_entries": [{"kind": r["kind"], "amount": _num(r["amount"]), "note": r["note"],
                            "date": r["created_at"].date().isoformat()} for r in rows],
    }


async def enroll_face(shop_id: int, name: str, phone: str | None, embedding: bytes, thumbnail: bytes,
                      amount: float | None, note: str | None):
    """Save a customer's face (consent already confirmed by the caller) and optionally their first udhaar."""
    phone = normalise_phone(phone)
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        cust = await _resolve_customer(conn, shop_id, name, create=True)
        await conn.execute(
            "UPDATE customers SET phone = COALESCE($2, phone), photo = $3, face_consent = true WHERE id = $1",
            cust["id"], phone, thumbnail)
        await conn.execute("INSERT INTO face_embeddings (customer_id, embedding) VALUES ($1, $2)",
                           cust["id"], embedding)
        if amount and amount > 0:
            await conn.execute(
                "INSERT INTO ledger_entries (shop_id, customer_id, kind, amount, note) VALUES ($1,$2,'udhaar',$3,$4)",
                shop_id, cust["id"], Decimal(str(amount)), note)
    return await customer_card(shop_id, cust["id"])


async def forget_face(shop_id: int, customer_id: int) -> bool:
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        c = await conn.fetchrow("SELECT id FROM customers WHERE id=$1 AND shop_id=$2", customer_id, shop_id)
        if not c:
            return False
        await conn.execute("DELETE FROM face_embeddings WHERE customer_id=$1", customer_id)
        await conn.execute("UPDATE customers SET photo=NULL, face_consent=false WHERE id=$1", customer_id)
    return True


async def customer_photo(shop_id: int, customer_id: int) -> bytes | None:
    pool = await init_pool()
    r = await pool.fetchval("SELECT photo FROM customers WHERE id=$1 AND shop_id=$2", customer_id, shop_id)
    return bytes(r) if r else None


# ---------------------------------------------------------------- owner face and primary language
OWNER_ID = -1  # stands for "the shopkeeper" in face matches, never a real customer id
MAX_OWNER_FACES = 5


async def shop_info(shop_id: int) -> dict:
    pool = await init_pool()
    r = await pool.fetchrow(
        "SELECT name, owner_name, preferred_language, voice, has_camera, wake_prefix, wake_name, wake_sounds, owner_photo IS NOT NULL AS has_photo, "
        "(SELECT count(*) FROM owner_faces o WHERE o.shop_id = shops.id) AS faces FROM shops WHERE id=$1", shop_id)
    if not r:
        raise ToolError("No such shop.")
    from app import languages, voices, wake
    return {"shop": r["name"], "wake": {
                "prefix": r["wake_prefix"] or wake.DEFAULT_PREFIX, "name": r["wake_name"] or wake.DEFAULT_NAME,
                "sounds": wake.DEFAULT_SOUNDS if r["wake_sounds"] is None else r["wake_sounds"]}, "owner": r["owner_name"], "language": languages.normalise(r["preferred_language"]),
            "voice": voices.normalise(r["voice"]),
            "has_camera": bool(r["has_camera"]),
            "owner_has_photo": bool(r["has_photo"]), "owner_faces": int(r["faces"])}


async def set_primary_language(shop_id: int, code: str) -> str:
    from app import languages
    if code not in languages.BY_PRIMARY:
        raise ToolError(f"Unsupported language '{code}'.")
    pool = await init_pool()
    await pool.execute("UPDATE shops SET preferred_language=$2 WHERE id=$1", shop_id, code)
    return code


async def update_shop_settings(shop_id: int, name: str | None = None, owner: str | None = None,
                               language: str | None = None, voice: str | None = None,
                               wake_prefix: str | None = None, wake_name: str | None = None,
                               wake_sounds: str | None = None, has_camera: bool | None = None) -> dict:
    """Change any of the shop settings; None leaves a field as it is."""
    from app import languages, voices, wake
    if name is not None and not name.strip():
        raise ToolError("The shop name cannot be empty.")
    if owner is not None and not owner.strip():
        raise ToolError("The owner name cannot be empty.")
    if language is not None and language not in languages.BY_PRIMARY:
        raise ToolError(f"Unsupported language '{language}'.")
    if voice is not None and voice not in voices.BY_ID:
        raise ToolError(f"Unknown voice '{voice}'.")
    if any(x is not None for x in (wake_prefix, wake_name, wake_sounds)):
        cur = (await shop_info(shop_id))["wake"]  # validate the phrase as a whole, mixing new and current values
        try:
            wake.make_spec(cur["prefix"] if wake_prefix is None else wake_prefix,
                           cur["name"] if wake_name is None else wake_name,
                           cur["sounds"] if wake_sounds is None else wake_sounds)
        except ValueError as e:
            raise ToolError(str(e))
    pool = await init_pool()
    await pool.execute(
        "UPDATE shops SET name=COALESCE($2,name), owner_name=COALESCE($3,owner_name), "
        "preferred_language=COALESCE($4,preferred_language), voice=COALESCE($5,voice), "
        "wake_prefix=COALESCE($6,wake_prefix), wake_name=COALESCE($7,wake_name), wake_sounds=COALESCE($8,wake_sounds), "
        "has_camera=COALESCE($9,has_camera) WHERE id=$1",
        shop_id, name and name.strip()[:80], owner and owner.strip()[:60], language, voice,
        wake_prefix and wake_prefix.strip().lower(), wake_name and wake_name.strip(), wake_sounds, has_camera),
    return await shop_info(shop_id)


async def owner_gallery(shop_id: int) -> list[tuple[int, bytes]]:
    pool = await init_pool()
    rows = await pool.fetch("SELECT embedding FROM owner_faces WHERE shop_id=$1", shop_id)
    return [(OWNER_ID, bytes(r["embedding"])) for r in rows]


async def enroll_owner_face(shop_id: int, embedding: bytes, thumbnail: bytes, replace: bool = False) -> dict:
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        if replace:
            await conn.execute("DELETE FROM owner_faces WHERE shop_id=$1", shop_id)
        n = await conn.fetchval("SELECT count(*) FROM owner_faces WHERE shop_id=$1", shop_id)
        if n >= MAX_OWNER_FACES:
            await conn.execute("DELETE FROM owner_faces WHERE id = (SELECT min(id) FROM owner_faces WHERE shop_id=$1)", shop_id)
        await conn.execute("INSERT INTO owner_faces (shop_id, embedding) VALUES ($1,$2)", shop_id, embedding)
        await conn.execute("UPDATE shops SET owner_photo=$2 WHERE id=$1", shop_id, thumbnail)
    return await shop_info(shop_id)


async def forget_owner_face(shop_id: int) -> None:
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute("DELETE FROM owner_faces WHERE shop_id=$1", shop_id)
        await conn.execute("UPDATE shops SET owner_photo=NULL WHERE id=$1", shop_id)


async def owner_photo(shop_id: int) -> bytes | None:
    pool = await init_pool()
    r = await pool.fetchval("SELECT owner_photo FROM shops WHERE id=$1", shop_id)
    return bytes(r) if r else None


# ------------------------------------------------------------------ dealers and phone orders
def _dealer_lang(code: str | None) -> str:
    """A dealer's language as a Google code ("hi-IN"). Accepts the short seed values ("hi") and strips "-roman"."""
    from app import languages
    code = (code or "hi-IN").replace(languages.ROMAN_SUFFIX, "")
    if len(code) == 2:
        code = f"{code}-IN"
    if code not in languages.BY_CODE:
        raise ToolError(f"Unsupported language '{code}'.")
    return code


def _dealer(r) -> dict:
    return {"id": r["id"], "name": r["name"], "phone": r["phone"], "language": r["language"], "supplies": r["supplies"] or "", "company": r["company"] or ""}


async def list_dealers(shop_id: int) -> list[dict]:
    pool = await init_pool()
    rows = await pool.fetch("SELECT id, name, phone, language, supplies, company FROM suppliers WHERE shop_id=$1 ORDER BY lower(name)", shop_id)
    return [_dealer(r) for r in rows]


async def add_dealer(shop_id: int, name: str, phone: str, language: str = "hi-IN", supplies: str = "", company: str = "") -> dict:
    name = (name or "").strip()
    if not name:
        raise ToolError("Enter the dealer's name.")
    number = normalise_phone(phone)
    if not number:
        raise ToolError("Enter the dealer's 10-digit mobile number.")
    pool = await init_pool()
    try:
        r = await pool.fetchrow("INSERT INTO suppliers (shop_id, name, phone, language, supplies, company) VALUES ($1,$2,$3,$4,$5,$6) "
                                "RETURNING id, name, phone, language, supplies, company",
                                shop_id, name[:80], number, _dealer_lang(language), (supplies or "").strip()[:200] or None,
                                (company or "").strip()[:80] or None)
    except asyncpg.UniqueViolationError:
        raise ToolError(f"You already have a dealer called {name}.") from None
    return _dealer(r)


async def update_dealer(shop_id: int, dealer_id: int, name=None, phone=None, language=None, supplies=None, company=None) -> dict:
    if name is not None and not name.strip():
        raise ToolError("Enter the dealer's name.")
    number = normalise_phone(phone) if phone is not None else None
    pool = await init_pool()
    try:
        r = await pool.fetchrow(
            "UPDATE suppliers SET name=COALESCE($3,name), phone=COALESCE($4,phone), language=COALESCE($5,language), "
            "supplies=CASE WHEN $6::boolean THEN $7 ELSE supplies END, company=CASE WHEN $8::boolean THEN $9 ELSE company END "
            "WHERE id=$1 AND shop_id=$2 RETURNING id, name, phone, language, supplies, company",
            dealer_id, shop_id, name and name.strip()[:80], number, _dealer_lang(language) if language is not None else None,
            supplies is not None, (supplies or "").strip()[:200] or None,
            company is not None, (company or "").strip()[:80] or None)
    except asyncpg.UniqueViolationError:
        raise ToolError("You already have a dealer with that name.") from None
    if not r:
        raise ToolError("No such dealer.")
    return _dealer(r)


async def delete_dealer(shop_id: int, dealer_id: int) -> None:
    pool = await init_pool()
    if await pool.fetchval("DELETE FROM suppliers WHERE id=$1 AND shop_id=$2 RETURNING id", dealer_id, shop_id) is None:
        raise ToolError("No such dealer.")


def _order(r) -> dict:
    items = r["items"] if isinstance(r["items"], list) else json.loads(r["items"])
    result = r["result"] if (r["result"] is None or isinstance(r["result"], dict)) else json.loads(r["result"])
    return {"id": r["id"], "shop_id": r["shop_id"], "dealer": r["dealer_name"], "company": r["dealer_company"] or "", "dealer_phone": r["dealer_phone"],
            "language": r["language"], "items": items, "note": r["note"], "status": r["status"],
            "summary": r["summary"], "result": result, "call_uuid": r["call_uuid"],
            "created_at": r["created_at"].isoformat(), "ended_at": r["ended_at"].isoformat() if r["ended_at"] else None}


def _clean_items(items) -> list[dict]:
    if not isinstance(items, list) or not items:
        raise ToolError("Say which items and how much to order.")
    out = []
    for it in items:
        name = str((it or {}).get("item") or "").strip()
        try:
            qty = float((it or {}).get("quantity"))
        except (TypeError, ValueError):
            qty = 0
        if not name or qty <= 0:
            raise ToolError("Each item needs a name and a quantity above zero. Ask the shopkeeper how much of each item.")
        out.append({"item": name[:60], "quantity": _num(Decimal(str(qty))), "unit": str((it or {}).get("unit") or "").strip()[:20]})
    return out


async def create_dealer_order(shop_id: int, dealer_name: str, items, note: str | None = None) -> dict:
    """Start an order with a dealer. It waits for the owner's code (`check_order_code`) before any call is made."""
    items = _clean_items(items)
    dealers = await list_dealers(shop_id)
    if not dealers:
        raise ToolError("No dealers are saved yet. Ask the shopkeeper to add dealers in Settings.")
    q = (dealer_name or "").strip().lower()
    hits = [d for d in dealers if d["name"].lower() == q] or [d for d in dealers if q and (q in d["name"].lower() or d["name"].lower() in q)]
    if not hits:
        raise ToolError(f"No dealer called '{dealer_name}'. The dealers are: {', '.join(d['name'] for d in dealers)}. Ask which one.")
    if len(hits) > 1:
        raise ToolError(f"More than one dealer matches '{dealer_name}': {', '.join(d['name'] for d in hits)}. Ask which one.")
    d = hits[0]
    pool = await init_pool()
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute("UPDATE dealer_orders SET status='cancelled', ended_at=now() WHERE shop_id=$1 AND status='awaiting_otp'", shop_id)
        r = await conn.fetchrow(
            "INSERT INTO dealer_orders (shop_id, supplier_id, dealer_name, dealer_company, dealer_phone, language, items, note) "
            "VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb,$8) RETURNING *",
            shop_id, d["id"], d["name"], d["company"] or None, d["phone"], _dealer_lang(d["language"]), json.dumps(items), (note or "").strip()[:300] or None)
    return _order(r)


MAX_OTP_TRIES = 3


async def check_order_code(shop_id: int, code: str, order_id: int | None = None) -> dict:
    """The owner said a code. Right: the order moves to 'calling' and is returned. Wrong: counted; the third wrong code cancels it."""
    digits = "".join(ch for ch in str(code or "") if ch.isdigit())
    pool = await init_pool()
    problem = None  # raised after the transaction commits, otherwise the wrong-try count would be rolled back
    async with pool.acquire() as conn, conn.transaction():
        r = await conn.fetchrow(
            "SELECT * FROM dealer_orders WHERE shop_id=$1 AND status='awaiting_otp' AND ($2::int IS NULL OR id=$2) "
            "ORDER BY id DESC LIMIT 1 FOR UPDATE", shop_id, order_id)
        if not r:
            raise ToolError("There is no order waiting for a code.")
        if digits != config.DEALER_ORDER_OTP:
            tries = r["otp_attempts"] + 1
            if tries >= MAX_OTP_TRIES:
                await conn.execute("UPDATE dealer_orders SET otp_attempts=$2, status='cancelled', ended_at=now() WHERE id=$1", r["id"], tries)
                problem = "That code was wrong three times, so the order was cancelled and no call was made. Tell the shopkeeper."
            else:
                await conn.execute("UPDATE dealer_orders SET otp_attempts=$2 WHERE id=$1", r["id"], tries)
                left = MAX_OTP_TRIES - tries
                problem = f"That code does not match. {left} {'try' if left == 1 else 'tries'} left. Ask the shopkeeper to say the code again."
        else:
            r = await conn.fetchrow("UPDATE dealer_orders SET status='calling', confirmed_at=now() WHERE id=$1 RETURNING *", r["id"])
    if problem:
        raise ToolError(problem)
    return _order(r)


async def get_order(order_id: int, shop_id: int | None = None) -> dict | None:
    pool = await init_pool()
    r = await pool.fetchrow("SELECT * FROM dealer_orders WHERE id=$1 AND ($2::int IS NULL OR shop_id=$2)", order_id, shop_id)
    return _order(r) if r else None


async def list_orders(shop_id: int, limit: int = 30) -> list[dict]:
    pool = await init_pool()
    rows = await pool.fetch("SELECT * FROM dealer_orders WHERE shop_id=$1 ORDER BY id DESC LIMIT $2", shop_id, limit)
    return [_order(r) for r in rows]


async def cancel_dealer_order(shop_id: int) -> dict:
    pool = await init_pool()
    r = await pool.fetchrow("UPDATE dealer_orders SET status='cancelled', ended_at=now() WHERE id=("
                            "SELECT id FROM dealer_orders WHERE shop_id=$1 AND status='awaiting_otp' ORDER BY id DESC LIMIT 1) RETURNING *", shop_id)
    if not r:
        raise ToolError("There is no order waiting for a code.")
    return _order(r)


async def set_order_call(order_id: int, call_uuid: str) -> None:
    pool = await init_pool()
    await pool.execute("UPDATE dealer_orders SET call_uuid=$2 WHERE id=$1", order_id, call_uuid)


async def finish_order(order_id: int, status: str, summary: str, result: dict | None = None,
                       transcript: list | None = None) -> dict | None:
    """End a call that is in progress. Only the first caller wins (None if it already ended), so the call's own end and
    Plivo's hangup message cannot both write."""
    pool = await init_pool()
    r = await pool.fetchrow(
        "UPDATE dealer_orders SET status=$2, summary=$3, result=$4::jsonb, transcript=$5::jsonb, ended_at=now() "
        "WHERE id=$1 AND status='calling' RETURNING *",
        order_id, status, summary, json.dumps(result) if result is not None else None,
        json.dumps(transcript, default=str) if transcript is not None else None)
    return _order(r) if r else None
