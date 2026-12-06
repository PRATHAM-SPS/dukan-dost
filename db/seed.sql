-- Demo data for one shop. Idempotent: does nothing if shop 1 already exists.
DO $$
DECLARE
    v_shop INT;
    v_gupta INT;
    v_ramesh INT;
    v_sharma INT;
    v_anita INT;
BEGIN
    IF EXISTS (SELECT 1 FROM shops WHERE id = 1) THEN
        RETURN;
    END IF;

    INSERT INTO shops (id, name, owner_name, preferred_language)
    VALUES (1, 'Meena Kirana Store', 'Meena', 'mr') RETURNING id INTO v_shop;
    PERFORM setval(pg_get_serial_sequence('shops', 'id'), 1);

    INSERT INTO suppliers (shop_id, name, phone, language)
    VALUES (v_shop, 'Gupta Wholesale', '+910000000001', 'hi') RETURNING id INTO v_gupta;

    INSERT INTO customers (shop_id, name, phone, language, credit_limit)
    VALUES (v_shop, 'Ramesh', '+910000000011', 'mr', 1000) RETURNING id INTO v_ramesh;
    INSERT INTO customers (shop_id, name, phone, language, credit_limit)
    VALUES (v_shop, 'Sharma ji', '+910000000012', 'hi', 800) RETURNING id INTO v_sharma;
    INSERT INTO customers (shop_id, name, phone, language, credit_limit)
    VALUES (v_shop, 'Anita', '+910000000013', 'ta', 500) RETURNING id INTO v_anita;

    -- Ramesh: 750 owed, nothing repaid, oldest udhaar 12 days ago (overdue).
    INSERT INTO ledger_entries (shop_id, customer_id, kind, amount, note, created_at) VALUES
        (v_shop, v_ramesh, 'udhaar', 500, '2 kg rice, oil', now() - interval '12 days'),
        (v_shop, v_ramesh, 'udhaar', 250, 'dal', now() - interval '4 days');
    -- Sharma ji: pays late; 300 still owed.
    INSERT INTO ledger_entries (shop_id, customer_id, kind, amount, note, created_at) VALUES
        (v_shop, v_sharma, 'udhaar', 400, 'monthly groceries', now() - interval '30 days'),
        (v_shop, v_sharma, 'payment', 200, 'part payment', now() - interval '9 days'),
        (v_shop, v_sharma, 'udhaar', 100, 'sugar', now() - interval '3 days');
    -- Anita: fully paid up.
    INSERT INTO ledger_entries (shop_id, customer_id, kind, amount, note, created_at) VALUES
        (v_shop, v_anita, 'udhaar', 300, 'groceries', now() - interval '20 days'),
        (v_shop, v_anita, 'payment', 300, 'paid in full', now() - interval '18 days');

    INSERT INTO items (shop_id, name, unit, quantity, reorder_level, supplier_id) VALUES
        (v_shop, 'atta',  'kg',    6, 10, v_gupta),
        (v_shop, 'rice',  'kg',   40, 15, v_gupta),
        (v_shop, 'oil',   'litre', 3,  5, v_gupta),
        (v_shop, 'dal',   'kg',   12,  8, v_gupta),
        (v_shop, 'sugar', 'kg',   20, 10, v_gupta);
END $$;
