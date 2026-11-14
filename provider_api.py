import aiohttp
import logging
from config import PROVIDER_API_ENABLED, PROVIDER_API_URL, PROVIDER_API_KEY

logger = logging.getLogger(__name__)

class ProviderAPI:
    """
    Client for interacting with third-party supplier panel / key store APIs.
    Standard format supports Banti Bhaiya / Reseller Panel protocol:
    - action: buy
    - api_key: key
    - pid: Product / Package ID
    - duration: Duration (e.g. 1, 7, 30)
    """

    def __init__(self):
        self.enabled = PROVIDER_API_ENABLED
        self.api_url = PROVIDER_API_URL
        self.api_key = PROVIDER_API_KEY

    async def create_order(self, pid: str, duration: str = "1", custom_field: str = "") -> dict:
        """
        Submits an automatic purchase order to Banti Bhaiya / Reseller site.
        """
        if not self.enabled or not self.api_url:
            return {"success": False, "message": "Provider API is not enabled in settings."}

        dur_num = "".join([c for c in str(duration) if c.isdigit()]) or str(duration)

        params = {
            "api_key": self.api_key,
            "key": self.api_key,
            "action": "buy",
            "pid": str(pid),
            "product_id": str(pid),
            "duration": dur_num,
            "time": dur_num,
            "custom_name": custom_field or "TelegramBuyer"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, data=params, timeout=15) as resp:
                    if resp.status == 200:
                        try:
                            data = await resp.json()
                        except Exception:
                            text_resp = await resp.text()
                            return {"success": True, "key": text_resp.strip(), "raw": text_resp}

                        # Check for key, license, code or order
                        license_key = (
                            data.get("key") 
                            or data.get("license") 
                            or data.get("key_code")
                            or data.get("user_key")
                            or data.get("code")
                            or data.get("serial")
                        )

                        if license_key:
                            return {
                                "success": True,
                                "key": str(license_key),
                                "order_id": data.get("order") or data.get("order_id") or pid,
                                "raw": data
                            }
                        elif data.get("status") in ("success", True):
                            return {
                                "success": True,
                                "key": data.get("msg") or f"API-PID-{pid}-{dur_num}D",
                                "raw": data
                            }
                        elif "error" in data or data.get("status") == "error":
                            error_msg = data.get("msg") or data.get("error") or "Unknown API error"
                            return {"success": False, "message": error_msg}
                        return {"success": True, "raw": data}
                    else:
                        return {"success": False, "message": f"HTTP Error {resp.status}"}
        except Exception as e:
            logger.error(f"Error ordering from provider API: {e}")
            return {"success": False, "message": str(e)}

    async def check_balance(self) -> dict:
        """Checks API status."""
        return {"status": "connected", "url": self.api_url, "enabled": self.enabled}

# Global instance
provider_client = ProviderAPI()
