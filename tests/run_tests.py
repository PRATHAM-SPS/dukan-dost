"""Exercises every tool handler against a real PostgreSQL database (no Google keys needed).

    python tests/run_tests.py

Uses a throwaway database (dukaandost_test), created and dropped by this script.
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TEST_DB = "dukaandost_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["SHOP_ID"] = "1"

from app import config, db  # noqa: E402

# Safety: never run against anything but the throwaway test database.
assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run tests against {config.DATABASE_URL}"
from app.tools import TOOLS  # noqa: E402


class FakeParams:
    def __init__(self, name, arguments):
        self.function_name = name
        self.arguments = arguments
        self.result = None

    async def result_callback(self, result, **_):
        self.result = result


HANDLERS = {t.name: t._handler for t in TOOLS}


async def call(name, **args):
    p = FakeParams(name, args)
    await HANDLERS[name](p)
    return p.result


def check(label, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + label + (f"  {detail}" if not cond else ""))
    if not cond:
        check.failed += 1


check.failed = 0


async def main():
    await db.apply_schema(seed=True)
    await db.apply_schema(seed=True)  # idempotent

    r = await call("get_customer_balance", customer_name="ramesh")
    check("seeded balance (Ramesh owes 750)", r["balance"] == 750, r)

    r = await call("list_overdue_customers", min_days=7)
    names = [o["customer"] for o in r["overdue"]]
    check("fresh seed: Ramesh (12 days) and Sharma ji are overdue", "Ramesh" in names and "Sharma ji" in names, r)
    check("fresh seed: fully paid Anita is not overdue", "Anita" not in names, r)

    r = await call("record_udhaar", customer_name="Ramesh", amount=500, note="oil")
    check("udhaar adds to balance", r["balance_now"] == 1250, r)

    r = await call("record_payment", customer_name="Ramesh", amount=250)
    check("payment reduces balance", r["balance_now"] == 1000, r)

    r = await call("record_udhaar", customer_name="Kavita", amount=120)
    check("new customer created on udhaar", r["balance_now"] == 120, r)

    r = await call("record_payment", customer_name="Nobody", amount=10)
    check("payment for unknown customer is an error", "error" in r, r)

    r = await call("record_udhaar", customer_name="Ramesh", amount=-5)
    check("negative amount rejected", "error" in r, r)

    r = await call("get_customer_balance", customer_name="a")
    check("ambiguous name asks which one", "error" in r and "More than one" in r["error"], r)

    r = await call("list_overdue_customers", min_days=7)
    names = [o["customer"] for o in r["overdue"]]
    check("a recent payment takes Ramesh off the overdue list", "Ramesh" not in names and "Sharma ji" in names, r)

    r = await call("get_credit_advice", customer_name="Sharma ji")
    check("credit advice has a suggestion", "suggested_additional_credit" in r, r)

    r = await call("list_low_stock")
    items = [i["item"] for i in r["low_stock"]]
    check("low stock finds atta and oil", "atta" in items and "oil" in items, r)

    r = await call("update_stock", item_name="atta", change=20)
    check("stock add (6 -> 26) and no longer low", r["quantity"] == 26 and r["low"] is False, r)

    r = await call("update_stock", item_name="atta", change=-100)
    check("cannot remove more than in stock", "error" in r, r)

    r = await call("draft_reminder", customer_name="Ramesh", language="mr", message="Namaskar Ramesh, 1000 rupaye baaki aahet.")
    check("reminder drafted as pending", r.get("status") == "pending", r)
    rid = r["action_id"]

    r = await call("draft_supplier_order", supplier_name="Gupta Wholesale", item_name="oil", quantity=10,
                   language="hi", message="Gupta ji, 10 litre tel bhej dijiye.")
    oid = r["action_id"]

    r = await call("list_pending_actions")
    check("two actions waiting", len(r["pending"]) == 2, r)

    pool = await db.init_pool()
    out_before = await pool.fetchval("SELECT count(*) FROM outbox")
    check("nothing in outbox before approval", out_before == 0, out_before)

    r = await call("decide_pending_action", action_id=rid, approve=True)
    check("approve queues message", r["status"] == "queued_for_whatsapp", r)
    r = await call("decide_pending_action", action_id=oid, approve=False)
    check("reject does not send", r["status"] == "rejected", r)
    out_after = await pool.fetchval("SELECT count(*) FROM outbox")
    check("exactly one message in outbox", out_after == 1, out_after)

    r = await call("decide_pending_action", action_id=rid, approve=True)
    check("cannot approve twice", "error" in r, r)

    r = await call("log_call_disposition", customer_name="Ramesh", outcome="promised", promised_date="2999-01-01")
    check("disposition logged", r.get("outcome") == "promised", r)
    r = await call("log_call_disposition", customer_name="Ramesh", outcome="promised", promised_date="soon")
    check("bad date rejected", "error" in r, r)

    r = await call("get_morning_briefing")
    check("briefing has all sections",
          all(k in r for k in ("total_outstanding", "overdue_customers", "low_stock",
                               "actions_waiting_for_approval", "upcoming_promised_payments")), r)
    check("briefing shows the upcoming promise", len(r["upcoming_promised_payments"]) == 1, r)

    await db.save_call_log(1, "live", [{"role": "user", "text": "namaste"}], __import__("datetime").datetime.now(__import__("datetime").timezone.utc))
    n = await pool.fetchval("SELECT count(*) FROM call_logs")
    check("call log saved", n == 1, n)

    await db.close_pool()


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


if __name__ == "__main__":
    env_path = "/opt/homebrew/opt/postgresql@17/bin"
    os.environ["PATH"] = env_path + os.pathsep + os.environ["PATH"]
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not check.failed else f"\n{check.failed} FAILED")
    sys.exit(1 if check.failed else 0)
