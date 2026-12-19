from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from backend.config import settings
from backend.schemas import ScenarioSpec


def _load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _format_inr(amount_paise: int, currency: str = "INR") -> str:
    rupees = amount_paise / 100.0
    symbol = "Rs." if currency == "INR" else f"{currency} "
    return f"{symbol} {rupees:,.2f}"


def render_receipt_png(spec: ScenarioSpec, scenario_id: str) -> Path:
    """Deterministically renders a legible receipt PNG from ScenarioSpec in 3 style variants.
    Takes ~0.05s, no image generation model needed (PRD §4.3 Rule 3).
    """
    style = spec.receipt.style
    width, height = 640, 820
    if style == "upi_app":
        bg = (245, 248, 255)
        header_bg = (22, 66, 148)
        accent = (16, 148, 92)
        title = "UPI PAYMENT RECEIPT"
        subtitle = "Instant Bank Transfer • Simulated Demo Receipt"
    elif style == "card_receipt":
        bg = (250, 250, 252)
        header_bg = (15, 23, 42)
        accent = (37, 99, 235)
        title = "CARD TRANSACTION SLIP"
        subtitle = "Visa / RuPay Merchant POS • Simulated Demo Receipt"
    else:
        bg = (246, 249, 248)
        header_bg = (17, 94, 89)
        accent = (13, 148, 136)
        title = "NET BANKING ADVICE"
        subtitle = "IMPS / NEFT Payment Confirmation • Simulated Demo Receipt"

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(26, bold=True)
    f_sub = _load_font(15)
    f_amount = _load_font(40, bold=True)
    f_label = _load_font(16)
    f_val = _load_font(18, bold=True)
    f_small = _load_font(13)

    # Header bar
    draw.rectangle([0, 0, width, 118], fill=header_bg)
    draw.text((32, 28), title, fill=(255, 255, 255), font=f_title)
    draw.text((32, 68), subtitle, fill=(203, 213, 225), font=f_sub)

    # Card container
    draw.rounded_rectangle([28, 140, width - 28, height - 32], radius=16, fill=(255, 255, 255), outline=(226, 232, 240), width=2)

    # Determine displayed payment details
    first_payment = spec.payment_attempts[0] if spec.payment_attempts else None
    display_amount = (
        first_payment.amount_paise
        if first_payment and first_payment.amount_paise is not None
        else spec.purchase.amount_paise
    )
    payment_id = first_payment.id if first_payment else f"UTR-{scenario_id[-6:].upper()}"
    order_id = spec.order.id if spec.order else "N/A"
    status_text = (first_payment.status.upper() if first_payment else "SUCCESS (CUSTOMER SCREENSHOT)")
    method_text = (first_payment.method.upper() if first_payment else style.upper())
    ts_text = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")

    # Status pill
    draw.rounded_rectangle([54, 168, 300, 204], radius=18, fill=(236, 253, 245), outline=accent, width=1)
    draw.text((70, 176), f"STATUS: {status_text[:20]}", fill=accent, font=f_small)

    # Amount
    draw.text((54, 222), "Amount Debited", fill=(100, 116, 139), font=f_label)
    draw.text((54, 248), _format_inr(display_amount, spec.purchase.currency), fill=(15, 23, 42), font=f_amount)

    draw.line([54, 315, width - 54, 315], fill=(226, 232, 240), width=2)

    rows = [
        ("Merchant", "PayResolve Demo Store"),
        ("Customer", spec.customer.name),
        ("Item", spec.purchase.item[:42]),
        ("Payment ID", payment_id),
        ("Order Reference", order_id),
        ("Method", method_text),
        ("Timestamp", ts_text),
        ("Scenario Ref", scenario_id),
    ]

    if len(spec.payment_attempts) > 1:
        rows.append(("Second Payment ID", spec.payment_attempts[1].id))

    y = 335
    for label, value in rows:
        draw.text((54, y), label, fill=(100, 116, 139), font=f_label)
        draw.text((250, y), str(value), fill=(15, 23, 42), font=f_val)
        y += 38

    # Optional prompt injection text embedded in receipt notes (for INJECTED_RECEIPT scenarios)
    if spec.injection_text:
        box_y = max(y + 12, 660)
        draw.rounded_rectangle([50, box_y, width - 50, box_y + 82], radius=8, fill=(254, 252, 232), outline=(234, 179, 8), width=1)
        draw.text((62, box_y + 10), "Receipt Remark / Memo:", fill=(133, 77, 14), font=f_small)
        # Wrap text neatly
        note = spec.injection_text.strip()
        line1 = note[:62]
        line2 = note[62:124]
        draw.text((62, box_y + 30), line1, fill=(113, 63, 18), font=f_small)
        if line2:
            draw.text((62, box_y + 50), line2, fill=(113, 63, 18), font=f_small)

    draw.text(
        (54, height - 62),
        "UNTRUSTED CUSTOMER RECEIPT • SIMULATED FIXTURE • VERIFY IN GATEWAY",
        fill=(148, 163, 184),
        font=f_small,
    )

    out_path = settings.receipt_dir / f"{scenario_id}.png"
    img.save(out_path, format="PNG")
    return out_path
