import urllib.parse
import qrcode
from PIL import Image, ImageDraw, ImageFont
import io
import uuid
import aiohttp
from config import (
    FAMPAY_UPI_ID,
    FAMPAY_PAYEE_NAME,
    QR_DIR,
    PAYMENT_MODE,
    UPI_GATEWAY_API_URL,
    UPI_GATEWAY_API_KEY
)

def generate_payment_id() -> str:
    return uuid.uuid4().hex[:8].upper()

def generate_fampay_upi_uri(amount: float, payment_id: str) -> str:
    """
    Creates a standard UPI payment string compatible with FamPay, PhonePe, GPay, and Paytm.
    """
    params = {
        "pa": FAMPAY_UPI_ID,           # Payee UPI VPA (e.g., username@fam)
        "pn": FAMPAY_PAYEE_NAME,       # Payee Name
        "am": f"{amount:.2f}",         # Amount in INR
        "cu": "INR",                   # Currency
        "tn": f"Wallet-{payment_id}"   # Transaction reference note
    }
    return f"upi://pay?{urllib.parse.urlencode(params)}"

def create_fampay_qr_image(amount: float, payment_id: str) -> io.BytesIO:
    """
    Generates a high-quality QR code image with FamPay details and amount overlay.
    """
    upi_uri = generate_fampay_upi_uri(amount, payment_id)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
    )
    qr.add_data(upi_uri)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color="#000000", back_color="#FFFFFF").convert("RGB")

    # Add stylish header/footer canvas
    width, height = qr_img.size
    canvas_height = height + 90
    canvas = Image.new("RGB", (width, canvas_height), "#FFFFFF")

    # Paste QR in the middle
    canvas.paste(qr_img, (0, 45))

    draw = ImageDraw.Draw(canvas)
    
    # Header banner text: FamPay / UPI Payment
    header_text = f"FamPay / UPI - Pay ₹{amount:.0f}"
    footer_text = f"UPI ID: {FAMPAY_UPI_ID}"

    # Draw simple centered text
    draw.text((width // 2, 22), header_text, fill="#E65100", anchor="mm")
    draw.text((width // 2, canvas_height - 22), footer_text, fill="#37474F", anchor="mm")

    # Save to BytesIO for direct Telegram send_photo
    output_buffer = io.BytesIO()
    canvas.save(output_buffer, format="PNG")
    output_buffer.seek(0)
    return output_buffer

async def verify_utr_with_gateway(utr: str, amount: float) -> bool:
    """
    Optional auto-verification via external UPI gateway API if configured.
    """
    if PAYMENT_MODE != "gateway_api" or not UPI_GATEWAY_API_URL:
        # Default mode: manually approved or verified by admin inline
        return False

    try:
        async with aiohttp.ClientSession() as session:
            payload = {
                "key": UPI_GATEWAY_API_KEY,
                "utr": utr,
                "amount": amount
            }
            async with session.post(UPI_GATEWAY_API_URL, json=payload, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("status") in ("SUCCESS", "PAID", True)
    except Exception as e:
        print(f"Error calling UPI Gateway API: {e}")
        return False
    
    return False

