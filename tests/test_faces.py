"""Face matching rules and the save-face consent gate. Uses a throwaway database, no camera, no Google.

    .venv/bin/python tests/test_faces.py
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
TEST_DB = "dukaandost_faces_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

import numpy as np  # noqa: E402

from app import config, db, faces, tools  # noqa: E402
from app.camera import Capture, bridge  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run against {config.DATABASE_URL}"
failed = 0


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


def vec(seed, noise=0.0, base=None):
    r = np.random.default_rng(seed)
    v = (base if base is not None else r.normal(size=128)) + noise * np.random.default_rng(seed + 99).normal(size=128)
    return (v / np.linalg.norm(v)).astype(np.float32)


def handler_of(name):
    return next(t for t in tools.TOOLS if t.name == name)


async def call(name, args):
    """Run a tool the way Pipecat does and return its result dict."""
    out = {}

    class P:
        function_name = name
        arguments = args

        async def result_callback(self, r):
            out.update(r)

    await handler_of(name).handler(P())
    return out


async def main():
    # --- matching rules
    a, b = vec(1), vec(2)
    same = vec(1, noise=0.15, base=a * 1.0)
    check("same person matches", faces.best_match(same, [(1, a), (2, b)])[0] == 1)
    check("stranger does not match", faces.best_match(vec(3), [(1, a), (2, b)]) is None)
    check("empty gallery -> no match", faces.best_match(a, []) is None)
    twin = (a + vec(7, base=a * 1.0, noise=0.05)) / 2
    twin = (twin / np.linalg.norm(twin)).astype(np.float32)
    check("two near-identical customers -> refuses to guess", faces.best_match(a, [(1, a), (2, twin)]) is None)
    check("embedding bytes round trip", np.allclose(faces.from_bytes(faces.to_bytes(a)), a))

    # --- consent gate (real DB, real tool code)
    await db.apply_schema(seed=True)
    pool = await db.init_pool()
    bridge.last_capture = Capture(vec(11), b"thumb", None)
    args = {"customer_name": "Raju Patil", "phone": "98765 43210", "consent_confirmed": True, "udhaar_amount": 500}

    r = await call("save_customer_face", args)
    check("1st call only proposes, even if the model claims consent", r.get("needs_confirmation") and not r.get("saved"), r)
    check("nothing saved after the first call", await pool.fetchval("SELECT count(*) FROM customers WHERE name='Raju Patil'") == 0)
    r = await call("save_customer_face", args)
    check("2nd call with no new spoken turn still refuses", r.get("needs_confirmation"), r)
    bridge.user_turns += 1  # the shopkeeper answers "yes"
    r = await call("save_customer_face", {**args, "consent_confirmed": False})
    check("a 'yes' turn without consent_confirmed still refuses", r.get("needs_confirmation"), r)
    r = await call("save_customer_face", args)
    check("after a spoken answer + consent it saves", r.get("saved") and r["balance"] == 500, r)
    row = await pool.fetchrow("SELECT phone, face_consent, photo FROM customers WHERE name='Raju Patil'")
    check("phone normalised, consent flag and thumbnail stored", row["phone"] == "9876543210" and row["face_consent"] and row["photo"])
    check("one embedding stored", await pool.fetchval("SELECT count(*) FROM face_embeddings") == 1)

    r = await call("save_customer_face", {**args, "customer_name": "Someone Else"})
    check("capture is consumed after saving", "error" in r, r)

    bridge.last_capture = Capture(vec(12), b"t", None)
    r = await call("save_customer_face", {**args, "customer_name": "Bad Phone", "phone": "12345"})
    check("bad phone number is rejected with a clear error", "error" in r and "10 digits" in r["error"], r)

    gallery = await db.face_gallery(1)
    check("saved face is in the gallery", len(gallery) == 1)
    bridge.last_capture = Capture(vec(11), b"t", gallery[0][0])
    r = await call("save_customer_face", {**args, "customer_name": "Dup"})
    check("an already-known face cannot be saved twice", "error" in r, r)

    # --- forgetting
    r = await call("forget_customer_face", {"customer_name": "Raju"})
    check("forget removes face data", r.get("forgotten") and await db.face_gallery(1) == [])
    row = await pool.fetchrow("SELECT photo, face_consent FROM customers WHERE name='Raju Patil'")
    check("photo and consent cleared, ledger kept", row["photo"] is None and not row["face_consent"] and
          await pool.fetchval("SELECT count(*) FROM ledger_entries l JOIN customers c ON c.id=l.customer_id WHERE c.name='Raju Patil'") == 1)
    await db.close_pool()


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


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
