-- DukaanDost schema (PostgreSQL). Idempotent: safe to run repeatedly.

CREATE TABLE IF NOT EXISTS shops (
    id                  SERIAL PRIMARY KEY,
    name                TEXT NOT NULL,
    owner_name          TEXT NOT NULL,
    preferred_language  TEXT NOT NULL DEFAULT 'hi',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS customers (
    id            SERIAL PRIMARY KEY,
    shop_id       INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    phone         TEXT,
    language      TEXT NOT NULL DEFAULT 'hi',
    credit_limit  NUMERIC(12,2) NOT NULL DEFAULT 500,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS customers_shop_name_uq ON customers (shop_id, lower(name));

-- Udhaar (credit given) and payments (credit repaid). Balance = udhaar - payments.
CREATE TABLE IF NOT EXISTS ledger_entries (
    id           BIGSERIAL PRIMARY KEY,
    shop_id      INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    customer_id  INT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL CHECK (kind IN ('udhaar', 'payment')),
    amount       NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    note         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ledger_customer_idx ON ledger_entries (customer_id, created_at);

CREATE TABLE IF NOT EXISTS suppliers (
    id        SERIAL PRIMARY KEY,
    shop_id   INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name      TEXT NOT NULL,
    phone     TEXT,
    language  TEXT NOT NULL DEFAULT 'hi'
);
CREATE UNIQUE INDEX IF NOT EXISTS suppliers_shop_name_uq ON suppliers (shop_id, lower(name));

CREATE TABLE IF NOT EXISTS items (
    id             SERIAL PRIMARY KEY,
    shop_id        INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name           TEXT NOT NULL,
    unit           TEXT NOT NULL DEFAULT 'kg',
    quantity       NUMERIC(12,2) NOT NULL DEFAULT 0,
    reorder_level  NUMERIC(12,2) NOT NULL DEFAULT 0,
    supplier_id    INT REFERENCES suppliers(id) ON DELETE SET NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS items_shop_name_uq ON items (shop_id, lower(name));

-- Anything the agent wants to send to a third party waits here until the
-- shopkeeper approves it by voice (the "approval gate").
CREATE TABLE IF NOT EXISTS pending_actions (
    id           SERIAL PRIMARY KEY,
    shop_id      INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL CHECK (kind IN ('reminder', 'supplier_order')),
    target_name  TEXT NOT NULL,
    language     TEXT NOT NULL,
    message      TEXT NOT NULL,
    payload      JSONB NOT NULL DEFAULT '{}'::jsonb,
    status       TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'sent', 'rejected')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    decided_at   TIMESTAMPTZ
);

-- Approved messages. A WhatsApp sender would consume rows with status 'queued'.
CREATE TABLE IF NOT EXISTS outbox (
    id          SERIAL PRIMARY KEY,
    shop_id     INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    action_id   INT REFERENCES pending_actions(id) ON DELETE SET NULL,
    channel     TEXT NOT NULL DEFAULT 'whatsapp',
    to_name     TEXT NOT NULL,
    language    TEXT NOT NULL,
    message     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'queued',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Outcome of a reminder / collection attempt.
CREATE TABLE IF NOT EXISTS dispositions (
    id             SERIAL PRIMARY KEY,
    shop_id        INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    customer_id    INT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    outcome        TEXT NOT NULL CHECK (outcome IN ('paid', 'promised', 'disputed', 'no_answer', 'other')),
    promised_date  DATE,
    note           TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per voice session, with the transcript and which voice mode was used.
CREATE TABLE IF NOT EXISTS call_logs (
    id          SERIAL PRIMARY KEY,
    shop_id     INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    mode        TEXT NOT NULL,
    transcript  JSONB NOT NULL DEFAULT '[]'::jsonb,
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at    TIMESTAMPTZ
);

-- Face recognition for customers (opt-in). Only a numeric face embedding and a small thumbnail are
-- stored, never the full photo. face_consent must be true before anything is saved.
ALTER TABLE customers ADD COLUMN IF NOT EXISTS photo BYTEA;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS face_consent BOOLEAN NOT NULL DEFAULT false;
CREATE TABLE IF NOT EXISTS face_embeddings (
    id           BIGSERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    embedding    BYTEA NOT NULL,          -- 128 x float32 (OpenCV SFace)
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS face_embeddings_customer_idx ON face_embeddings (customer_id);

-- The shopkeeper's own face, so the camera never mistakes the owner for a customer.
ALTER TABLE shops ADD COLUMN IF NOT EXISTS owner_photo BYTEA;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS voice TEXT;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS wake_prefix TEXT;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS wake_name TEXT;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS wake_sounds TEXT;
CREATE TABLE IF NOT EXISTS owner_faces (
    id          BIGSERIAL PRIMARY KEY,
    shop_id     INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    embedding   BYTEA NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS owner_faces_shop_idx ON owner_faces (shop_id);

-- Owner account (phone + password). One owner per shop; NULL until the owner registers.
ALTER TABLE shops ADD COLUMN IF NOT EXISTS phone TEXT;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS password_hash TEXT;
ALTER TABLE shops ALTER COLUMN preferred_language SET DEFAULT 'hi-IN-roman';
-- Each owner registers with their own mobile number: one shop per number.
CREATE UNIQUE INDEX IF NOT EXISTS shops_phone_uq ON shops (phone) WHERE phone IS NOT NULL;

-- Does this shop have a camera at the counter? If not, the assistant asks for each customer's name and phone by voice.
ALTER TABLE shops ADD COLUMN IF NOT EXISTS has_camera BOOLEAN NOT NULL DEFAULT true;

-- Dealers are the existing suppliers table; `supplies` says what each one sells.
ALTER TABLE suppliers ADD COLUMN IF NOT EXISTS supplies TEXT;
ALTER TABLE suppliers ADD COLUMN IF NOT EXISTS company TEXT;

-- Orders placed with a dealer by phone call. The owner approves each with a code before the call is made.
CREATE TABLE IF NOT EXISTS dealer_orders (
    id            SERIAL PRIMARY KEY,
    shop_id       INT NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    supplier_id   INT REFERENCES suppliers(id) ON DELETE SET NULL,
    dealer_name   TEXT NOT NULL,
    dealer_phone  TEXT,
    language      TEXT NOT NULL DEFAULT 'hi-IN',
    items         JSONB NOT NULL,                      -- [{"item": "atta", "quantity": 20, "unit": "kg"}]
    note          TEXT,
    status        TEXT NOT NULL DEFAULT 'awaiting_otp', -- awaiting_otp | calling | ordered | not_ordered | no_answer | failed | cancelled
    otp_attempts  INT NOT NULL DEFAULT 0,
    call_uuid     TEXT,
    summary       TEXT,                                 -- what the dealer said, for the owner
    result        JSONB,                                -- outcome, available / unavailable items, price, delivery
    transcript    JSONB,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmed_at  TIMESTAMPTZ,
    ended_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS dealer_orders_shop_idx ON dealer_orders (shop_id, id DESC);
ALTER TABLE dealer_orders ADD COLUMN IF NOT EXISTS dealer_company TEXT;
