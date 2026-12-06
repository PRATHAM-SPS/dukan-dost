"""WhatsApp click-to-chat links, the owner summary and customer reminders. Throwaway database.

    python tests/test_whatsapp.py
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
TEST_DB = "dukaandost_wa_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

from app import auth, config, db, whatsapp  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run against {config.DATABASE_URL}"
failed = 0


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def text_of(url):
    return parse_qs(urlparse(url).query)["text"][0]


async def main():
    check("10-digit number gets +91", whatsapp.link("9876543210", "hi").startswith("https://wa.me/919876543210?text=hi"))
    check("no number opens the contact chooser", whatsapp.link(None, "hi").startswith("https://wa.me/?text="))
    check("message is URL-encoded and round-trips", text_of(whatsapp.link("9876543210", "₹500 & more\nline 2")) == "₹500 & more\nline 2")
    check("Hindi, Marathi and English reminders", all(whatsapp.reminder_text("Meena Store", "Ramesh", 1250, lg).count("₹1,250") for lg in ("hi", "mr", "en")))

    await db.apply_schema(seed=False)
    shop_a = await auth.register("Meena", "Meena Store", "98765 43210", "secret12")
    shop_b = await auth.register("Suresh", "Suresh General", "9123456780", "secret12")
    pool = await db.init_pool()
    await db.record_entry(shop_a, "Ramesh", "udhaar", 800, "atta")
    await db.record_entry(shop_a, "Sita", "udhaar", 200, None)
    await db.record_entry(shop_a, "Sita", "payment", 200, None)  # nothing owed
    await db.record_entry(shop_b, "Ramesh", "udhaar", 70, None)
    await pool.execute("UPDATE customers SET phone='9000000001', language='hi' WHERE shop_id=$1 AND name='Ramesh'", shop_a)
    await pool.execute("UPDATE ledger_entries SET created_at=now() - interval '20 days' WHERE shop_id=$1", shop_a)
    await db.change_stock(shop_a, "Atta", 2, None)
    await pool.execute("UPDATE items SET reorder_level=5 WHERE shop_id=$1", shop_a)

    # --- owner summary goes to the owner's own registered number
    s = await db.owner_summary(shop_a)
    check("summary link opens the owner's own number", s["whatsapp_url"].startswith("https://wa.me/919876543210?text="), s["whatsapp_url"])
    check("summary has total, overdue customer and low stock", all(x in s["text"] for x in ("₹800", "Ramesh", "atta")) and "Sita" not in s["text"], s["text"])
    check("summary link carries the same text", text_of(s["whatsapp_url"]) == s["text"])
    await db.update_shop_settings(shop_a, language="en-IN")
    check("English summary for an English shop", "today's summary" in (await db.owner_summary(shop_a))["text"])
    sb = await db.owner_summary(shop_b)
    check("other shop's summary has only its own data", "₹70" in sb["text"] and "atta" not in sb["text"] and "₹800" not in sb["text"] and "Ramesh" not in sb["text"] and sb["whatsapp_url"].startswith("https://wa.me/919123456780"), sb["text"])

    # --- customer reminder
    cid = await pool.fetchval("SELECT id FROM customers WHERE shop_id=$1 AND name='Ramesh'", shop_a)
    r = await db.remind_customer(shop_a, cid)
    check("reminder goes to the customer's number in their language", r["whatsapp_url"].startswith("https://wa.me/919000000001?text=") and "₹800" in r["message"] and "नमस्ते" in r["message"], r)
    out = (await db.recent_outbox(shop_a))["outbox"]
    check("reminder is in the outbox as queued", out[0]["id"] == r["id"] and out[0]["status"] == "queued" and out[0]["has_number"], out)
    check("outbox link matches the customer's number", out[0]["whatsapp_url"] == r["whatsapp_url"])
    try:
        await db.remind_customer(shop_a, await pool.fetchval("SELECT id FROM customers WHERE name='Sita'"))
        check("no reminder for a customer who owes nothing", False)
    except db.ToolError:
        check("no reminder for a customer who owes nothing", True)
    try:
        await db.remind_customer(shop_b, cid)
        check("another shop cannot remind A's customer", False)
    except db.ToolError:
        check("another shop cannot remind A's customer", True)

    # --- mark sent, shop-scoped
    try:
        await db.mark_outbox_sent(shop_b, r["id"])
        check("another shop cannot mark A's message", False)
    except db.ToolError:
        check("another shop cannot mark A's message", True)
    await db.mark_outbox_sent(shop_a, r["id"])
    check("message marked sent", (await db.recent_outbox(shop_a))["outbox"][0]["status"] == "sent")
    check("B's outbox is empty", (await db.recent_outbox(shop_b))["outbox"] == [])

    # --- approved voice draft gets a link too (customer without a saved number opens the chooser)
    d = await db.create_pending(shop_a, "reminder", "Ramesh", "hi", "Ramesh ji, 800 baaki hai", {})
    res = await db.decide_pending(shop_a, d["action_id"], True)
    check("approving tells the assistant nothing was sent yet", "Nothing has been sent" in res.get("note", ""), res)
    top = (await db.recent_outbox(shop_a))["outbox"][0]
    check("approved draft is queued with a link", top["status"] == "queued" and "wa.me/919000000001" in top["whatsapp_url"], top)
    await db.close_pool()


if __name__ == "__main__":
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
    sys.exit(1 if failed else 0)
