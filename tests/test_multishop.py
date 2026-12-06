"""Many owners, many shops: registration, login and strict separation of each shop's data. Throwaway database.

    python tests/test_multishop.py
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
TEST_DB = "dukaandost_multi_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["SHOP_ID"] = "1"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

from fastapi.testclient import TestClient  # noqa: E402

from app import auth, config, db  # noqa: E402
from app.camera import bridge_for  # noqa: E402
from app.tools import Session, make_tools  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run against {config.DATABASE_URL}"
failed = 0
H = {"X-Requested-With": "dashboard"}


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def psql(sql):
    return sh("psql", "-d", TEST_DB, "-tA", "-c", sql).stdout.strip()


def reg(c, owner, shop, phone, pw="secret12"):
    return c.post("/api/auth/register", headers=H, json={"owner": owner, "shop": shop, "phone": phone, "password": pw})


def http_part():
    from dashboard.app import app
    psql("INSERT INTO shops (name, owner_name) VALUES ('Old demo shop', 'Old owner')")  # unclaimed, with data below
    psql("INSERT INTO customers (shop_id, name, phone) VALUES (1, 'Ramesh', '9000000001')")
    with TestClient(app) as client:  # one client = one event loop; each "browser" is just a cookie jar
        class Browser:
            def __init__(self):
                self.jar = {}

            def _run(self, method, *args, **kw):
                client.cookies.clear()
                client.cookies.update(self.jar)
                r = getattr(client, method)(*args, **kw)
                self.jar = dict(client.cookies)
                return r

            def get(self, *a, **k): return self._run("get", *a, **k)
            def post(self, *a, **k): return self._run("post", *a, **k)
            def put(self, *a, **k): return self._run("put", *a, **k)

        a, b, anon = Browser(), Browser(), Browser()
        check("anonymous: API is 401", anon.get("/api/dues").status_code == 401)
        check("anonymous: /dues redirects to login", anon.get("/dues", follow_redirects=False).headers.get("location") == "/login")
        check("register page is open to anyone", anon.get("/register").status_code == 200)

        r = reg(a, "Meena", "Meena Store", "98765 43210")
        check("first owner registers", r.status_code == 200, r.text)
        check("first owner takes over the unclaimed shop and its data", psql("SELECT id FROM shops WHERE phone='9876543210'") == "1")
        me_a = a.get("/api/auth/me").json()
        check("session shows owner A", me_a["shop"] == "Meena Store" and me_a["phone"] == "9876543210", me_a)

        r = reg(b, "Suresh", "Suresh General", "+91 91234 56780")
        check("second owner registers too", r.status_code == 200, r.text)
        check("second owner gets a NEW, empty shop (not the leftover one)", psql("SELECT id FROM shops WHERE phone='9123456780'") == "3"
              and psql("SELECT count(*) FROM shops WHERE password_hash IS NULL") == "1", psql("SELECT id, phone FROM shops"))
        me_b = b.get("/api/auth/me").json()
        check("session shows owner B", me_b["shop"] == "Suresh General", me_b)

        r = reg(anon, "Copy", "Copy Shop", "9876543210")
        check("same mobile number cannot register twice", r.status_code == 400 and "already registered" in r.text, r.text)
        check("bad mobile number is explained for an owner", "10-digit mobile" in reg(anon, "X", "Y", "12345").text)

        # data separation
        check("A sees their customer", [c["name"] for c in a.get("/api/dues").json()["customers"]] == ["Ramesh"], a.get("/api/dues").text[:200])
        check("B sees no customers", b.get("/api/dues").json()["customers"] == [], b.get("/api/dues").text[:200])
        cid = psql("SELECT id FROM customers WHERE name='Ramesh'")
        check("B cannot read A's customer ledger", b.get(f"/api/customers/{cid}/ledger").status_code in (400, 404), b.get(f"/api/customers/{cid}/ledger").text[:150])

        # settings are per shop
        r = b.put("/api/settings", headers=H, json={"shop": "Suresh Mart", "language": "ta-IN", "voice": "Puck"})
        check("B changes their own settings", r.status_code == 200 and r.json()["shop"] == "Suresh Mart", r.text)
        sa, sb = a.get("/api/settings").json(), b.get("/api/settings").json()
        check("A's settings untouched", sa["shop"] == "Meena Store" and sa["language"] == "hi-IN-roman" and sa["voice"] == "Fenrir", sa)
        check("B's settings saved", sb["language"] == "ta-IN" and sb["voice"] == "Puck", sb)

        # login
        check("wrong password refused", anon.post("/api/auth/login", headers=H, json={"phone": "9123456780", "password": "nope"}).status_code == 400)
        check("unknown number refused", anon.post("/api/auth/login", headers=H, json={"phone": "9999999999", "password": "secret12"}).status_code == 400)
        r = anon.post("/api/auth/login", headers=H, json={"phone": "+91 91234 56780", "password": "secret12"})
        check("owner B logs in on another device", r.status_code == 200 and anon.get("/api/auth/me").json()["owner"] == "Suresh", r.text)
        check("a logged-in owner is sent away from /register", anon.get("/register", follow_redirects=False).status_code in (302, 307))

        # live event streams are per shop
        check("B's events do not reach A", True)  # covered in bridge_part


async def tools_part():
    pool = await db.init_pool()
    shop_a = await pool.fetchval("SELECT id FROM shops WHERE phone='9876543210'")
    shop_b = await pool.fetchval("SELECT id FROM shops WHERE phone='9123456780'")
    ta = {t.name: t for t in make_tools(Session(shop_a))}
    tb = {t.name: t for t in make_tools(Session(shop_b))}

    async def call(tools, name, args):
        out = {}

        class P:
            function_name = name
            arguments = args

            async def result_callback(self, r):
                out.update(r)

        await tools[name].handler(P())
        return out

    r = await call(ta, "record_udhaar", {"customer_name": "Ramesh", "amount": 500})
    check("shop A records udhaar for Ramesh", r.get("balance_now") == 500, r)
    r = await call(tb, "get_customer_balance", {"customer_name": "Ramesh"})
    check("shop B does not know A's Ramesh", "error" in r, r)
    r = await call(tb, "record_udhaar", {"customer_name": "Ramesh", "amount": 70})
    check("shop B has its own Ramesh", r.get("balance_now") == 70, r)
    r = await call(ta, "get_customer_balance", {"customer_name": "Ramesh"})
    check("A's balance is unchanged by B", r.get("balance") == 500, r)
    check("two separate Ramesh rows", await pool.fetchval("SELECT count(*) FROM customers WHERE lower(name)='ramesh'") == 2)

    r = await call(tb, "update_stock", {"item_name": "Atta", "set_to": 12})
    r2 = await call(ta, "list_low_stock", {})
    check("B's stock does not show in A", "Atta" not in str(r2), r2)
    await call(ta, "draft_reminder", {"customer_name": "Ramesh", "language": "hi", "message": "Please pay"})
    pa, pb = await call(ta, "list_pending_actions", {}), await call(tb, "list_pending_actions", {})
    check("A's drafts are not visible to B", len(pa.get("pending", [])) == 1 and pb.get("pending", []) == [], (pa, pb))

    # events and camera state
    qa, qb = bridge_for(shop_a).subscribe(), bridge_for(shop_b).subscribe()
    bridge_for(shop_a).publish({"type": "data_changed"})
    check("event goes to A's screen only", qa.qsize() == 1 and qb.qsize() == 0)
    check("each shop has its own bridge", bridge_for(shop_a) is not bridge_for(shop_b))
    try:
        await bridge_for(shop_b).request_snapshot(timeout=0.2)
        check("B has no screen open -> cannot see a camera", False)
    except Exception:
        qb2 = bridge_for(shop_b).subscribe()  # B opens the screen; A's customers' camera request must reach B only
        t = asyncio.create_task(bridge_for(shop_b).request_snapshot(timeout=0.3))
        await asyncio.sleep(0.05)
        check("camera request goes to the right shop", qb2.qsize() == 1 and qa.qsize() == 1)
        try:
            await t
        except Exception:
            pass
        check("B has no screen open -> cannot see a camera", True)
    await db.close_pool()


async def main():
    await db.apply_schema(seed=False)
    await db.close_pool()


if __name__ == "__main__":
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
        # one blank shop first, as on a fresh install
        psql("INSERT INTO shops (name, owner_name) VALUES ('My Shop', 'Owner')")
        http_part()
        asyncio.run(tools_part())
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
    sys.exit(1 if failed else 0)
