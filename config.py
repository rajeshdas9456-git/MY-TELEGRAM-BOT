import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Load .env file
load_dotenv(BASE_DIR / ".env")

# Telegram Bot
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0").strip() or 0)

# Branding & Store Info
STORE_NAME = os.getenv("STORE_NAME", "PANEL STORE FREE FIRE")
POWERED_BY = os.getenv("POWERED_BY", "Duxxy")
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@YourSupportHandle")
PROOF_CHANNEL_URL = os.getenv("PROOF_CHANNEL_URL", "https://t.me/YourProofChannel")
HOW_TO_USE_URL = os.getenv("HOW_TO_USE_URL", "https://t.me/YourTutorialGuide")
CURRENCY = "₹"

# FamPay / UPI Details
FAMPAY_UPI_ID = os.getenv("FAMPAY_UPI_ID", "yourname@fam").strip()
FAMPAY_PAYEE_NAME = os.getenv("FAMPAY_PAYEE_NAME", "Panel Store").strip()
PAYMENT_MODE = os.getenv("PAYMENT_MODE", "manual_admin").lower().strip()
UPI_GATEWAY_API_URL = os.getenv("UPI_GATEWAY_API_URL", "").strip()
UPI_GATEWAY_API_KEY = os.getenv("UPI_GATEWAY_API_KEY", "").strip()

# External Provider / Supplier API
PROVIDER_API_ENABLED = os.getenv("PROVIDER_API_ENABLED", "false").lower() in ("true", "1", "yes")
PROVIDER_API_URL = os.getenv("PROVIDER_API_URL", "").strip()
PROVIDER_API_KEY = os.getenv("PROVIDER_API_KEY", "").strip()

# Database path
DB_PATH = BASE_DIR / "store.db"
QR_DIR = BASE_DIR / "temp_qrs"
QR_DIR.mkdir(exist_ok=True)

