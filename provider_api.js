const axios = require("axios");
const config = require("./config");

class ProviderAPI {
  constructor() {
    this.enabled = config.PROVIDER_API_ENABLED;
    this.apiUrl = config.PROVIDER_API_URL;
    this.apiKey = config.PROVIDER_API_KEY;
  }

  async createOrder(pid, duration = "1", customField = "") {
    if (!this.enabled || !this.apiUrl) {
      return { success: false, message: "Provider API is not enabled in settings." };
    }

    const durNum = String(duration).replace(/\D/g, "") || String(duration);

    const params = new URLSearchParams({
      api_key: this.apiKey,
      key: this.apiKey,
      action: "buy",
      pid: String(pid),
      product_id: String(pid),
      duration: durNum,
      time: durNum,
      custom_name: customField || "TelegramBuyer",
    });

    try {
      const resp = await axios.post(this.apiUrl, params.toString(), {
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        timeout: 15000,
      });

      if (resp.status === 200) {
        const data = resp.data;
        if (typeof data === "string") {
          return { success: true, key: data.trim(), raw: data };
        }
        if (data && typeof data === "object") {
          const licenseKey =
            data.key ||
            data.license ||
            data.key_code ||
            data.user_key ||
            data.code ||
            data.serial;

          if (licenseKey) {
            return {
              success: true,
              key: String(licenseKey),
              order_id: data.order || data.order_id || pid,
              raw: data,
            };
          } else if (data.status === "success" || data.status === true) {
            return {
              success: true,
              key: data.msg || `API-PID-${pid}-${durNum}D`,
              raw: data,
            };
          } else if ("error" in data || data.status === "error") {
            const errorMsg = data.msg || data.error || "Unknown API error";
            return { success: false, message: errorMsg };
          }
          return { success: true, raw: data };
        }
        return { success: true, raw: data };
      } else {
        return { success: false, message: `HTTP Error ${resp.status}` };
      }
    } catch (e) {
      console.error("Error ordering from provider API:", e.message || e);
      return { success: false, message: e.message || String(e) };
    }
  }

  async checkBalance() {
    return { status: "connected", url: this.apiUrl, enabled: this.enabled };
  }
}

const providerClient = new ProviderAPI();

module.exports = {
  ProviderAPI,
  providerClient,
};
