"""Function-calling tools the voice agent can use.

Each tool is a Pipecat FunctionSchema with its handler bundled (same pattern as
pipecat's examples/function-calling/function-calling-advanced-functionschema.py).
The same list is used by both voice modes.
"""

from loguru import logger

from pipecat.adapters.llm.schemas.function_schema import FunctionSchema
from pipecat.services.llm_service import FunctionCallParams

import asyncio

from app import dealer_calls, db, faces
from app.camera import CameraError, Capture, bridge, bridge_for
from app import config


def _handler(call, s):
    """Wrap a coroutine `call(args) -> dict` as a Pipecat function-call handler."""

    async def handler(params: FunctionCallParams):
        try:
            result = await call(s, params.arguments)
        except db.ToolError as e:
            result = {"error": str(e)}
        except Exception:
            logger.exception(f"Tool {params.function_name} failed")
            result = {"error": "Something went wrong while doing that. Please try again."}
        cid = result.pop("_customer_id", None) if isinstance(result, dict) else None
        s.bridge.publish({"type": "tool", "name": params.function_name, "ok": "error" not in result})
        if params.function_name in _WRITES and "error" not in result:
            s.bridge.publish({"type": "data_changed"})
            if cid:  # the customer card on screen shows the new balance and ledger straight away
                try:
                    s.bridge.publish({"type": "face_result", "status": "known", "card": await db.customer_card(s.shop_id, cid)})
                except Exception:
                    logger.exception("Could not refresh the customer card")
        await params.result_callback(result)

    return handler


_WRITES = {"start_dealer_order", "confirm_dealer_order", "cancel_dealer_order", "save_owner_face", "save_customer_phone", "record_udhaar", "record_payment", "save_customer_face", "forget_customer_face",
           "decide_pending_action", "draft_reminder", "draft_supplier_order", "update_stock"}
_STR = {"type": "string"}
_NUM = {"type": "number"}


class Session:
    """One voice call: the shop it belongs to and that shop's event bridge."""

    def __init__(self, shop_id: int, shop_bridge=None, has_camera: bool = True):
        self.shop_id = shop_id
        self.has_camera = has_camera  # shops without a camera get no camera tools and must give a phone for new customers
        self.bridge = shop_bridge or bridge_for(shop_id)
        self.proposal: dict | None = None  # a new customer face waiting for the shopkeeper's "yes"
        self.order_turn = -1  # the shopkeeper's turn count when a dealer order was started; the code must come in a later turn


class _Def:
    def __init__(self, name, description, properties, required, call):
        self.name, self.description, self.properties, self.required, self.call = name, description, properties, required, call


def _schema(name, description, properties, required, call):
    return _Def(name, description, properties, required, call)


CAMERA_TOOLS = {"see_customer_face", "save_customer_face", "forget_customer_face", "save_owner_face"}


def make_tools(session: Session) -> list[FunctionSchema]:
    """The tool list for one call. Every tool acts on this session's shop only; a shop without a camera has no camera tools."""
    return [FunctionSchema(name=d.name, description=d.description, properties=d.properties, required=d.required,
                           handler=_handler(d.call, session))
            for d in DEFS if session.has_camera or d.name not in CAMERA_TOOLS]


DEFS = [
    _schema(
        "record_udhaar",
        "Record that the shop gave goods on credit (udhaar) to a customer. Creates the customer if new. "
        "Pass the customer's mobile number as `phone` when the shopkeeper says it.",
        {
            "customer_name": {**_STR, "description": "The customer's name as spoken."},
            "amount": {**_NUM, "description": "Amount in rupees."},
            "note": {**_STR, "description": "What was bought, optional."},
            "phone": {**_STR, "description": "The customer's 10-digit mobile number, digits only, if the shopkeeper said it."},
            "phone_unknown": {"type": "boolean", "description": "True only if the shopkeeper says this new customer has no number to give."},
        },
        ["customer_name", "amount"],
        lambda s, a: db.record_entry(s.shop_id, a["customer_name"], "udhaar", float(a["amount"]), a.get("note"),
                                     phone=a.get("phone"), need_phone=not s.has_camera, phone_unknown=bool(a.get("phone_unknown"))),
    ),
    _schema(
        "save_customer_phone",
        "Save or change a customer's mobile number when the shopkeeper says it (used for WhatsApp reminders).",
        {
            "customer_name": {**_STR, "description": "The customer's name as spoken."},
            "phone": {**_STR, "description": "10-digit mobile number, digits only."},
        },
        ["customer_name", "phone"],
        lambda s, a: db.set_customer_phone(s.shop_id, a["customer_name"], a["phone"]),
    ),
    _schema(
        "record_payment",
        "Record that a customer paid back some or all of what they owe.",
        {
            "customer_name": {**_STR, "description": "The customer's name as spoken."},
            "amount": {**_NUM, "description": "Amount paid in rupees."},
            "note": {**_STR, "description": "Optional note, e.g. UPI or cash."},
        },
        ["customer_name", "amount"],
        lambda s, a: db.record_entry(s.shop_id, a["customer_name"], "payment", float(a["amount"]), a.get("note")),
    ),
    _schema(
        "get_customer_balance",
        "Get how much a customer currently owes, their credit limit and language.",
        {"customer_name": {**_STR, "description": "The customer's name."}},
        ["customer_name"],
        lambda s, a: db.get_balance(s.shop_id, a["customer_name"]),
    ),
    _schema(
        "list_overdue_customers",
        "List customers who owe money and have not paid for a while.",
        {"min_days": {"type": "integer", "description": "Minimum days overdue. Default 7."}},
        [],
        lambda s, a: db.list_overdue(s.shop_id, int(a.get("min_days", 7))),
    ),
    _schema(
        "get_credit_advice",
        "Get repayment history and a suggested extra credit amount for a customer who asks for more udhaar.",
        {"customer_name": {**_STR, "description": "The customer's name."}},
        ["customer_name"],
        lambda s, a: db.credit_advice(s.shop_id, a["customer_name"]),
    ),
    _schema(
        "update_stock",
        "Change stock of an item. Give `change` (positive to add, negative to remove) or `set_to` (exact quantity), not both.",
        {
            "item_name": {**_STR, "description": "Item name, e.g. atta, rice, oil."},
            "change": {**_NUM, "description": "Amount to add (positive) or remove (negative)."},
            "set_to": {**_NUM, "description": "Exact quantity now in stock."},
        },
        ["item_name"],
        lambda s, a: db.change_stock(s.shop_id, a["item_name"], a.get("change"), a.get("set_to")),
    ),
    _schema(
        "list_low_stock",
        "List items at or below their reorder level, with the supplier and the supplier's language.",
        {},
        [],
        lambda s, a: db.low_stock(s.shop_id),
    ),
    _schema(
        "draft_reminder",
        "Draft a polite payment reminder to a customer, written in the customer's own language. "
        "It is NOT sent until the shopkeeper approves it with decide_pending_action.",
        {
            "customer_name": {**_STR, "description": "The customer's name."},
            "language": {**_STR, "description": "Language code of the message, e.g. hi, mr, ta, en."},
            "message": {**_STR, "description": "The full reminder text, in that language."},
        },
        ["customer_name", "language", "message"],
        lambda s, a: db.create_pending(s.shop_id, "reminder", a["customer_name"], a["language"], a["message"], {}),
    ),
    _schema(
        "draft_supplier_order",
        "Draft an order message to a supplier, written in the supplier's language. "
        "It is NOT sent until the shopkeeper approves it with decide_pending_action.",
        {
            "supplier_name": {**_STR, "description": "The supplier's name."},
            "item_name": {**_STR, "description": "Item to order."},
            "quantity": {**_NUM, "description": "Quantity to order."},
            "language": {**_STR, "description": "Language code of the message, e.g. hi, mr, ta, en."},
            "message": {**_STR, "description": "The full order text, in the supplier's language."},
        },
        ["supplier_name", "item_name", "quantity", "language", "message"],
        lambda s, a: db.create_pending(
            s.shop_id, "supplier_order", a["supplier_name"], a["language"], a["message"],
            {"item": a["item_name"], "quantity": a["quantity"]},
        ),
    ),
    _schema(
        "list_pending_actions",
        "List drafted reminders and orders that are waiting for the shopkeeper's approval.",
        {},
        [],
        lambda s, a: db.list_pending(s.shop_id),
    ),
    _schema(
        "decide_pending_action",
        "Approve (send) or reject a drafted action. Only call this after the shopkeeper has clearly said "
        "yes or no to that specific action in this conversation.",
        {
            "action_id": {"type": "integer", "description": "The action id from the draft."},
            "approve": {"type": "boolean", "description": "true to send, false to cancel."},
        },
        ["action_id", "approve"],
        lambda s, a: db.decide_pending(s.shop_id, int(a["action_id"]), bool(a["approve"])),
    ),
    _schema(
        "log_call_disposition",
        "Record the outcome of a payment follow-up with a customer.",
        {
            "customer_name": {**_STR, "description": "The customer's name."},
            "outcome": {"type": "string", "enum": ["paid", "promised", "disputed", "no_answer", "other"],
                        "description": "What happened."},
            "promised_date": {**_STR, "description": "Date the customer promised to pay, YYYY-MM-DD, optional."},
            "note": {**_STR, "description": "Short note, optional."},
        },
        ["customer_name", "outcome"],
        lambda s, a: db.log_disposition(
            s.shop_id, a["customer_name"], a["outcome"], a.get("promised_date"), a.get("note")),
    ),
    _schema(
        "get_morning_briefing",
        "Get everything for the daily spoken briefing: total owed, overdue customers, low stock, "
        "actions waiting for approval and upcoming promised payments.",
        {},
        [],
        lambda s, a: db.briefing(s.shop_id),
    ),
]


# ------------------------------------------------------------------ camera / face tools

async def _see_customer(s, _args):
    """Look through the camera: who is this, and what do they owe?

    With several faces in view (for example the shopkeeper next to a customer) the shopkeeper's own face is skipped
    and the largest remaining face is the customer.
    """
    try:
        jpeg = await s.bridge.request_snapshot()
        found = await asyncio.to_thread(faces.analyze_all, jpeg)
    except (CameraError, faces.FaceError) as e:
        s.bridge.publish({"type": "face_result", "status": "error", "message": str(e)})
        raise db.ToolError(str(e))
    gallery = [(cid, faces.from_bytes(b)) for cid, b in await db.face_gallery(s.shop_id) + await db.owner_gallery(s.shop_id)]
    matched = [(f, faces.best_match(f.embedding, gallery)) for f in found]
    others = [(f, h) for f, h in matched if not (h and h[0] == db.OWNER_ID)]
    face, hit = (others or matched)[0]
    owner_also_here = len(others) < len(matched)
    s.bridge.last_capture = Capture(face.embedding, face.thumbnail, hit[0] if hit else None)
    if len(found) > 1:
        note = ("The shopkeeper is also in view; I looked at the other person." if owner_also_here
                else "More than one face was in view; I used the largest (closest) one.")
    else:
        note = None
    if not hit:
        s.bridge.publish({"type": "face_result", "status": "new"})
        return {
            "known_customer": False,
            "next_step": "New face. Ask the shopkeeper for the customer's name and 10-digit phone number, "
                         "and confirm the customer agreed to having their photo saved. Then call save_customer_face.",
            **({"note": note} if note else {}),
        }
    if hit[0] == db.OWNER_ID:
        info = await db.shop_info(s.shop_id)
        s.bridge.publish({"type": "face_result", "status": "owner", "owner": info["owner"]})
        return {"known_customer": False, "is_owner": True, "owner_name": info["owner"],
                "note": "This is the shopkeeper themselves, not a customer. Do not mention dues."}
    card = await db.customer_card(s.shop_id, hit[0])
    s.bridge.publish({"type": "face_result", "status": "known", "card": card})
    return {"known_customer": True, "match_confidence": round(hit[1], 2), **card, **({"note": note} if note else {})}


async def _save_customer_face(s, a):
    """Two steps on purpose. The first call only proposes; saving needs a fresh spoken answer in between."""
    cap = s.bridge.fresh_capture()
    if not cap:
        raise db.ToolError("No recent face photo. Call see_customer_face first, with the customer in front of the camera.")
    if cap.matched_customer_id == db.OWNER_ID:
        raise db.ToolError("This is the shopkeeper's own face, not a customer.")
    if cap.matched_customer_id is not None:
        raise db.ToolError("This face is already saved for an existing customer. Use record_udhaar for the amount.")
    phone = db.normalise_phone(a.get("phone"))
    if not phone:
        raise db.ToolError("A 10-digit mobile number is needed. Ask for it.")
    amount = a.get("udhaar_amount") or 0
    key = (a["customer_name"].strip().lower(), phone, float(amount))
    if s.proposal is None or s.proposal["key"] != key:
        s.proposal = {"key": key, "turn": s.bridge.user_turns}
    waited = s.bridge.user_turns > s.proposal["turn"]
    if not (waited and a.get("consent_confirmed")):
        s.proposal["turn"] = min(s.proposal["turn"], s.bridge.user_turns)
        s.bridge.publish({"type": "face_result", "status": "confirm",
                        "details": {"name": a["customer_name"], "phone": phone, "amount": amount}})
        return {
            "saved": False, "needs_confirmation": True,
            "read_back": {"name": a["customer_name"], "phone_digits": " ".join(phone), "udhaar_amount": amount},
            "next_step": "Nothing is saved yet. Read the name, the phone number digit by digit and the amount back "
                         "to the shopkeeper, and ask whether the customer agreed to having their photo saved. "
                         "WAIT for the shopkeeper's spoken answer. Only if they say yes, call save_customer_face again "
                         "with the same details and consent_confirmed true.",
        }
    s.proposal = None
    card = await db.enroll_face(s.shop_id, a["customer_name"], phone, faces.to_bytes(cap.embedding),
                                cap.thumbnail, amount, a.get("note"))
    s.bridge.last_capture = None
    s.bridge.publish({"type": "face_result", "status": "saved", "card": card})
    return {"saved": True, **card}


async def _forget_customer_face(s, a):
    card = await db.get_balance(s.shop_id, a["customer_name"])
    pool = await db.init_pool()
    cid = await pool.fetchval("SELECT id FROM customers WHERE shop_id=$1 AND lower(name)=lower($2)", s.shop_id, card["customer"])
    await db.forget_face(s.shop_id, cid)
    return {"forgotten": True, "customer": card["customer"]}


DEFS += [
    _schema(
        "see_customer_face",
        "Take a photo with the shop camera and recognise the customer standing there. Use when the shopkeeper "
        "says things like 'dekho / look, how much does this person owe' or 'ye dekho, isper 500 udhaar hai'. "
        "Returns their name, phone and dues if known, or says the face is new.",
        {}, [], _see_customer),
    _schema(
        "save_customer_face",
        "Save the face from the last see_customer_face for a NEW customer, with their name and phone, and "
        "optionally the udhaar amount they owe now. The first call only proposes; it saves on a second call after "
        "the shopkeeper has said yes to the read-back and to the customer agreeing to the photo.",
        {
            "customer_name": {**_STR, "description": "Customer's name"},
            "phone": {**_STR, "description": "10-digit mobile number, digits only"},
            "consent_confirmed": {"type": "boolean", "description": "True only if the customer agreed to the photo"},
            "udhaar_amount": {**_NUM, "description": "Credit owed now in rupees, if the shopkeeper said one"},
            "note": {**_STR, "description": "What the credit was for"},
        },
        ["customer_name", "phone", "consent_confirmed"], _save_customer_face),
    _schema(
        "forget_customer_face",
        "Delete a customer's saved face and photo (their ledger stays). Use if they ask to be forgotten.",
        {"customer_name": {**_STR, "description": "Customer's name"}}, ["customer_name"], _forget_customer_face),
]


async def _end_conversation(s, _args):
    s.bridge.sleep_requested = True
    return {"ok": True, "note": "Now say ONE short goodbye sentence, exactly once (for example: Dhanyavaad, phir milenge). Do not say thanks or goodbye before or after it. You go back to sleep when you finish."}


DEFS.append(_schema(
    "end_conversation",
    "Call when the shopkeeper says they are finished (bas, ho gaya, dhanyavaad, that's all). "
    "Puts you back to sleep until they say the wake phrase again.",
    {}, [], _end_conversation))


async def _save_owner_face(s, _args):
    """The shopkeeper says 'ye meri photo hai': remember their face so it is never treated as a customer."""
    try:
        jpeg = await s.bridge.request_snapshot()
        found = await asyncio.to_thread(faces.analyze_all, jpeg)
    except (CameraError, faces.FaceError) as e:
        raise db.ToolError(str(e))
    if len(found) > 1:
        raise db.ToolError("More than one face is in view. Ask the shopkeeper to stand in front of the camera alone.")
    face = found[0]
    gallery = [(cid, faces.from_bytes(b)) for cid, b in await db.face_gallery(s.shop_id)]
    hit = faces.best_match(face.embedding, gallery)
    if hit:
        raise db.ToolError("This face is already saved as a customer, so I did not save it as the owner. "
                           "Ask the shopkeeper to stand in front of the camera alone.")
    info = await db.enroll_owner_face(s.shop_id, faces.to_bytes(face.embedding), face.thumbnail)
    s.bridge.publish({"type": "owner_saved"})
    return {"saved": True, "owner": info["owner"], "photos_saved": info["owner_faces"]}


DEFS.append(_schema(
    "save_owner_face",
    "Save the shopkeeper's own face from the camera, so they are never mistaken for a customer. Use when the "
    "shopkeeper says things like 'ye meri photo hai, save karo' while standing alone in front of the camera.",
    {}, [], _save_owner_face))


# ------------------------------------------------------------------ ordering from dealers (phone call)

async def _list_dealers(s, _args):
    dealers = await db.list_dealers(s.shop_id)
    if not dealers:
        raise db.ToolError("No dealers are saved yet. Ask the shopkeeper to add dealers (name and phone) in Settings.")
    return {"dealers": [{"name": d["name"], "company": d["company"], "supplies": d["supplies"], "language": d["language"]} for d in dealers]}


async def _start_dealer_order(s, a):
    if config.calling_missing():  # say so at once, before any OTP step or a failed order is created
        raise db.ToolError("Phone ordering to dealers is switched off in this version, so no call can be made. Tell the shopkeeper simply and "
                           "politely that you cannot phone dealers right now. Do not ask for an OTP and do not mention settings or keys.")
    order = await db.create_dealer_order(s.shop_id, a["dealer_name"], a["items"], a.get("note"))
    s.order_turn = s.bridge.user_turns
    s.bridge.publish({"type": "dealer_call", "state": "awaiting_otp", "order": dealer_calls.public(order)})
    return {"order_id": order["id"], "dealer": order["dealer"], "items": order["items"], "status": "waiting_for_otp",
            "next_step": "No call has been made. The OTP goes to the SHOPKEEPER (you are talking to them), never to the dealer: say that you have sent YOU (the shopkeeper) an OTP, and do not mention the dealer's name in that sentence. Ask them to say it. "
                         "WAIT for their spoken answer, then call confirm_dealer_order with the digits. Never say or hint at the code."}


async def _confirm_dealer_order(s, a):
    if s.bridge.user_turns <= s.order_turn:
        raise db.ToolError("Wait for the shopkeeper to say the OTP out loud first. Do not call this in the same turn.")
    order = await db.check_order_code(s.shop_id, a.get("otp"))
    s.bridge.publish({"type": "dealer_call", "state": "otp_ok", "order": dealer_calls.public(order)})
    started = await dealer_calls.start_call(order)
    return {**started, "next_step": "The OTP matched and the call to the dealer has been placed. Tell the shopkeeper you are calling "
                                    "the dealer now and will tell them as soon as the call ends, in ONE short sentence. Do NOT offer or start any other conversation, do not "
                                    "say you can talk about other things, and say nothing more until you are given the call summary."}


async def _cancel_dealer_order(s, _args):
    order = await db.cancel_dealer_order(s.shop_id)
    s.bridge.publish({"type": "dealer_call", "state": "cancelled", "order": dealer_calls.public(order)})
    return {"cancelled": True, "dealer": order["dealer"]}


async def _recent_dealer_orders(s, _args):
    orders = await db.list_orders(s.shop_id, 6)
    return {"orders": [{"dealer": o["dealer"], "items": o["items"], "status": o["status"], "summary": o["summary"], "date": o["created_at"][:10]}
                       for o in orders]}


_ITEMS = {"type": "array", "description": "What to order.", "items": {"type": "object", "properties": {
    "item": {**_STR, "description": "Item name in English letters, e.g. atta."},
    "quantity": {**_NUM, "description": "How much."},
    "unit": {**_STR, "description": "kg, packet, litre, carton, ..."}}, "required": ["item", "quantity"]}}

DEFS += [
    _schema("list_dealers", "List the dealers (suppliers) saved for this shop and what each supplies. Use it to choose who to order from.",
            {}, [], _list_dealers),
    _schema("start_dealer_order",
            "Start an order with a dealer by phone. This does NOT call: it creates the order and the shopkeeper must then say the OTP you "
            "sent them. Only the shopkeeper can order, and only the items and amounts they said.",
            {"dealer_name": {**_STR, "description": "The dealer's name as saved."}, "items": _ITEMS,
             "note": {**_STR, "description": "Anything special the shopkeeper wants said to the dealer, optional."}},
            ["dealer_name", "items"], _start_dealer_order),
    _schema("confirm_dealer_order",
            "Place the call to the dealer after the shopkeeper has said the OTP out loud. Pass the digits exactly as the shopkeeper said them. "
            "Never guess the code and never call this before the shopkeeper has answered.",
            {"otp": {**_STR, "description": "The code the shopkeeper said, digits only."}}, ["otp"], _confirm_dealer_order),
    _schema("cancel_dealer_order", "Cancel the dealer order that is waiting for an OTP (the shopkeeper changed their mind).", {}, [], _cancel_dealer_order),
    _schema("recent_dealer_orders", "What was recently ordered from dealers and how each call went.", {}, [], _recent_dealer_orders),
]


# Default tools for the default shop (single-shop tests and `python bot.py`). The server builds its own per call.
TOOLS = make_tools(Session(config.SHOP_ID, bridge))
