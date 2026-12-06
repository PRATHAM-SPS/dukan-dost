"""Shops without a camera: no camera tools, a different prompt, and name + phone by voice. Throwaway database.

    python tests/test_nocamera.py
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
TEST_DB = "dukaandost_nocam_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

from fastapi.testclient import TestClient  # noqa: E402

from app import auth, config, db  # noqa: E402
from app.prompts import build_system_prompt  # noqa: E402
from app.tools import CAMERA_TOOLS, Session, make_tools  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run against {config.DATABASE_URL}"
failed = 0
H = {"X-Requested-With": "dashboard"}


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


async def call(tools, name, args):
    out = {}

    class P:
        function_name = name
        arguments = args

        async def result_callback(self, r):
            out.update(r)

    await next(t for t in tools if t.name == name).handler(P())
    return out


async def main():
    # --- prompt and tool list
    cam, nocam = build_system_prompt("hi-IN-roman", camera=True), build_system_prompt("hi-IN-roman", camera=False)
    check("camera prompt still has the camera rules", "see_customer_face" in cam and "save_owner_face" in cam)
    check("no-camera prompt has no camera tools or face talk", not any(w in nocam for w in ("see_customer_face", "save_customer_face", "save_owner_face", "is_owner", "Dekho")), nocam[:60])
    check("no-camera prompt asks for name and phone", "mobile number" in nocam and "phone_unknown" in nocam and "no camera" in nocam)
    check("both prompts keep the rest (approval, wake)", all("Approval before anything is sent" in x and "Hey Pant" in x for x in (cam, nocam)))
    on, off = make_tools(Session(1)), make_tools(Session(1, has_camera=False))
    check("camera shop has every tool", {t.name for t in on} >= CAMERA_TOOLS and len(on) == len(off) + len(CAMERA_TOOLS))
    check("no-camera shop has none of the camera tools", not ({t.name for t in off} & CAMERA_TOOLS))

    # --- settings
    await db.apply_schema(seed=False)
    shop = await auth.register("Meena", "Meena Store", "9876543210", "secret12")
    check("a new shop has a camera by default", (await db.shop_info(shop))["has_camera"] is True)
    info = await db.update_shop_settings(shop, has_camera=False)
    check("camera can be turned off and stays off", info["has_camera"] is False and (await db.shop_info(shop))["has_camera"] is False)
    check("other settings do not flip it", (await db.update_shop_settings(shop, name="Meena Mart"))["has_camera"] is False)

    # --- ledger by voice: name + phone
    t = make_tools(Session(shop, has_camera=False))
    r = await call(t, "record_udhaar", {"customer_name": "Ramesh", "amount": 500})
    check("new customer without a phone is refused with what to ask", "error" in r and "mobile number" in r["error"], r)
    check("nothing was created by the refused call", await db.get_balance_safe(shop, "Ramesh") if hasattr(db, "get_balance_safe") else
          await (await db.init_pool()).fetchval("SELECT count(*) FROM customers WHERE shop_id=$1", shop) == 0)
    r = await call(t, "record_udhaar", {"customer_name": "Ramesh", "amount": 500, "phone": "98765 11111", "note": "atta"})
    check("name + spoken phone records the udhaar and saves the number", r.get("balance_now") == 500 and r.get("phone_saved") == "9876511111", r)
    r = await call(t, "record_udhaar", {"customer_name": "Ramesh", "amount": 100})
    check("a known customer needs no phone again", r.get("balance_now") == 600, r)
    r = await call(t, "record_udhaar", {"customer_name": "Sita", "amount": 50, "phone": "12345"})
    check("a bad phone is explained", "error" in r and "10 digits" in r["error"], r)
    r = await call(t, "record_udhaar", {"customer_name": "Sita", "amount": 50, "phone_unknown": True})
    check("owner can say there is no number", r.get("balance_now") == 50, r)
    r = await call(t, "save_customer_phone", {"customer_name": "Sita", "phone": "+91 90000 22222"})
    check("owner can add a number later", r.get("phone_saved") == "9000022222", r)
    r = await call(t, "record_payment", {"customer_name": "Ramesh", "amount": 200})
    check("payments never need a phone", r.get("balance_now") == 400, r)
    pool = await db.init_pool()
    check("numbers are stored on the customers", await pool.fetchval("SELECT phone FROM customers WHERE name='Sita'") == "9000022222")
    check("WhatsApp link then uses the spoken number", "wa.me/919876511111" in (await db.remind_customer(shop, await pool.fetchval("SELECT id FROM customers WHERE name='Ramesh'")))["whatsapp_url"])

    # a camera shop is unchanged: a new customer needs no phone
    shop2 = await auth.register("Suresh", "Suresh General", "9123456780", "secret12")
    r = await call(make_tools(Session(shop2)), "record_udhaar", {"customer_name": "Gopal", "amount": 70})
    check("camera shops can still add a customer by name alone", r.get("balance_now") == 70, r)
    await db.close_pool()


def http_part():
    from dashboard.app import app
    with TestClient(app) as c:
        r = c.post("/api/auth/register", headers=H, json={"owner": "A", "shop": "S", "phone": "9000000011", "password": "secret12"})
        check("register for the HTTP checks", r.status_code == 200, r.text)
        check("config says camera on", c.get("/api/config").json()["has_camera"] is True)
        check("rejects a non-boolean", c.put("/api/settings", headers=H, json={"has_camera": "no"}).status_code == 422)
        r = c.put("/api/settings", headers=H, json={"has_camera": False})
        check("settings turn the camera off", r.status_code == 200 and r.json()["has_camera"] is False and c.get("/api/config").json()["has_camera"] is False, r.text)
        check("scan is refused with a clear message", c.post("/api/face/scan", headers={**H, "Content-Type": "image/jpeg"}, content=b"x").status_code == 409)
        check("saving the owner's photo is refused", c.post("/api/owner/face", headers={**H, "Content-Type": "image/jpeg"}, content=b"x").status_code == 409)
        c.put("/api/settings", headers=H, json={"has_camera": True})
        check("turned back on, scan is allowed again (bad image, not a 409)", c.post("/api/face/scan", headers={**H, "Content-Type": "image/jpeg"}, content=b"x").status_code != 409)


if __name__ == "__main__":
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
        http_part()
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
    sys.exit(1 if failed else 0)
