"""WhatsApp without a business account: click-to-chat links.

A link like https://wa.me/919876543210?text=... opens WhatsApp (the normal app or WhatsApp Business app, on a phone
or WhatsApp Web) with the number and the message already filled in. The owner taps Send, so nothing leaves the
phone without the owner's own tap. No API, no approval, no cost. To send automatically later, replace `link()`
with a call to the WhatsApp Cloud API.
"""

from urllib.parse import quote


def link(phone: str | None, text: str) -> str:
    """The click-to-chat link. With no saved number it opens WhatsApp's own "choose a contact" screen."""
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if len(digits) == 10:
        digits = "91" + digits  # India
    return (f"https://wa.me/{digits}" if len(digits) >= 11 else "https://wa.me/") + f"?text={quote(text)}"


def money(n) -> str:
    return "₹" + format(int(round(float(n or 0))), ",")


def reminder_text(shop: str, name: str, amount, language: str = "hi") -> str:
    """A short, polite dues reminder in the customer's language (Hindi, Marathi or English)."""
    a = money(amount)
    lang = (language or "hi")[:2]
    if lang == "mr":
        return f"नमस्कार {name}, {shop} कडून आठवण: तुमचे {a} बाकी आहेत. सोयीने भरा. धन्यवाद! 🙏"
    if lang == "hi":
        return f"नमस्ते {name} जी, {shop} की तरफ से याद दिलाना था: आपका {a} बाकी है। कृपया सुविधा से चुका दें। धन्यवाद! 🙏"
    return f"Hello {name}, a gentle reminder from {shop}: {a} is pending on your account. Please pay when convenient. Thank you! 🙏"


def summary_text(b: dict, owner: str, language: str = "hi-IN") -> str:
    """The owner's daily summary from `db.briefing()`. Hinglish (Hindi in English letters) for Hindi shops, else English."""
    hindi = (language or "")[:2] == "hi"
    over, low = b["overdue_customers"], b["low_stock"]
    L = ([f"Namaste {owner}, {b['shop']} ka aaj ka summary:", f"Kul baaki udhaar: {money(b['total_outstanding'])}"] if hindi
         else [f"Hello {owner}, today's summary for {b['shop']}:", f"Total outstanding: {money(b['total_outstanding'])}"])
    if over:
        L.append("Der se baaki:" if hindi else "Overdue:")
        L += [f"- {o['customer']}: {money(o['balance'])} ({o['days_since_last_payment_or_first_udhaar']} din)" if hindi
              else f"- {o['customer']}: {money(o['balance'])} ({o['days_since_last_payment_or_first_udhaar']} days)" for o in over[:8]]
    else:
        L.append("Koi udhaar der se baaki nahi." if hindi else "Nothing is overdue.")
    if low:
        L.append("Stock kam hai: " + ", ".join(i["item"] for i in low[:8]) if hindi else "Low stock: " + ", ".join(i["item"] for i in low[:8]))
    if b["upcoming_promised_payments"]:
        L.append(("Vaade: " if hindi else "Promised payments: ")
                 + ", ".join(f"{p['customer']} ({p['date']})" for p in b["upcoming_promised_payments"]))
    if b["actions_waiting_for_approval"]:
        n = b["actions_waiting_for_approval"]
        L.append(f"{n} message aapki manzoori ka intezaar kar rahe hain." if hindi else f"{n} message(s) are waiting for your approval.")
    return "\n".join(L)
