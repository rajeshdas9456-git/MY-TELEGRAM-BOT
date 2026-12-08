const path = require("path");
const fs = require("fs");
const dotenv = require("dotenv");

const BASE_DIR = __dirname;

// Load .env file
dotenv.config({ path: path.join(BASE_DIR, ".env") });

const BOT_TOKEN = (process.env.BOT_TOKEN || "").trim();
const ADMIN_ID = parseInt((process.env.ADMIN_ID || "0").trim() || "0", 10);

// Branding & Store Info
const STORE_NAME = process.env.STORE_NAME || "PANEL STORE FREE FIRE";
const POWERED_BY = process.env.POWERED_BY || "Duxxy";
let SUPPORT_USERNAME = process.env.SUPPORT_USERNAME || "@YourSupportHandle";
const PROOF_CHANNEL_URL = process.env.PROOF_CHANNEL_URL || "https://t.me/YourProofChannel";
const HOW_TO_USE_URL = process.env.HOW_TO_USE_URL || "https://t.me/YourTutorialGuide";
const CURRENCY = "₹";

// FamPay / UPI Details
let FAMPAY_UPI_ID = (process.env.FAMPAY_UPI_ID || "yourname@fam").trim();
const FAMPAY_PAYEE_NAME = (process.env.FAMPAY_PAYEE_NAME || "Panel Store").trim();
const PAYMENT_MODE = (process.env.PAYMENT_MODE || "manual_admin").toLowerCase().trim();
const UPI_GATEWAY_API_URL = (process.env.UPI_GATEWAY_API_URL || "").trim();
const UPI_GATEWAY_API_KEY = (process.env.UPI_GATEWAY_API_KEY || "").trim();

// External Provider / Supplier API
const PROVIDER_API_ENABLED = ["true", "1", "yes"].includes(
  (process.env.PROVIDER_API_ENABLED || "false").toLowerCase()
);
const PROVIDER_API_URL = (process.env.PROVIDER_API_URL || "").trim();
const PROVIDER_API_KEY = (process.env.PROVIDER_API_KEY || "").trim();

// Database & QR paths
const DB_PATH = path.join(BASE_DIR, "store.db");
const QR_DIR = path.join(BASE_DIR, "temp_qrs");
if (!fs.existsSync(QR_DIR)) {
  fs.mkdirSync(QR_DIR, { recursive: true });
}

module.exports = {
  BASE_DIR,
  BOT_TOKEN,
  ADMIN_ID,
  STORE_NAME,
  POWERED_BY,
  get SUPPORT_USERNAME() {
    return SUPPORT_USERNAME;
  },
  set SUPPORT_USERNAME(val) {
    SUPPORT_USERNAME = val;
  },
  PROOF_CHANNEL_URL,
  HOW_TO_USE_URL,
  CURRENCY,
  get FAMPAY_UPI_ID() {
    return FAMPAY_UPI_ID;
  },
  set FAMPAY_UPI_ID(val) {
    FAMPAY_UPI_ID = val;
  },
  FAMPAY_PAYEE_NAME,
  PAYMENT_MODE,
  UPI_GATEWAY_API_URL,
  UPI_GATEWAY_API_KEY,
  PROVIDER_API_ENABLED,
  PROVIDER_API_URL,
  PROVIDER_API_KEY,
  DB_PATH,
  QR_DIR,
};
