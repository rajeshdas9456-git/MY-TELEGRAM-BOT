const crypto = require("crypto");
const QRCode = require("qrcode");
const axios = require("axios");
const config = require("./config");

function generatePaymentId() {
  return crypto.randomBytes(4).toString("hex").toUpperCase();
}

function generateFampayUpiUri(amount, paymentId) {
  const params = new URLSearchParams({
    pa: config.FAMPAY_UPI_ID,
    pn: config.FAMPAY_PAYEE_NAME,
    am: Number(amount).toFixed(2),
    cu: "INR",
    tn: `Wallet-${paymentId}`,
  });
  return `upi://pay?${params.toString()}`;
}

async function createFampayQrImage(amount, paymentId) {
  const upiUri = generateFampayUpiUri(amount, paymentId);
  return QRCode.toBuffer(upiUri, {
    type: "png",
    width: 420,
    margin: 3,
    errorCorrectionLevel: "M",
    color: {
      dark: "#000000",
      light: "#FFFFFF",
    },
  });
}

async function verifyUtrWithGateway(utr, amount) {
  if (config.PAYMENT_MODE !== "gateway_api" || !config.UPI_GATEWAY_API_URL) {
    return false;
  }

  try {
    const payload = {
      key: config.UPI_GATEWAY_API_KEY,
      utr,
      amount,
    };
    const response = await axios.post(config.UPI_GATEWAY_API_URL, payload, { timeout: 10000 });
    if (response.status === 200 && response.data) {
      return ["SUCCESS", "PAID", true].includes(response.data.status);
    }
  } catch (e) {
    console.error("Error calling UPI Gateway API:", e.message || e);
    return false;
  }

  return false;
}

module.exports = {
  generatePaymentId,
  generateFampayUpiUri,
  createFampayQrImage,
  verifyUtrWithGateway,
};
