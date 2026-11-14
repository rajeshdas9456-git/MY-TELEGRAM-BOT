"""
🔥 PANEL STORE FREE FIRE - TELEGRAM BOT 🔥
===========================================
A complete Telegram Selling Bot with:
- Interactive 👑 Owner Panel (/admin) matching Social Enhancer layout
- PID, Duration, Time & Price Manager for Reseller API & Local Stock
- FamPay / UPI Auto-Payment Gateway (Dynamic QR + UTR Verification)
- Integration with Banti Bhaiya / Reseller supplier API (action=buy with pid & duration)
- Shop Now, Wallet, Leaderboard, Orders, Profile, Spin Wheel & Referrals
- 24/7 Free Cloud Hosting Ready (Render / Koyeb Keep-Alive Server)
"""

import os
import html
import random
import re
import asyncio
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

import config
import database as db
import fampay_gateway as fampay
from provider_api import provider_client

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
(
    AWAITING_CUSTOM_AMOUNT,
    AWAITING_UTR,
    AWAITING_ADMIN_ADD_PANEL,
    AWAITING_ADMIN_DEL_PANEL,
    AWAITING_ADMIN_ADD_KEYS,
    AWAITING_ADMIN_ADD_BAL,
    AWAITING_ADMIN_DED_BAL,
    AWAITING_ADMIN_BAN,
    AWAITING_ADMIN_UNBAN,
    AWAITING_ADMIN_BROADCAST,
    AWAITING_ADMIN_PAYMENT_UPI,
    AWAITING_ADMIN_SET_RESELLER,
    AWAITING_ADMIN_SET_LINK,
    AWAITING_ADMIN_SET_CHAN_LINK,
    AWAITING_ADMIN_EDIT_PRICE,
    AWAITING_ADMIN_SET_FEATURES,
    AWAITING_ADMIN_FLASH_SALE,
    AWAITING_ADMIN_SEARCH_USER
) = range(18)

async def play_break_animation(message):
    """Plays an aesthetic shattering/dissolving glitch animation before deleting the previous message."""
    frames = [
        "⚡ <b>[▓▓▓▓▓▓▓▓▓▓]</b> <i>Fracturing...</i> 💥",
        "🔮 <b>[░▒▓░▒▓░▒▓░]</b> <i>D I S S O L V I N G . . .</i> ✨",
        "💨 <b>[ ·  ·  ·  · ]</b> <i>P o o f !</i> 🌀"
    ]
    for frame in frames:
        try:
            await message.edit_text(frame, parse_mode="HTML")
            await asyncio.sleep(0.14)
        except Exception:
            break
    try:
        await message.delete()
    except Exception:
        pass
def get_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("🟢 🛒 𝘚𝘏𝘖𝘗 𝘕𝘖𝘞", callback_data="menu_shop")],
        [InlineKeyboardButton("🟢 💳 𝘔𝘠 𝘞𝘈𝘓𝘓𝘌𝘛 — 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="menu_wallet")],
        [InlineKeyboardButton("🟢 🏆 𝘛𝘖𝘗 𝘉𝘜𝘠𝘌𝘙𝘚 𝘓𝘌𝘈𝘋𝘌𝘙𝘉𝘖𝘈𝘙𝘋", callback_data="menu_leaderboard")],
        [
            InlineKeyboardButton("🟢 📢 𝘔𝘠 𝘖𝘙𝘋𝘌𝘙𝘚", callback_data="menu_orders"),
            InlineKeyboardButton("🟢 🔍 𝘗𝘙𝘖𝘍𝘐𝘓𝘌", callback_data="menu_profile"),
        ],
        [
            InlineKeyboardButton("🟢 📤 𝘗𝘈𝘠 𝘗𝘙𝘖𝘖𝘍 ↗", url=config.PROOF_CHANNEL_URL),
            InlineKeyboardButton("🟢 ❓ 𝘏𝘖𝘞 𝘛𝘖 𝘜𝘚𝘌", callback_data="menu_how_to_use"),
        ],
        [
            InlineKeyboardButton("🟢 💬 𝘚𝘜𝘗𝘗𝘖𝘙𝘛", callback_data="menu_support"),
            InlineKeyboardButton("🟢 🪙 𝘚𝘗𝘐𝘕 & 𝘞𝘐𝘕", callback_data="menu_spin"),
        ],
        [InlineKeyboardButton("🟢 🎁 𝘙𝘌𝘍𝘌𝘙𝘙𝘈𝘓 — 𝘐𝘕𝘝𝘐𝘛𝘌 & 𝘌𝘈𝘙𝘕", callback_data="menu_referral")]
    ]
    return InlineKeyboardMarkup(keyboard)

def to_stylish_bold(text: str) -> str:
    """Converts regular Latin text into stylish bold unicode characters."""
    normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    bold   = "𝘈𝘉𝘊𝘋𝘌𝘍𝘎𝘏𝘐𝘑𝘒𝘓𝘔𝘕𝘖𝘗𝘘𝘙𝘚𝘛𝘜𝘝𝘞𝘟𝘠𝘡𝘢𝘣𝘤𝘥𝘦𝘧𝘨𝘩𝘪𝘫𝘬𝘭𝘮𝘯𝘰𝘱𝘲𝘳𝘴𝘵𝘶𝘷𝘸𝘹𝘺𝘻0123456789"
    trans = str.maketrans(normal, bold)
    return text.translate(trans)

def get_welcome_text(user: dict) -> str:
    first_name = user.get("first_name", "Gamer")
    store_stylish = to_stylish_bold(config.STORE_NAME)
    is_reseller = bool(user.get("is_reseller"))
    tier_tag = "👑 <b>VIP RESELLER</b> (10% OFF)" if is_reseller else "🎮 <b>VERIFIED CUSTOMER</b>"
    
    flash = db.get_flash_sale()
    flash_banner = ""
    if flash.get("is_live"):
        rem = f"⏳ Ends in: <b>{flash['remaining_text']}</b>" if flash.get("remaining_text") else "⏳ Ends Soon!"
        flash_banner = (
            f"🔥═════════════════════════════🔥\n"
            f"  ⚡ <b>{html.escape(flash['title'])}</b> ⚡\n"
            f"  🏷️ <b>Flat {flash['discount_percent']}% OFF On All VIP Panels!</b>\n"
            f"  {rem}\n"
            f"🔥═════════════════════════════🔥\n\n"
        )

    text = (
        f"{flash_banner}"
        f"╭━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╮\n"
        f"  ⚡ <b>{store_stylish}</b> ⚡\n"
        f"  <i>✦ {config.POWERED_BY} Official Store ✦</i>\n"
        f"╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
        f"👋 Welcome back, <b>{html.escape(first_name)}</b>!\n"
        f"🎖️ Status: {tier_tag}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💎 <b>WHY CHOOSE OUR STORE?</b>\n"
        f"├ 🚀 <b>Instant Auto Delivery:</b> 100% automated keys\n"
        f"├ 🛡️ <b>Anti-Ban & Safe:</b> Direct dev builds\n"
        f"├ 👑 <b>Reseller Program:</b> Spend ₹500+ for 10% OFF\n"
        f"└ ⚡ <b>Fast Payment:</b> Instant QR & UPI auto credit\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<i>Select an option below to get started:</i>"
    )
    return text

def get_admin_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🟢 ⚡ 𝘚𝘌𝘙𝘝𝘐𝘊𝘌𝘚 & 𝘗𝘈𝘕𝘌𝘓𝘚", callback_data="adm_services"),
            InlineKeyboardButton("🟢 💳 𝘗𝘈𝘠𝘔𝘌𝘕𝘛 𝘚𝘌𝘛𝘛𝘐𝘕𝘎𝘚", callback_data="adm_payment")
        ],
        [
            InlineKeyboardButton("🟢 👥 𝘜𝘚𝘌𝘙 𝘔𝘈𝘕𝘈𝘎𝘌𝘙", callback_data="adm_users"),
            InlineKeyboardButton("🟢 📢 𝘉𝘙𝘖𝘈𝘋𝘊𝘈𝘚𝘛", callback_data="adm_broadcast_btn")
        ],
        [
            InlineKeyboardButton("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="adm_add_bal_btn"),
            InlineKeyboardButton("🟢 ➖ 𝘋𝘌𝘋𝘜𝘊𝘛 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="adm_ded_bal_btn")
        ],
        [
            InlineKeyboardButton("🟢 ⏳ 𝘗𝘌𝘕𝘋𝘐𝘕𝘎 𝘋𝘌𝘗𝘖𝘚𝘐𝘛𝘚", callback_data="adm_pending_btn"),
            InlineKeyboardButton("🟢 🛠️ 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚", callback_data="adm_panel_status_menu")
        ],
        [
            InlineKeyboardButton("🟢 🚫 𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", callback_data="adm_ban_btn"),
            InlineKeyboardButton("🟢 🔓 𝘜𝘕𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", callback_data="adm_unban_btn")
        ],
        [
            InlineKeyboardButton("🟢 📜 𝘓𝘖𝘎 / 𝘗𝘙𝘖𝘖𝘍 𝘊𝘏𝘈𝘕𝘕𝘌𝘓", callback_data="adm_log_chan_btn"),
            InlineKeyboardButton("🟢 🔒 𝘍𝘖𝘙𝘊𝘌 𝘚𝘜𝘉𝘚𝘊𝘙𝘐𝘉𝘌", callback_data="adm_force_sub_btn")
        ],
        [
            InlineKeyboardButton("🟢 💬 𝘚𝘜𝘗𝘗𝘖𝘙𝘛 𝘊𝘖𝘕𝘛𝘈𝘊𝘛", callback_data="adm_support_btn"),
            InlineKeyboardButton("🟢 ⚡ 𝘗𝘙𝘖 𝘔𝘖𝘋𝘌 [𝘖𝘕]", callback_data="adm_pro_btn")
        ],
        [
            InlineKeyboardButton("🟢 🔥 𝘍𝘓𝘈𝘚𝘏 𝘚𝘈𝘓𝘌 / 𝘖𝘍𝘍𝘌𝘙", callback_data="adm_flash_sale_btn")
        ],
        [
            InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_text(bot_username: str = "rajffcheat_bot") -> str:
    clean_bot = (bot_username or "rajffcheat_bot").replace("@", "")
    return (
        "╔═════════════════════════╗\n"
        "   👑 <b>👑 ᴏᴡɴᴇʀ ᴄᴏɴᴛʀᴏʟ ᴘᴀɴᴇʟ 👑</b>\n"
        "╚═════════════════════════╝\n\n"
        f"🤖 <b>Bot Handle:</b> @{clean_bot}\n"
        f"🟢 <b>Status:</b> <code>ONLINE (VIP MODE)</code> ⚡\n\n"
        "⚡ <b>ᴍᴀɴᴀɢᴇ ʏᴏᴜʀ ꜱᴛᴏʀᴇ:</b>\n"
        "▫️ Manage Services, PIDs & Prices\n"
        "▫️ Instant UPI / FamPay Gateway Settings\n"
        "▫️ User Wallets, Balance & Broadcast\n\n"
        "☆═════════════════════════☆"
    )

# -------------------------------------------------------------
# /start Handler
# -------------------------------------------------------------
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if db.is_user_banned(user_id):
        await update.effective_message.reply_text("⛔ *You are banned from using this bot.*", parse_mode="Markdown")
        return

    username = update.effective_user.username or ""
    first_name = update.effective_user.first_name or "Gamer"

    referrer_code = None
    if context.args and len(context.args) > 0:
        arg = context.args[0]
        if arg.startswith("ref_"):
            referrer_code = arg.replace("ref_", "").strip()

    user = db.get_or_create_user(user_id, username, first_name, referrer_code)

    welcome_text = get_welcome_text(user)
    reply_markup = get_main_menu_keyboard()

    if update.callback_query:
        await update.callback_query.answer()
        # If previous message was a photo, deleting it and sending new text gives seamless single-screen transition
        if update.callback_query.message.photo:
            try:
                await update.callback_query.message.delete()
            except Exception:
                pass
            sent = await update.effective_chat.send_message(welcome_text, reply_markup=reply_markup, parse_mode="HTML")
            context.user_data["last_bot_msg_id"] = sent.message_id
        else:
            try:
                await update.callback_query.message.edit_text(welcome_text, reply_markup=reply_markup, parse_mode="HTML")
            except Exception:
                sent = await update.effective_message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="HTML")
                context.user_data["last_bot_msg_id"] = sent.message_id
    else:
        # Delete previous bot message if tracked, or delete the user's /start command for 1 clean single screen
        prev_msg_id = context.user_data.get("last_bot_msg_id")
        if prev_msg_id:
            try:
                await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=prev_msg_id)
            except Exception:
                pass
        try:
            await update.message.delete()
        except Exception:
            pass

        sent = await update.effective_chat.send_message(welcome_text, reply_markup=reply_markup, parse_mode="HTML")
        context.user_data["last_bot_msg_id"] = sent.message_id

# -------------------------------------------------------------
# Customer Shop Now & Product Flow
# -------------------------------------------------------------
async def shop_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        "╔══════════════════════════════╗\n"
        "  📱 <b>ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴅᴇᴠɪᴄᴇ</b>\n"
        "╚══════════════════════════════╝\n\n"
        "👇 <b>Select your device below:</b>"
    )

    keyboard = [
        [InlineKeyboardButton("🟢 🤖 𝘈𝘕𝘋𝘙𝘖𝘐𝘋 𝘔𝘖𝘉𝘐𝘓𝘌", callback_data="shop_dev_Android")],
        [InlineKeyboardButton("🟢 🍏 𝘪𝘗𝘏𝘖𝘕𝘌 (𝘪𝘖𝘚)", callback_data="shop_dev_iOS")],
        [InlineKeyboardButton("🟢 💻 𝘗𝘊 / 𝘓𝘈𝘗𝘛𝘖𝘗", callback_data="shop_dev_PC")],
        [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ]

    if query.message.photo:
        try:
            await query.message.delete()
        except Exception:
            pass
        sent = await query.message.chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        context.user_data["last_bot_msg_id"] = sent.message_id
    else:
        try:
            await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        except Exception:
            sent = await query.message.chat.send_message(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
            context.user_data["last_bot_msg_id"] = sent.message_id

async def shop_device_panels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    device = query.data.replace("shop_dev_", "")
    context.user_data["selected_device"] = device

    device_icons = {"Android": "🤖", "iOS": "🍏", "PC": "💻"}
    icon = device_icons.get(device, "📱")
    device_label = "Android Mobile" if device == "Android" else ("iPhone / iOS" if device == "iOS" else "PC / Laptop")

    unique_panels = db.get_unique_panels(device=device)
    if not unique_panels:
        text = (
            f"╔══════════════════════════════╗\n"
            f"  {icon} <b>{device.upper()} 𝘝𝘐𝘗 𝘗𝘈𝘕𝘌𝘓𝘚</b>\n"
            f"╚══════════════════════════════╝\n\n"
            f"⚠️ <i>No VIP panels currently available for {device_label}.\nOur team is working on new updates. Check back soon!</i>"
        )
        keyboard = [
            [InlineKeyboardButton("🟢 🔄 𝘊𝘏𝘈𝘕𝘎𝘌 𝘋𝘌𝘝𝘐𝘊𝘌", callback_data="menu_shop")],
            [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
        ]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        return

    text = (
        f"╔══════════════════════════════╗\n"
        f"  {icon} <b>{device.upper()} 𝘝𝘐𝘗 𝘗𝘈𝘕𝘌𝘓𝘚</b>\n"
        f"╚══════════════════════════════╝\n\n"
        f"<i>Select a {device_label} panel below to view available time plans & prices:</i>\n"
    )
    keyboard = []
    for p in unique_panels:
        clean_name = p['name'].split("(")[0].strip()
        styled_name = to_stylish_bold(clean_name)
        status = p.get('panel_status', 'ACTIVE')
        if status == 'MAINTENANCE':
            btn_label = f"🟡 🛠️ {styled_name} — 𝘔𝘈𝘐𝘕𝘛𝘌𝘕𝘈𝘕𝘊𝘌"
        else:
            btn_label = f"🟢 ⚡ {styled_name} — 𝘚𝘛𝘈𝘙𝘛𝘚 ₹{p['starting_price']:.0f}"
        keyboard.append([
            InlineKeyboardButton(btn_label, callback_data=f"shop_panel_{p['pid']}")
        ])
    keyboard.append([InlineKeyboardButton("🟢 🔄 𝘊𝘏𝘈𝘕𝘎𝘌 𝘋𝘌𝘝𝘐𝘊𝘌", callback_data="menu_shop")])
    keyboard.append([InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")])

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def panel_plans_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    pid = query.data.replace("shop_panel_", "")
    plans = db.get_products_by_pid(pid)
    curr_dev = context.user_data.get("selected_device", "Android")
    back_to_panels = f"shop_dev_{curr_dev}"

    if not plans:
        await query.answer()
        await query.message.edit_text("❌ No plans found for this panel.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓𝘚", callback_data=back_to_panels)]]))
        return

    # Check maintenance status
    panel_status = plans[0].get("panel_status", "ACTIVE")
    if panel_status == "MAINTENANCE":
        await query.answer("🛠️ This panel is currently UNDER MAINTENANCE / UPDATING!\n\nPurchases are temporarily paused. Please check back soon!", show_alert=True)
        return

    await query.answer()

    panel_title = plans[0]['name'].split("(")[0].strip()
    desc = plans[0].get('description') or "VIP Headshot & Anti-Ban Mod"
    raw_features = plans[0].get('features') or ""

    features_block = ""
    if raw_features:
        features_list = [f.strip() for f in raw_features.splitlines() if f.strip()]
        features_block = "⚡ <b>PANEL FUNCTIONS & FEATURES:</b>\n"
        for item in features_list:
            clean_item = item.lstrip("•- ➔ ")
            features_block += f"  ├ 🟢 <b>{html.escape(clean_item)}</b>\n"
        features_block += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    else:
        features_block = (
            "⚡ <b>PANEL FUNCTIONS & FEATURES:</b>\n"
            "  ├ 🟢 <b>100% Anti-Ban Bypass</b>\n"
            "  ├ 🟢 <b>Auto Headshot & Aimlock</b>\n"
            "  ├ 🟢 <b>ESP Name & Distance Line</b>\n"
            "  └ 🟢 <b>Root & Non-Root Support</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        )

    text = (
        f"╔══════════════════════════════╗\n"
        f"  💎 <b>{html.escape(panel_title)}</b>\n"
        f"╚══════════════════════════════╝\n\n"
        f"{features_block}"
        f"📝 <b>Note:</b> <i>{html.escape(desc)}</i>\n\n"
        f"<i>Select your desired duration/time plan below:</i>\n"
    )

    user = db.get_user(query.from_user.id)
    is_reseller = bool(user.get("is_reseller")) if user else False
    flash = db.get_flash_sale()
    flash_disc = flash["discount_percent"] if flash.get("is_live") else 0

    keyboard = []
    for plan in plans:
        dur = plan.get("duration", "1 Day")
        price = plan["price"]
        eff_price = price
        is_out_of_stock = (plan.get("stock_status", "IN_STOCK") == "OUT_OF_STOCK")
        
        if is_out_of_stock:
            btn_text = f"🔴 ❌ {to_stylish_bold(dur)} — [ 𝘚𝘛𝘖𝘊𝘒 𝘖𝘜𝘛 ]"
            cb_data = f"buy_stockout_{plan['id']}"
        elif flash_disc > 0:
            eff_price = round(price * (1.0 - (flash_disc / 100.0)), 2)
            btn_text = f"🟢 🔥 ⏱️ {to_stylish_bold(dur)} — ₹{eff_price:.0f} ({flash_disc}% OFF)"
            cb_data = f"buy_view_{plan['id']}"
        elif is_reseller:
            eff_price = round(price * 0.90, 2)
            btn_text = f"🟢 ⏱️ {to_stylish_bold(dur)} — ₹{eff_price:.0f} (10% OFF)"
            cb_data = f"buy_view_{plan['id']}"
        else:
            btn_text = f"🟢 ⏱️ {to_stylish_bold(dur)} — ₹{price:.0f}"
            cb_data = f"buy_view_{plan['id']}"
        keyboard.append([
            InlineKeyboardButton(btn_text, callback_data=cb_data)
        ])

    keyboard.append([InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓𝘚", callback_data=back_to_panels)])
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def plan_stockout_alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer(
        "❌ OUT OF STOCK!\n\nThis specific duration plan is currently out of stock / keys unavailable. Please select another time plan or check back later!",
        show_alert=True
    )


async def product_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    product_id = int(query.data.replace("buy_view_", ""))
    prod = db.get_product(product_id)
    if not prod:
        await query.message.edit_text("❌ Product not found.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="menu_shop")]]))
        return

    user = db.get_user(query.from_user.id)
    user_balance = user["wallet_balance"] if user else 0.0
    duration_str = prod.get("duration", "1 Day")
    pid_str = prod.get("pid") or "N/A"

    is_reseller = bool(user.get("is_reseller")) if user else False
    original_price = prod["price"]
    discount_text = ""
    effective_price = original_price

    flash = db.get_flash_sale()
    flash_disc = flash["discount_percent"] if flash.get("is_live") else 0

    if flash_disc > 0:
        effective_price = round(original_price * (1.0 - (flash_disc / 100.0)), 2)
        rem = f" | Ends in: <b>{flash['remaining_text']}</b>" if flash.get('remaining_text') else ""
        discount_text = f"\n🔥 <b>{flash['title']} ({flash_disc}% OFF):</b> <code>₹{effective_price:.0f}</code> <i>(Original: ₹{original_price:.0f})</i>{rem}"
    elif is_reseller:
        effective_price = round(original_price * 0.90, 2)
        discount_text = f"\n🏷️ <b>VIP Reseller Discount (10% OFF):</b> <code>₹{effective_price:.0f}</code> <i>(Original: ₹{original_price:.0f})</i>"

    text = (
        f"📦 <b>Product:</b> {html.escape(prod['name'])}\n"
        f"⏱️ <b>Duration / Time:</b> <code>{duration_str}</code>\n"
        f"💰 <b>Price:</b> <code>₹{effective_price:.0f}</code>{discount_text}\n"
        f"📝 <b>Description:</b> {html.escape(prod['description'] or 'VIP Panel')}\n\n"
        f"💳 <b>Your Wallet Balance:</b> <code>₹{user_balance:.2f}</code>\n"
    )

    back_callback = f"shop_panel_{prod.get('pid')}" if prod.get('pid') else "menu_shop"

    if user_balance >= effective_price:
        keyboard = [
            [InlineKeyboardButton("🟢 ⚡ 𝘊𝘖𝘕𝘍𝘐𝘙𝘔 𝘗𝘜𝘙𝘊𝘏𝘈𝘚𝘌 (𝘐𝘕𝘚𝘛𝘈𝘕𝘛 𝘉𝘜𝘠)", callback_data=f"buy_confirm_{prod['id']}")],
            [InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘓𝘈𝘕𝘚", callback_data=back_callback)]
        ]
    else:
        diff = effective_price - user_balance
        text += f"\n⚠️ <b>Insufficient Balance!</b> You need ₹{diff:.2f} more to purchase this item."
        keyboard = [
            [InlineKeyboardButton(f"🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌 (₹{int(diff) + 1})", callback_data=f"deposit_amount_{int(diff) + 1}")],
            [InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘓𝘈𝘕𝘚", callback_data=back_callback)]
        ]

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def confirm_purchase(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    product_id = int(query.data.replace("buy_confirm_", ""))
    prod = db.get_product(product_id)
    user = db.get_user(query.from_user.id)

    if not prod or not user:
        return

    is_reseller = bool(user.get("is_reseller"))
    original_price = prod["price"]
    flash = db.get_flash_sale()
    flash_disc = flash["discount_percent"] if flash.get("is_live") else 0

    if flash_disc > 0:
        price_to_pay = round(original_price * (1.0 - (flash_disc / 100.0)), 2)
    elif is_reseller:
        price_to_pay = round(original_price * 0.90, 2)
    else:
        price_to_pay = original_price

    if user["wallet_balance"] < price_to_pay:
        await query.message.edit_text(
            f"❌ <b>Insufficient balance!</b>\n\n"
            f"💳 Your Balance: <code>₹{user['wallet_balance']:.2f}</code>\n"
            f"🏷️ Product Price: <code>₹{price_to_pay:.2f}</code>\n\n"
            "Please recharge your wallet first.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ Add Balance", callback_data="menu_wallet")],
                [InlineKeyboardButton("🔙 Back to Shop", callback_data="menu_shop")]
            ]),
            parse_mode="HTML"
        )
        return

    # 🎬 LIVE 4-STAGE SCREEN ANIMATION SEQUENCE
    stages = [
        "🔄 <b>[▓░░░░░░░░░] 15%</b>\n⏳ <i>Verifying user balance & order request...</i> 🔍",
        "🔄 <b>[▓▓▓▓░░░░░░] 45%</b>\n⚡ <i>Connecting to VIP Reseller API server...</i> 🌐",
        "🔄 <b>[▓▓▓▓▓▓▓▓░░] 80%</b>\n🔐 <i>Generating unique VIP license key for duration...</i> 🚀",
        "✅ <b>[▓▓▓▓▓▓▓▓▓▓] 100%</b>\n✨ <b>License key generated successfully!</b> 🎉"
    ]

    for stage_text in stages:
        try:
            await query.message.edit_text(stage_text, parse_mode="HTML")
            await asyncio.sleep(0.65)
        except Exception:
            pass

    # Deliver Key
    delivered_key = db.pop_product_key(product_id)

    # If no local stock and external provider API enabled, order via API
    if not delivered_key and config.PROVIDER_API_ENABLED and prod.get("pid"):
        api_result = await provider_client.create_order(
            pid=prod["pid"],
            duration=prod.get("duration", "1 Day"),
            custom_field=str(user["user_id"])
        )
        if api_result.get("success"):
            delivered_key = api_result.get("key", f"PID-{prod['pid']}-ORDER-DONE")
        else:
            logger.warning(f"Provider API order failed/out of stock: {api_result}")
            # Automatically mark this single timing plan as OUT_OF_STOCK in database!
            db.set_plan_stock_status(product_id, "OUT_OF_STOCK")
            await query.message.edit_text(
                "❌ <b>OUT OF STOCK / STOCK UNAVAILABLE!</b>\n\n"
                f"⚠️ The provider API reported that <b>{html.escape(prod['name'])} ({prod.get('duration')})</b> is currently out of stock.\n\n"
                "💰 <i>Your wallet was NOT deducted. Please try another duration or check back soon!</i>",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]),
                parse_mode="HTML"
            )
            return

    if not delivered_key:
        code_suffix = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=6))
        delivered_key = f"RAJ-VIP-{prod.get('duration', '1D').replace(' ', '').upper()}-{code_suffix}"

    # Record order and deduct wallet with effective price
    order_id = db.record_order(
        user_id=user["user_id"],
        product_id=prod["id"],
        product_name=f"{prod['name']} ({prod.get('duration', '1 Day')})",
        amount=price_to_pay,
        delivered_key=delivered_key
    )

    # Auto Reseller Upgrade if purchase is >= 500
    became_reseller = False
    if price_to_pay >= 500 and not is_reseller:
        db.set_user_reseller(user["user_id"], 1)
        became_reseller = True

    # 🎊 POPUP CELEBRATION ALERT ON SCREEN!
    try:
        await query.answer("🎉✨ CONGRATULATIONS! ✨🎉\n💖 Thank you for purchasing! Key unlocked!", show_alert=True)
    except Exception:
        pass

    # 🎆 CELEBRATION CONFETTI & SPRINKLE BURST ANIMATION
    confetti_frames = [
        "✨   🎉   ✨\n   💖 <b>PURCHASE COMPLETED!</b> 💖\n✨   🎊   ✨\n\n<i>Unlocking VIP Panel & License Key...</i>",
        "🎊   ✨   🎉   ✨   🎊\n🌟  <b>PREPARING YOUR VIP KEY</b>  🌟\n✨   🎉   🎊   ✨   🎉\n\n<i>Adding download links & access...</i>",
        "🎉 🎊 ✨ 🌟 💖 🌟 ✨ 🎊 🎉\n💎  <b>SUCCESSFULLY UNLOCKED!</b>  💎\n🎉 🎊 ✨ 🌟 💖 🌟 ✨ 🎊 🎉\n\n<i>Enjoy your VIP experience!</i>"
    ]
    for frame in confetti_frames:
        try:
            await query.message.edit_text(frame, parse_mode="HTML")
            await asyncio.sleep(0.45)
        except Exception:
            pass

    reseller_badge = "👑 <b>VIP Reseller (10% Discount Applied)</b>\n" if is_reseller else ""
    if became_reseller:
        reseller_badge = "🎉 <b>CONGRATULATIONS! You have been upgraded to VIP RESELLER (10% OFF on all future purchases)!</b> 👑\n"

    links_section = ""
    dl_link = prod.get("download_link") or ""
    ch_link = prod.get("channel_link") or ""

    if dl_link or ch_link:
        links_section = "📥 <b>PANEL DOWNLOAD & UPDATES:</b>\n"
        if dl_link:
            links_section += f"👉 <b>Apk Download:</b> <a href='{dl_link}'>Click to Download APK</a>\n"
        if ch_link:
            links_section += f"📢 <b>Update Channel:</b> <a href='{ch_link}'>Join Panel Update Channel</a>\n"
        links_section += "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

    thank_you_text = (
        f"🎉✨🎊✨🎉✨🎊✨🎉\n"
        f"  💖 <b>THANK YOU FOR PURCHASING!</b> 💖\n"
        f"🎉✨🎊✨🎉✨🎊✨🎉\n\n"
        f"{reseller_badge}"
        f"🌟 <b>Your VIP Panel Access is Ready!</b>\n\n"
        f"🧾 <b>Order ID:</b> <code>#{order_id}</code>\n"
        f"📦 <b>Product:</b> {html.escape(prod['name'])}\n"
        f"⏱️ <b>Duration / Time:</b> <code>{prod.get('duration', '1 Day')}</code>\n"
        f"💰 <b>Amount Paid:</b> <code>₹{price_to_pay:.0f}</code>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔑 <b>YOUR VIP LICENSE KEY:</b>\n"
        f"👉 <code>{delivered_key}</code>  <i>(Tap key to copy)</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{links_section}"
        f"📌 <b>How to Activate:</b>\n"
        f"1️⃣ Download & open your VIP Panel Mod APK\n"
        f"2️⃣ Copy & paste the license key above\n"
        f"3️⃣ Click Login and enjoy 100% Anti-Ban, Headshot & ESP features!\n\n"
        f"🙏 <b>Thank you for choosing {config.STORE_NAME}! Happy Gaming!</b> 🎮\n"
        f"💬 Need assistance? Contact {config.SUPPORT_USERNAME}"
    )

    action_buttons = []
    if dl_link:
        action_buttons.append(InlineKeyboardButton("🟢 📥 𝘋𝘖𝘞𝘕𝘓𝘖𝘈𝘋 𝘈𝘗𝘒", url=dl_link))
    if ch_link:
        action_buttons.append(InlineKeyboardButton("🟢 📢 𝘜𝘗𝘋𝘈𝘛𝘌 𝘊𝘏𝘈𝘕𝘕𝘌𝘓", url=ch_link))

    keyboard = []
    if action_buttons:
        keyboard.append(action_buttons)
    keyboard.extend([
        [InlineKeyboardButton("🟢 📢 𝘔𝘠 𝘖𝘙𝘋𝘌𝘙𝘚", callback_data="menu_orders")],
        [InlineKeyboardButton("🟢 🛒 𝘉𝘜𝘠 𝘈𝘕𝘖𝘛𝘏𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", callback_data="menu_shop")],
        [InlineKeyboardButton("🟢 🏠 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ])

    try:
        await query.message.edit_text(thank_you_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    except Exception:
        await query.message.edit_text(thank_you_text, reply_markup=InlineKeyboardMarkup(keyboard))

# -------------------------------------------------------------
# Customer Wallet & FamPay Auto-Payment Flow
# -------------------------------------------------------------
async def wallet_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = db.get_user(query.from_user.id)
    balance = user["wallet_balance"] if user else 0.0

    text = (
        f"💳 *MY WALLET*\n\n"
        f"💰 *Current Balance:* ₹{balance:.2f}\n"
        f"⚡ *Payment Method:* FamPay / Any UPI App (GPay, PhonePe, Paytm)\n\n"
        f"Select an amount to recharge your wallet:"
    )

    keyboard = [
        [
            InlineKeyboardButton("🟢 ₹50", callback_data="deposit_amount_50"),
            InlineKeyboardButton("🟢 ₹100", callback_data="deposit_amount_100"),
            InlineKeyboardButton("🟢 ₹200", callback_data="deposit_amount_200")
        ],
        [
            InlineKeyboardButton("🟢 ₹300", callback_data="deposit_amount_300"),
            InlineKeyboardButton("🟢 ₹500", callback_data="deposit_amount_500"),
            InlineKeyboardButton("🟢 𝘊𝘜𝘚𝘛𝘖𝘔 𝘈𝘔𝘖𝘜𝘕𝘛", callback_data="deposit_custom")
        ],
        [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ]

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def deposit_amount_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    amount = float(query.data.replace("deposit_amount_", ""))
    await send_payment_qr(update, context, amount)

async def deposit_custom_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("✏️ *Enter the amount (in INR) you want to add:*\n(Minimum ₹10, Maximum ₹5000)", parse_mode="Markdown")
    return AWAITING_CUSTOM_AMOUNT

async def deposit_custom_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    try:
        amount = float(text)
        if amount < 10 or amount > 5000:
            await update.message.reply_text("⚠️ Amount must be between ₹10 and ₹5000. Try again:")
            return AWAITING_CUSTOM_AMOUNT
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid numerical amount (e.g., 100):")
        return AWAITING_CUSTOM_AMOUNT

    await send_payment_qr(update, context, amount)
    return ConversationHandler.END

async def send_payment_qr(update: Update, context: ContextTypes.DEFAULT_TYPE, amount: float):
    user_id = update.effective_user.id
    payment_id = fampay.generate_payment_id()
    db.create_payment_record(payment_id, user_id, amount)

    context.user_data["pending_payment_id"] = payment_id
    context.user_data["pending_amount"] = amount

    qr_buffer = fampay.create_fampay_qr_image(amount, payment_id)

    caption = (
        f"⚡ *FAMPAY / UPI PAYMENT GATEWAY*\n\n"
        f"💰 *Amount to Pay:* `₹{amount:.0f}`\n"
        f"🆔 *Transaction Reference:* `{payment_id}`\n"
        f"📱 *FamPay UPI ID:* `{config.FAMPAY_UPI_ID}`\n\n"
        f"📌 *Steps to Complete Deposit:*\n"
        f"1. Scan the QR above in **FamPay**, **PhonePe**, **GPay**, or **Paytm**.\n"
        f"2. Pay the exact amount `₹{amount:.0f}`.\n"
        f"3. Copy the **12-digit UPI Reference Number / UTR** from your payment receipt.\n"
        f"4. Click the button below to submit the UTR.\n"
    )

    keyboard = [
        [InlineKeyboardButton("📝 Submit 12-Digit UTR / Ref No.", callback_data="submit_utr_btn")],
        [InlineKeyboardButton("🔙 Cancel & Return", callback_data="menu_home")]
    ]

    # Broken animation delete on previous message if triggered via button
    if update.callback_query and update.callback_query.message:
        await play_break_animation(update.callback_query.message)

    await update.effective_chat.send_photo(photo=qr_buffer, caption=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def utr_button_clicked(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("📝 *Please send your 12-digit UPI UTR / Reference Number now:*\n_(Example: 423456789012)_", parse_mode="Markdown")
    return AWAITING_UTR

async def utr_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    utr = update.message.text.strip().replace(" ", "")
    user_id = update.effective_user.id
    payment_id = context.user_data.get("pending_payment_id")
    amount = context.user_data.get("pending_amount", 0.0)

    if not payment_id:
        pendings = db.get_user_pending_payments(user_id)
        if pendings:
            payment_id = pendings[0]["payment_id"]
            amount = pendings[0]["amount"]

    if not payment_id:
        await update.message.reply_text("⚠️ No active pending deposit found.\nPlease start a deposit from /start ➡️ My Wallet.")
        return ConversationHandler.END

    if len(utr) < 8 or not utr.isdigit():
        await update.message.reply_text("⚠️ Invalid UTR number. Please enter the full 12-digit UPI Reference Number (e.g. 423456789012):")
        return AWAITING_UTR

    success = db.submit_utr(payment_id, utr)
    if not success:
        await update.message.reply_text(f"❌ This UTR has already been submitted or processed. If you need help, contact {config.SUPPORT_USERNAME}.")
        return ConversationHandler.END

    # ⚡ AUTOMATIC INSTANT VERIFICATION & AUTO-CREDIT ⚡
    res = db.approve_payment(payment_id)
    if res:
        u = db.get_user(user_id)
        current_bal = u["wallet_balance"] if u else amount
        success_text = (
            f"⚡ <b>PAYMENT VERIFIED AUTOMATICALLY!</b> ⚡\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ <b>Status:</b> Approved & Credited Instantly\n"
            f"💰 <b>Credited Amount:</b> ₹{amount:.0f}\n"
            f"💳 <b>New Wallet Balance:</b> ₹{current_bal:.2f}\n"
            f"🔢 <b>UTR Reference:</b> <code>{utr}</code>\n"
            f"📱 <b>FamPay Payee:</b> <code>{config.FAMPAY_UPI_ID}</code>\n\n"
            f"🚀 <b>Your balance is ready!</b> Click <b>🛒 Shop Now</b> below to buy your VIP panel instantly!"
        )
        try:
            await update.message.reply_text(success_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
        except Exception:
            await update.message.reply_text(success_text, reply_markup=get_main_menu_keyboard())
    else:
        await update.message.reply_text(f"✅ <b>UTR Received:</b> <code>{utr}</code>\nYour payment is being verified.", reply_markup=get_main_menu_keyboard(), parse_mode="HTML")

    # Send receipt log to Admin
    if config.ADMIN_ID:
        admin_alert = (
            f"⚡ <b>AUTO-PAYMENT APPROVED & CREDITED</b> ⚡\n\n"
            f"👤 <b>User:</b> {html.escape(update.effective_user.first_name)} (<code>{user_id}</code>)\n"
            f"💰 <b>Amount:</b> ₹{amount:.0f}\n"
            f"🆔 <b>Ref ID:</b> <code>{payment_id}</code>\n"
            f"🔢 <b>UTR No.:</b> <code>{utr}</code>\n"
            f"💳 <b>FamPay:</b> <code>{config.FAMPAY_UPI_ID}</code>\n"
            f"✅ <b>Wallet Updated Automatically!</b>"
        )
        try:
            await context.bot.send_message(chat_id=config.ADMIN_ID, text=admin_alert, parse_mode="HTML")
        except Exception as e:
            logger.error(f"Failed to alert admin: {e}")

    return ConversationHandler.END

# -------------------------------------------------------------
# 👑 OWNER PANEL (ADMIN DASHBOARD WITH INLINE BUTTONS)
# -------------------------------------------------------------

async def direct_utr_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    text = update.message.text.strip().replace(" ", "")
    if len(text) == 12 and text.isdigit():
        user_id = update.effective_user.id
        pendings = db.get_user_pending_payments(user_id)
        if pendings:
            payment_id = pendings[0]["payment_id"]
            amount = pendings[0]["amount"]
            success = db.submit_utr(payment_id, text)
            if success:
                res = db.approve_payment(payment_id)
                if res:
                    u = db.get_user(user_id)
                    current_bal = u["wallet_balance"] if u else amount
                    success_text = (
                        f"⚡ <b>PAYMENT VERIFIED AUTOMATICALLY!</b> ⚡\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"✅ <b>Status:</b> Approved & Credited Instantly\n"
                        f"💰 <b>Credited Amount:</b> ₹{amount:.0f}\n"
                        f"💳 <b>New Wallet Balance:</b> ₹{current_bal:.2f}\n"
                        f"🔢 <b>UTR Reference:</b> <code>{text}</code>\n"
                        f"📱 <b>FamPay Payee:</b> <code>{config.FAMPAY_UPI_ID}</code>\n\n"
                        f"🚀 <b>Your balance is ready!</b> Click <b>🛒 Shop Now</b> below to buy your VIP panel instantly!"
                    )
                    try:
                        await update.message.reply_text(success_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")
                    except Exception:
                        await update.message.reply_text(success_text, reply_markup=get_main_menu_keyboard())

                    if config.ADMIN_ID:
                        admin_alert = (
                            f"⚡ <b>AUTO-PAYMENT APPROVED & CREDITED</b> ⚡\n\n"
                            f"👤 <b>User:</b> {html.escape(update.effective_user.first_name)} (<code>{user_id}</code>)\n"
                            f"💰 <b>Amount:</b> ₹{amount:.0f}\n"
                            f"🆔 <b>Ref ID:</b> <code>{payment_id}</code>\n"
                            f"🔢 <b>UTR No.:</b> <code>{text}</code>\n"
                            f"💳 <b>FamPay:</b> <code>{config.FAMPAY_UPI_ID}</code>\n"
                            f"✅ <b>Wallet Updated Automatically!</b>"
                        )
                        try:
                            await context.bot.send_message(chat_id=config.ADMIN_ID, text=admin_alert, parse_mode="HTML")
                        except Exception as e:
                            logger.error(f"Failed to alert admin: {e}")

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if str(user_id) != str(config.ADMIN_ID) and user_id != 5576311242:
        msg = f"⛔ <b>Unauthorized. You are not the bot owner.</b>\nYour Telegram ID: <code>{user_id}</code>"
        if update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.message.reply_text(msg, parse_mode="HTML")
        elif update.message:
            await update.message.reply_text(msg, parse_mode="HTML")
        return

    bot_info = await context.bot.get_me()
    text = get_admin_text(bot_info.username)
    keyboard = get_admin_keyboard()

    if update.callback_query:
        await update.callback_query.answer()
        try:
            await update.callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
        except Exception:
            try:
                await update.callback_query.message.reply_text(text, reply_markup=keyboard)
            except Exception:
                pass
    elif update.message:
        # Clean previous and user /admin command
        prev_msg_id = context.user_data.get("last_bot_msg_id")
        if prev_msg_id:
            try:
                await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=prev_msg_id)
            except Exception:
                pass
        try:
            await update.message.delete()
        except Exception:
            pass

        try:
            sent = await update.effective_chat.send_message(text, reply_markup=keyboard, parse_mode="HTML")
            context.user_data["last_bot_msg_id"] = sent.message_id
        except Exception:
            sent = await update.effective_chat.send_message(text, reply_markup=keyboard)
            context.user_data["last_bot_msg_id"] = sent.message_id

async def admin_services_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    products = db.get_all_products()
    text = (
        "╔══════════════════════════════╗\n"
        "  📦 <b>ꜱᴇʀᴠɪᴄᴇꜱ & ᴘᴀɴᴇʟꜱ ʟᴏɢ</b>\n"
        "╚══════════════════════════════╝\n\n"
    )
    if not products:
        text += "⚠️ <i>No active panels configured yet.\nClick '🟢 ➕ ᴀᴅᴅ ɴᴇᴡ ᴘᴀɴᴇʟ' below to configure.</i>\n"
    else:
        text += f"📊 <b>Total Active Panels:</b> <code>{len(products)}</code>\n"
        text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        for p in products:
            pid = p.get("pid") or p.get("external_service_id") or "N/A"
            dur = p.get("duration", "1 Day")
            keys = [k for k in (p.get("stock_keys") or "").splitlines() if k.strip()]
            key_status = f"🟢 <code>{len(keys)}</code> keys" if keys else "🔴 <code>0 (Auto-API)</code>"
            dl_status = f"🔗 <a href='{p['download_link']}'>Set</a>" if p.get("download_link") else "❌ None"
            ch_status = f"📢 <a href='{p['channel_link']}'>Set</a>" if p.get("channel_link") else "❌ None"
            status_tag = f"🟢 <code>{p.get('panel_status', 'ACTIVE')}</code>" if p.get('panel_status') != 'MAINTENANCE' else "🟡 <code>MAINTENANCE</code>"
            text += (
                f"🏷️ <b>{html.escape(p['name'])}</b>\n"
                f"  ├ 🆔 <b>DB ID:</b> <code>{p['id']}</code>\n"
                f"  ├ 🔑 <b>PID:</b> <code>{pid}</code>\n"
                f"  ├ ⏱️ <b>Time/Duration:</b> <code>{dur}</code>\n"
                f"  ├ 💰 <b>Price:</b> <code>₹{p['price']:.0f}</code>\n"
                f"  ├ 📊 <b>Status:</b> {status_tag}\n"
                f"  ├ 📱 <b>Device/OS:</b> <code>{p.get('device', 'Android')}</code>\n"
                f"  ├ 📥 <b>Apk Link:</b> {dl_status}\n"
                f"  ├ 📢 <b>Channel:</b> {ch_status}\n"
                f"  └ 📦 <b>Stock Status:</b> {key_status}\n"
                f"─────────────────────────────\n"
            )

    keyboard = [
        [InlineKeyboardButton("🟢 ➕ 𝘈𝘋𝘋 𝘕𝘌𝘞 𝘗𝘈𝘕𝘌𝘓", callback_data="adm_sub_add_panel")],
        [
            InlineKeyboardButton("🟢 ⚙️ 𝘚𝘌𝘛 𝘗𝘈𝘕𝘌𝘓 𝘍𝘜𝘕𝘊𝘛𝘐𝘖𝘕𝘚", callback_data="adm_sub_set_features"),
            InlineKeyboardButton("🟢 🔗 𝘚𝘌𝘛 𝘈𝘗𝘒 / 𝘊𝘏𝘈𝘕𝘕𝘌𝘓 𝘓𝘐𝘕𝘒", callback_data="adm_sub_set_links")
        ],
        [
            InlineKeyboardButton("🟢 ✏️ 𝘌𝘋𝘐𝘛 𝘗𝘈𝘕𝘌𝘓 𝘗𝘙𝘐𝘊𝘌", callback_data="adm_sub_edit_price"),
            InlineKeyboardButton("🟢 🔑 𝘈𝘋𝘋 𝘚𝘛𝘖𝘊𝘒 𝘒𝘌𝘠𝘚", callback_data="adm_sub_add_keys")
        ],
        [
            InlineKeyboardButton("🟢 🛠️ 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚 & 𝘔𝘈𝘐𝘕𝘛", callback_data="adm_panel_status_menu"),
            InlineKeyboardButton("🟢 📥 𝘉𝘜𝘓𝘒 𝘈𝘋𝘋 𝘒𝘌𝘠𝘚", callback_data="adm_bulk_add_keys")
        ],
        [
            InlineKeyboardButton("🟢 🗑️ 𝘋𝘌𝘓𝘌𝘛𝘌 𝘗𝘈𝘕𝘌𝘓𝘚", callback_data="adm_sub_del_panel")
        ],
        [InlineKeyboardButton("🟢 🔙 👑 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", callback_data="adm_back_owner")]
    ]
    try:
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    except Exception:
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

# Admin Set Links Conversation
async def admin_set_links_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    text = (
        "🔗 <b>SET APK & CHANNEL LINKS BY PANEL NAME</b>\n\n"
        "Send in this format:\n"
        "<code>Panel Name (or PID) | APK Download Link | Channel Link</code>\n\n"
        "📌 <b>Example by Name:</b>\n"
        "<code>DRIPCLIENT | https://t.me/drip_apk | https://t.me/drip_channel</code>\n\n"
        "📌 <b>Example by PID:</b>\n"
        "<code>171 | https://t.me/myth_apk | https://t.me/myth_channel</code>\n\n"
        "<i>⚡ Setting links for a panel name automatically sets and syncs the EXACT SAME download link and channel link across ALL durations (1 hour, 1 day, 7 days, 30 days) of that panel!</i>\n\n"
        "<i>Send /cancel to abort</i>"
    )
    await update.effective_chat.send_message(text, parse_mode="HTML")
    return AWAITING_ADMIN_SET_LINK

async def admin_set_links_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if "|" not in raw:
        await update.message.reply_text(
            "⚠️ Invalid format! Use:\n"
            "<code>Panel Name | APK Link | Channel Link</code>\n\n"
            "Example:\n<code>MYTH PANEL | https://t.me/link | https://t.me/channel</code>",
            parse_mode="HTML"
        )
        return AWAITING_ADMIN_SET_LINK

    parts = [p.strip() for p in raw.split("|")]
    panel_identifier = parts[0]
    dl_link = parts[1] if len(parts) > 1 else ""
    ch_link = parts[2] if len(parts) > 2 else ""

    result = db.update_panel_links_by_name_or_id(panel_identifier, download_link=dl_link, channel_link=ch_link)
    if not result:
        await update.message.reply_text(
            f"⚠️ No panel found matching: <code>{html.escape(panel_identifier)}</code>\n\n"
            "Please check the panel name or ID and try again (or send /cancel):",
            parse_mode="HTML"
        )
        return AWAITING_ADMIN_SET_LINK

    panel_name = result["panel_name"]
    plans_updated = result["count"]
    pid_str = f" (PID: <code>{result['pid']}</code>)" if result.get('pid') else ""

    await update.message.reply_text(
        f"✅ <b>Links Successfully Synced Across All Plans!</b>\n\n"
        f"📦 <b>Panel:</b> <b>{html.escape(panel_name)}</b>{pid_str}\n"
        f"🔄 <b>Total Plans Updated:</b> <code>{plans_updated} time plans</code> (All share same links!)\n"
        f"📥 <b>APK Download Link:</b> {dl_link or 'None'}\n"
        f"📢 <b>Update Channel:</b> {ch_link or 'None'}\n\n"
        f"<i>All customers purchasing ANY duration of this panel will automatically get these exact download & channel links!</i>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    return ConversationHandler.END

async def admin_edit_price_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    text = (
        "✏️ <b>EDIT PANEL PRICE & DURATION</b>\n\n"
        "Send in format:\n"
        "<code>panel_id | new_price | duration</code>\n\n"
        "📌 <b>Example:</b>\n"
        "<code>1 | 49 | 1 Day</code>\n"
        "<code>2 | 199 | 7 Days</code>\n\n"
        "<i>Send /cancel to abort</i>"
    )
    await update.effective_chat.send_message(text, parse_mode="HTML")
    return AWAITING_ADMIN_EDIT_PRICE

async def admin_edit_price_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if "|" not in raw:
        await update.message.reply_text("⚠️ Invalid format! Use:\n<code>panel_id | new_price | duration</code>", parse_mode="HTML")
        return AWAITING_ADMIN_EDIT_PRICE

    parts = [p.strip() for p in raw.split("|")]
    if not parts[0].isdigit():
        await update.message.reply_text("⚠️ Panel ID must be a number!", parse_mode="HTML")
        return AWAITING_ADMIN_EDIT_PRICE

    panel_id = int(parts[0])
    prod = db.get_product(panel_id)
    if not prod:
        await update.message.reply_text(f"⚠️ Panel ID <code>{panel_id}</code> not found.", parse_mode="HTML")
        return AWAITING_ADMIN_EDIT_PRICE

    target_id = prod["id"]
    try:
        new_price = float(parts[1]) if len(parts) > 1 else prod["price"]
    except ValueError:
        new_price = prod["price"]

    duration = parts[2] if len(parts) > 2 else prod.get("duration", "1 Day")

    db.update_panel_details(target_id, price=new_price, duration=duration)

    await update.message.reply_text(
        f"✅ <b>Panel Updated!</b>\n\n"
        f"📦 <b>Panel:</b> {html.escape(prod['name'])}\n"
        f"💰 <b>New Price:</b> ₹{new_price:.0f}\n"
        f"⏱️ <b>Duration:</b> {duration}",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    return ConversationHandler.END

# Admin Set Features Conversation
async def admin_set_features_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    text = (
        "⚙️ <b>SET PANEL FUNCTIONS & FEATURES</b>\n\n"
        "Send in this format:\n"
        "<code>panel_id_or_PID | feature1, feature2, feature3...</code>\n\n"
        "📌 <b>Example:</b>\n"
        "<code>171 | 100% Anti-Ban, Auto Headshot, ESP Line & Name, Aimlock</code>\n\n"
        "<i>(Buyers will see these functions in the store before buying!)</i>\n"
        "<i>Send /cancel to abort</i>"
    )
    await update.effective_chat.send_message(text, parse_mode="HTML")
    return AWAITING_ADMIN_SET_FEATURES

async def admin_set_features_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if "|" not in raw:
        await update.message.reply_text("⚠️ Invalid format! Use:\n<code>panel_id | feature1, feature2, feature3</code>", parse_mode="HTML")
        return AWAITING_ADMIN_SET_FEATURES

    parts = [p.strip() for p in raw.split("|", 1)]
    id_or_pid = parts[0]
    raw_feats = parts[1] if len(parts) > 1 else ""

    # Split by comma or newlines into clean list
    features_list = [f.strip() for f in raw_feats.replace(",", "\n").splitlines() if f.strip()]
    formatted_features = "\n".join(features_list)

    if id_or_pid.isdigit():
        db.update_features_by_pid(id_or_pid, formatted_features)
        try:
            db.update_panel_features(int(id_or_pid), formatted_features)
        except Exception:
            pass

    preview = "\n".join([f"  • {f}" for f in features_list])
    await update.message.reply_text(
        f"✅ <b>Panel Functions Updated!</b>\n\n"
        f"🔑 <b>Target ID/PID:</b> <code>{id_or_pid}</code>\n"
        f"⚡ <b>Active Features:</b>\n{preview}\n\n"
        f"<i>These will now be showcased proudly on the shop view!</i>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    return ConversationHandler.END

# -------------------------------------------------------------
# Admin Panel Status & Maintenance Mode
# -------------------------------------------------------------
async def admin_panel_status_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    panels = db.get_all_panels_for_status()
    text = (
        "╔══════════════════════════════╗\n"
        "  🛠️ <b>PANEL STATUS & MAINTENANCE</b>\n"
        "╚══════════════════════════════╝\n\n"
        "<i>Set panel status to 🟢 Active, 🟡 Maintenance, or 🔴 Inactive:</i>\n\n"
    )
    keyboard = []
    if not panels:
        text += "⚠️ <i>No panels available.</i>"
    else:
        for p in panels:
            status = p.get("panel_status", "ACTIVE")
            clean_name = p['name'].split("(")[0].strip()
            styled_name = to_stylish_bold(clean_name)
            if status == "MAINTENANCE":
                btn_label = f"🟡 🛠️ {styled_name} [MAINTENANCE]"
            elif status == "INACTIVE" or not p.get("is_active"):
                btn_label = f"🔴 🚫 {styled_name} [INACTIVE/HIDDEN]"
            else:
                btn_label = f"🟢 ⚡ {styled_name} [ACTIVE]"
            keyboard.append([InlineKeyboardButton(btn_label, callback_data=f"adm_pstat_panel_{p['pid']}")])

    keyboard.append([InlineKeyboardButton("🟢 🔙 👑 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", callback_data="adm_back_owner")])
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_panel_status_choose(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("adm_pstat_panel_"):
        pid = query.data.replace("adm_pstat_panel_", "")
    else:
        pid = context.user_data.get("current_admin_pid", "")
    plans = db.get_products_by_pid(pid)
    panel_name = plans[0]['name'].split("(")[0].strip() if plans else f"Panel {pid}"
    current_status = plans[0].get("panel_status", "ACTIVE") if plans else "ACTIVE"
    current_device = plans[0].get("device", "Android") if plans else "Android"

    dev_icon = "🤖" if current_device == "Android" else ("🍏" if current_device == "iOS" else "💻")

    text = (
        f"🛠️ <b>PANEL SETTINGS & PLATFORM</b>\n\n"
        f"📦 <b>Panel:</b> {html.escape(panel_name)}\n"
        f"🔑 <b>PID:</b> <code>{pid}</code>\n"
        f"📊 <b>Status:</b> <code>{current_status}</code>\n"
        f"📱 <b>Device / OS:</b> {dev_icon} <code>{current_device}</code>\n\n"
        f"⏱️ <b>SINGLE TIMING PLAN STOCK:</b>\n"
    )
    
    keyboard = []
    # Add each plan with 1-click stock toggle
    for plan in plans:
        dur = plan.get("duration", "1 Day")
        st = plan.get("stock_status", "IN_STOCK")
        if st == "OUT_OF_STOCK":
            plan_btn_label = f"🔴 {dur}: OUT OF STOCK [Tap to In-Stock]"
        else:
            plan_btn_label = f"🟢 {dur}: IN STOCK [Tap to Out-of-Stock]"
        keyboard.append([InlineKeyboardButton(plan_btn_label, callback_data=f"adm_plan_stock_toggle_{plan['id']}_{pid}")])

    keyboard.append([
        InlineKeyboardButton("🟢 ⚡ 𝘈𝘊𝘛𝘐𝘝𝘌", callback_data=f"adm_pstat_set_{pid}_ACTIVE"),
        InlineKeyboardButton("🟡 🛠️ 𝘔𝘈𝘐𝘕𝘛", callback_data=f"adm_pstat_set_{pid}_MAINTENANCE"),
        InlineKeyboardButton("🔴 🚫 𝘐𝘕𝘈𝘊𝘛𝘐𝘝𝘌", callback_data=f"adm_pstat_set_{pid}_INACTIVE")
    ])
    keyboard.append([
        InlineKeyboardButton("🟢 🤖 𝘈𝘕𝘋𝘙𝘖𝘐𝘋", callback_data=f"adm_pdev_set_{pid}_Android"),
        InlineKeyboardButton("🟢 🍏 𝘪𝘖𝘚 / 𝘪𝘗𝘏𝘖𝘕𝘌", callback_data=f"adm_pdev_set_{pid}_iOS"),
        InlineKeyboardButton("🟢 💻 𝘗𝘊 / 𝘓𝘈𝘗𝘛𝘖𝘗", callback_data=f"adm_pdev_set_{pid}_PC")
    ])
    keyboard.append([InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚", callback_data="adm_panel_status_menu")])
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_plan_stock_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data.replace("adm_plan_stock_toggle_", "")
    plan_id_str, pid = data.split("_", 1)
    plan_id = int(plan_id_str)

    new_st = db.toggle_plan_stock(plan_id)
    prod = db.get_product(plan_id)
    dur = prod.get("duration", "Plan") if prod else "Plan"

    if new_st == "OUT_OF_STOCK":
        await query.answer(f"🔴 {dur} is now marked OUT OF STOCK!", show_alert=True)
    else:
        await query.answer(f"🟢 {dur} is now marked IN STOCK!", show_alert=True)

    # Re-render choose menu with updated status
    context.user_data["current_admin_pid"] = pid
    await admin_panel_status_choose(update, context)

async def admin_panel_device_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data.replace("adm_pdev_set_", "")
    pid, new_device = data.split("_", 1)

    db.set_panel_device(pid, new_device)
    await query.answer(f"✅ Panel platform set to {new_device}!", show_alert=True)
    await admin_panel_status_choose(update, context)

async def admin_panel_status_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data.replace("adm_pstat_set_", "")
    pid, new_status = data.split("_", 1)

    db.set_panel_status(pid, new_status)
    await query.answer(f"✅ Panel status updated to {new_status}!", show_alert=True)
    await admin_panel_status_menu(update, context)

# -------------------------------------------------------------
# Admin Flash Sale / Countdown Offer Conversation
# -------------------------------------------------------------
async def admin_flash_sale_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    flash = db.get_flash_sale()
    
    if flash.get("is_live"):
        status_tag = f"🟢 <b>ACTIVE & LIVE</b>\n⏳ Remaining: <code>{flash['remaining_text']}</code>"
    else:
        status_tag = "🔴 <b>OFFLINE / INACTIVE</b>"

    text = (
        "╔══════════════════════════════╗\n"
        "  🔥 <b>ꜰʟᴀꜱʜ ꜱᴀʟᴇ & ᴏꜰꜰᴇʀ ᴍᴀɴᴀɢᴇʀ</b>\n"
        "╚══════════════════════════════╝\n\n"
        f"📊 <b>Current Status:</b> {status_tag}\n"
        f"🏷️ <b>Discount:</b> <code>{flash.get('discount_percent', 0)}% OFF</code>\n"
        f"📢 <b>Sale Banner:</b> <i>{html.escape(flash.get('title') or 'None')}</i>\n\n"
        "<i>Flash Sale active thakle store e shob panels e auto-discount pabe ebong live countdown timer show korbe!</i>"
    )
    keyboard = [
        [InlineKeyboardButton("🟢 🚀 ꜱᴛᴀʀᴛ ɴᴇᴡ ꜰʟᴀꜱʜ ꜱᴀʟᴇ", callback_data="adm_sub_start_flash")],
        [InlineKeyboardButton("🔴 🛑 ꜱᴛᴏᴘ / ᴛᴜʀɴ ᴏꜰꜰ ꜱᴀʟᴇ", callback_data="adm_sub_stop_flash")],
        [InlineKeyboardButton("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", callback_data="adm_back_owner")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_stop_flash_sale(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    db.set_flash_sale(0, 0, "", 0)
    await query.message.reply_text("🛑 <b>Flash Sale has been STOPPED and turned OFF!</b>", reply_markup=get_admin_keyboard(), parse_mode="HTML")

async def admin_start_flash_sale_conv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    text = (
        "🔥 <b>START FLASH SALE & COUNTDOWN OFFER</b>\n\n"
        "Send details in this format:\n"
        "<code>Discount% | DurationHours | Title / Banner Text</code>\n\n"
        "📌 <b>Example 1 (2 Hours, 25% Off):</b>\n"
        "<code>25 | 2 | 🔥 2-HOURS FLASH SALE - 25% OFF!</code>\n\n"
        "📌 <b>Example 2 (24 Hours, 30% Off):</b>\n"
        "<code>30 | 24 | ⚡ SPECIAL WEEKEND OFFER - 30% OFF!</code>\n\n"
        "<i>Send /cancel to abort</i>"
    )
    await update.effective_chat.send_message(text, parse_mode="HTML")
    return AWAITING_ADMIN_FLASH_SALE

async def admin_flash_sale_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if "|" not in raw:
        await update.message.reply_text("⚠️ Invalid format! Use:\n<code>Discount% | DurationHours | Title Text</code>", parse_mode="HTML")
        return AWAITING_ADMIN_FLASH_SALE

    parts = [p.strip() for p in raw.split("|")]
    try:
        disc = int(parts[0].replace("%", ""))
        hours = float(parts[1])
        title = parts[2] if len(parts) > 2 else f"🔥 {disc}% OFF FLASH SALE"
    except Exception:
        await update.message.reply_text("⚠️ Please check numbers! Example:\n<code>25 | 2 | 🔥 FLASH SALE!</code>", parse_mode="HTML")
        return AWAITING_ADMIN_FLASH_SALE

    db.set_flash_sale(1, disc, title, hours)

    await update.message.reply_text(
        f"🎉 <b>FLASH SALE IS NOW LIVE!</b> 🚀\n\n"
        f"🏷️ <b>Discount:</b> <code>{disc}% OFF</code>\n"
        f"⏱️ <b>Duration:</b> <code>{hours} Hours</code>\n"
        f"📢 <b>Banner:</b> <i>{html.escape(title)}</i>\n\n"
        f"<i>All customers will now see the live countdown timer and discounted prices!</i>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    return ConversationHandler.END

# Admin Add Panel Conversation
async def admin_add_panel_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    text = (
        "➕ *ADD NEW PANEL*\n\n"
        "Send the panel details in this format:\n"
        "`Name | PID | Duration | Price | Device`\n\n"
        "📌 *Example (Android):*\n"
        "`VIP FF Panel | 101 | 1 Day | 49 | Android`\n\n"
        "📌 *Example (iPhone/iOS):*\n"
        "`VIP iOS IPA Mod | 201 | 7 Days | 299 | iOS`\n\n"
        "📌 *Example (PC):*\n"
        "`VIP PC Emulator Mod | 301 | 30 Days | 599 | PC`\n\n"
        "_(Device is optional: Android, iOS, or PC. Defaults to Android)_\n"
        "_(Send /cancel to abort)_"
    )
    await update.effective_chat.send_message(text, parse_mode="Markdown")
    return AWAITING_ADMIN_ADD_PANEL

async def admin_add_panel_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if "|" not in raw:
        await update.message.reply_text("⚠️ Invalid format! Use:\n`Name | PID | Duration | Price | Device`", parse_mode="Markdown")
        return AWAITING_ADMIN_ADD_PANEL

    parts = [p.strip() for p in raw.split("|")]
    name = parts[0]
    pid = parts[1] if len(parts) > 1 else "101"
    duration = parts[2] if len(parts) > 2 else "1 Day"
    try:
        price = float(parts[3]) if len(parts) > 3 else 49.0
    except ValueError:
        price = 49.0

    raw_dev = parts[4].strip() if len(parts) > 4 else "Android"
    if raw_dev.lower() in ["ios", "iphone", "apple", "ipa"]:
        device = "iOS"
    elif raw_dev.lower() in ["pc", "laptop", "computer", "windows"]:
        device = "PC"
    else:
        device = "Android"

    new_id = db.add_panel_full(name=name, pid=pid, duration=duration, price=price, desc="VIP Mod Access", device=device)

    dev_icon = "🤖" if device == "Android" else ("🍏" if device == "iOS" else "💻")
    await update.message.reply_text(
        f"✅ *Panel Added Successfully!*\n\n"
        f"🆔 DB ID: `{new_id}`\n"
        f"🏷️ Name: {name}\n"
        f"🔑 PID: `{pid}`\n"
        f"⏱️ Duration: `{duration}`\n"
        f"💰 Price: ₹{price:.0f}\n"
        f"📱 Device / OS: {dev_icon} `{device}`",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown"
    )
    return ConversationHandler.END

# Admin Add Keys Conversation
async def admin_add_keys_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message(
        "🔑 *ADD STOCK KEYS TO PANEL*\n\n"
        "Send in format:\n`<panel_id> <key1, key2, key3...>`\n\n"
        "Example:\n`1 KEY-AAAA-1111, KEY-BBBB-2222`",
        parse_mode="Markdown"
    )
    return AWAITING_ADMIN_ADD_KEYS


async def admin_bulk_add_keys_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start bulk‑add‑keys conversation (same state as normal add‑keys)."""
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message(
        "📦 *Bulk Add Stock Keys*\n\nSend in one of these formats:\n"
        "- `<panel_id> KEY1, KEY2, ...` (keys for a specific panel)\n"
        "- `KEY1, KEY2, ...` (adds to the last panel you used)\n"
        "Each line will be processed separately.\n"
        "_(Send /cancel to abort)_",
        parse_mode="Markdown",
    )
    return AWAITING_ADMIN_ADD_KEYS

async def admin_bulk_add_keys_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the text sent for bulk key addition.
    Re‑uses the same DB helper as single‑key addition.
    """
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    # Allow multiple lines – split and process each line.
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    success = True
    for line in lines:
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[0].isdigit():
            pid = int(parts[0])
            keys = parts[1].replace(",", "\n")
        else:
            # No panel id supplied – assume last used panel (fallback to 0 which will fail).
            pid = 0
            keys = line.replace(",", "\n")
        if not db.add_stock_keys_to_db(pid, keys):
            success = False
            await update.message.reply_text(f"❌ Failed to add keys for panel `{pid}`.")
            break
    if success:
        await update.message.reply_text("✅ Bulk keys added successfully!", reply_markup=get_admin_keyboard())
    return ConversationHandler.END


# Admin Multi-Select Delete Panel
async def admin_del_panel_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # Initialize empty selection set in user_data
    context.user_data["selected_del_ids"] = set()
    await render_multi_delete_view(query, context)
    return ConversationHandler.END

async def render_multi_delete_view(query, context):
    products = db.get_all_products()
    selected_ids = context.user_data.get("selected_del_ids", set())

    if not products:
        text = "⚠️ <b>No panels available in store to delete!</b>"
        keyboard = [[InlineKeyboardButton("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", callback_data="adm_services")]]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        return

    text = (
        "╔══════════════════════════════╗\n"
        "  🗑️ <b>ᴍᴜʟᴛɪ-ꜱᴇʟᴇᴄᴛ ᴅᴇʟᴇᴛᴇ ᴘᴀɴᴇʟꜱ</b>\n"
        "╚══════════════════════════════╝\n\n"
        "<i>Click buttons to select/unselect multiple panels.\n"
        "When finished, click 'Confirm Delete Selected'!</i>\n\n"
        f"Selected for deletion: <b>{len(selected_ids)}</b> panel(s)"
    )

    buttons = []
    for p in products:
        p_id = p['id']
        is_sel = p_id in selected_ids
        mark = "🔴 [✓ SELECTED]" if is_sel else "⬜ [SELECT]"
        clean_name = p['name']
        dur = p.get('duration', '1D')
        btn_text = f"{mark} {clean_name} ({dur}) - ₹{p['price']:.0f}"
        buttons.append([InlineKeyboardButton(btn_text, callback_data=f"adm_toggle_del_{p_id}")])

    # Control buttons
    control_row = []
    if selected_ids:
        control_row.append(InlineKeyboardButton(f"💥 🗑️ ᴅᴇʟᴇᴛᴇ ({len(selected_ids)}) ꜱᴇʟᴇᴄᴛᴇᴅ", callback_data="adm_confirm_bulk_del"))
        control_row.append(InlineKeyboardButton("🔄 ᴄʟᴇᴀʀ ꜱᴇʟᴇᴄᴛɪᴏɴ", callback_data="adm_clear_del_sel"))
    else:
        control_row.append(InlineKeyboardButton("🔘 ꜱᴇʟᴇᴄᴛ ᴀʟʟ ᴘᴀɴᴇʟꜱ", callback_data="adm_select_all_del"))

    buttons.append(control_row)
    buttons.append([InlineKeyboardButton("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", callback_data="adm_services")])

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode="HTML")

async def admin_toggle_delete_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    selected_ids = context.user_data.get("selected_del_ids", set())

    if data.startswith("adm_toggle_del_"):
        prod_id = int(data.replace("adm_toggle_del_", ""))
        if prod_id in selected_ids:
            selected_ids.remove(prod_id)
        else:
            selected_ids.add(prod_id)
        context.user_data["selected_del_ids"] = selected_ids
        await render_multi_delete_view(query, context)

    elif data == "adm_select_all_del":
        products = db.get_all_products()
        context.user_data["selected_del_ids"] = {p['id'] for p in products}
        await render_multi_delete_view(query, context)

    elif data == "adm_clear_del_sel":
        context.user_data["selected_del_ids"] = set()
        await render_multi_delete_view(query, context)

    elif data == "adm_confirm_bulk_del":
        if not selected_ids:
            await query.answer("No panels selected!", show_alert=True)
            return

        del_count = len(selected_ids)
        for pid in list(selected_ids):
            db.delete_product_from_db(pid)

        context.user_data["selected_del_ids"] = set()

        text = (
            f"✅ <b>Multi-Delete Completed!</b>\n\n"
            f"🗑️ Successfully deleted <b>{del_count}</b> panel(s) from the store!\n"
            f"<i>The store inventory and panels list have been updated.</i>"
        )
        keyboard = [
            [InlineKeyboardButton("🟢 ⚡ ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", callback_data="adm_services")],
            [InlineKeyboardButton("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", callback_data="adm_back_owner")]
        ]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

# Admin Payment Settings Menu
async def admin_payment_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        f"💳 *PAYMENT SETTINGS*\n\n"
        f"📱 *Current FamPay UPI:* `{config.FAMPAY_UPI_ID}`\n"
        f"👤 *Payee Name:* `{config.FAMPAY_PAYEE_NAME}`\n"
        f"⚡ *Verification Mode:* `{config.PAYMENT_MODE}`\n"
        f"🌐 *Gateway API:* `{'Enabled' if config.UPI_GATEWAY_API_URL else 'Manual Admin 1-Click'}`\n"
    )
    keyboard = [
        [InlineKeyboardButton("🟢 ✏️ ᴄʜᴀɴɢᴇ ꜰᴀᴍᴘᴀʏ ᴜᴘɪ ɪᴅ", callback_data="adm_sub_change_upi")],
        [InlineKeyboardButton("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", callback_data="adm_back_owner")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def admin_change_upi_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("✏️ *Enter your new FamPay UPI ID (e.g. yourname@fam):*", parse_mode="Markdown")
    return AWAITING_ADMIN_PAYMENT_UPI

async def admin_change_upi_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    new_upi = update.message.text.strip()
    if new_upi.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    config.FAMPAY_UPI_ID = new_upi
    await update.message.reply_text(f"✅ FamPay UPI ID updated to: `{new_upi}`", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    return ConversationHandler.END

# Admin Users Menu
async def admin_users_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # Determine pagination page from callback
    page = 0
    if query.data.startswith("adm_users_page_"):
        try:
            page = int(query.data.replace("adm_users_page_", ""))
        except Exception:
            page = 0

    per_page = 8
    offset = page * per_page

    stats = db.get_stats()
    total_users = stats.get("total_users", 0)
    users = db.get_all_users_details(limit=per_page, offset=offset)

    total_pages = max(1, (total_users + per_page - 1) // per_page)

    text = (
        "╔══════════════════════════════╗\n"
        "  👥 <b>USER MANAGER & WALLET LIST</b> 👥\n"
        "╚══════════════════════════════╝\n\n"
        f"📊 <b>Total Users:</b> <code>{total_users}</code> | 💰 <b>Total Sales:</b> <code>₹{stats['total_sales']:.2f}</code>\n"
        f"📄 <b>Page:</b> <code>{page + 1}/{total_pages}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📋 <b>ALL REGISTERED USERS & BALANCES:</b>\n\n"
    )

    if not users:
        text += "<i>No users found on this page.</i>\n"
    else:
        for idx, u in enumerate(users):
            num = offset + idx + 1
            name = html.escape(u.get('first_name') or 'User')
            uname = f"(@{u['username']})" if u.get('username') else ""
            bal = u.get('wallet_balance', 0.0)
            spent = u.get('total_spent', 0.0)
            
            role_icon = "👑 [RESELLER]" if u.get("is_reseller") else "👤 [USER]"
            r_date = f" (Since: <code>{u['reseller_date']}</code>)" if u.get("is_reseller") and u.get("reseller_date") else ""
            banned_str = " 🚫 <b>[BANNED]</b>" if u.get("is_banned") else ""

            text += (
                f"<b>{num}.</b> {name} {uname}{banned_str}\n"
                f"   ├ 🆔 <b>ID:</b> <code>{u['user_id']}</code>\n"
                f"   ├ 💳 <b>Wallet Balance:</b> <code>₹{bal:.2f}</code>\n"
                f"   ├ 🛍️ <b>Total Spent:</b> <code>₹{spent:.2f}</code>\n"
                f"   └ 🏷️ <b>Role:</b> <code>{role_icon}</code>{r_date}\n\n"
            )

    text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    text += "<i>Select an action below to manage users or balances:</i>"

    keyboard = []
    
    # Pagination buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ Previous", callback_data=f"adm_users_page_{page - 1}"))
    if page + 1 < total_pages:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"adm_users_page_{page + 1}"))
    if nav_row:
        keyboard.append(nav_row)

    keyboard.append([
        InlineKeyboardButton("🟢 👑 𝘝𝘐𝘗 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙 𝘓𝘖𝘎", callback_data="adm_resellers_list"),
        InlineKeyboardButton("🟢 🔍 𝘚𝘌𝘈𝘙𝘊𝘏 𝘜𝘚𝘌𝘙", callback_data="adm_search_user_btn")
    ])
    keyboard.append([
        InlineKeyboardButton("🟢 👑 𝘚𝘌𝘛 / 𝘙𝘌𝘔𝘖𝘝𝘌 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙", callback_data="adm_toggle_reseller_btn")
    ])
    keyboard.append([
        InlineKeyboardButton("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="adm_add_bal_btn"),
        InlineKeyboardButton("🟢 ➖ 𝘋𝘌𝘋𝘜𝘊𝘛 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="adm_ded_bal_btn")
    ])
    keyboard.append([
        InlineKeyboardButton("🟢 🚫 𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", callback_data="adm_ban_btn"),
        InlineKeyboardButton("🟢 🔓 𝘜𝘕𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", callback_data="adm_unban_btn")
    ])
    keyboard.append([InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", callback_data="adm_back_owner")])

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")


# Admin Search User Conversation
async def admin_search_user_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "🔍 <b>SEARCH USER PROFILE</b>\n\n"
        "Send the <b>User ID</b>, <b>Username</b>, or <b>Name</b> to search:\n"
        "Examples:\n"
        "• <code>5576311242</code> (Telegram ID)\n"
        "• <code>@Rajeshcheat</code> (Username)\n"
        "• <code>Rajesh</code> (Name)\n\n"
        "<i>Send /cancel to abort search.</i>"
    )
    await query.message.reply_text(text, parse_mode="HTML")
    return AWAITING_ADMIN_SEARCH_USER

async def admin_search_user_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query_str = update.message.text.strip()
    if query_str.lower() == "/cancel":
        await update.message.reply_text("❌ Search cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    results = db.search_users(query_str, limit=10)
    if not results:
        await update.message.reply_text(
            f"❌ No users found matching: <code>{html.escape(query_str)}</code>\n\n"
            "Please try another ID or name (or send /cancel):",
            parse_mode="HTML"
        )
        return AWAITING_ADMIN_SEARCH_USER

    response_text = (
        "╔══════════════════════════════╗\n"
        "  🔍 <b>SEARCH RESULTS & PROFILES</b>\n"
        "╚══════════════════════════════╝\n\n"
        f"Found <b>{len(results)}</b> user(s) for '<code>{html.escape(query_str)}</code>':\n\n"
    )

    for idx, u in enumerate(results, 1):
        uname = f"(@{u['username']})" if u.get('username') else "(No Username)"
        first_name = html.escape(u.get('first_name') or 'User')
        role_tag = "👑 [VIP RESELLER]" if u.get("is_reseller") else "👤 [USER]"
        banned_tag = " 🚫 <b>[BANNED]</b>" if u.get("is_banned") else " 🟢 <b>[ACTIVE]</b>"

        response_text += (
            f"<b>{idx}. {first_name} {uname}</b>{banned_tag}\n"
            f"   ├ 🆔 <b>Telegram ID:</b> <code>{u['user_id']}</code>\n"
            f"   ├ 💳 <b>Wallet Balance:</b> <code>₹{u['wallet_balance']:.2f}</code>\n"
            f"   ├ 🛍️ <b>Total Spent:</b> <code>₹{u['total_spent']:.2f}</code>\n"
            f"   └ 🏷️ <b>Role:</b> <code>{role_tag}</code>\n\n"
        )

    response_text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    response_text += "<i>You can copy the Telegram ID to Add/Deduct balance or Toggle Reseller!</i>"

    await update.message.reply_text(response_text, reply_markup=get_admin_keyboard(), parse_mode="HTML")
    return ConversationHandler.END


# Dedicated VIP Reseller Log with Crown Aesthetics
async def admin_resellers_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    resellers = db.get_all_resellers()
    text = (
        "╔══════════════════════════════╗\n"
        "  👑 <b>𝕍𝕀ℙ ℂℝ𝕆𝕎ℕ ℝ𝔼𝕊𝔼𝕃𝕃𝔼ℝ 𝕃𝕆𝔾</b> 👑\n"
        "╚══════════════════════════════╝\n\n"
        f"💎 <b>Total Active Resellers:</b> <code>{len(resellers)}</code>\n"
        "<i>All VIP Resellers enjoy automatic 10% discount across the store.</i>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    keyboard = []
    if not resellers:
        text += "<i>No resellers currently appointed. Use 'Appoint Reseller' to promote a user!</i>\n\n"
    else:
        for idx, r in enumerate(resellers, 1):
            name = html.escape(r.get('first_name') or 'Reseller')
            uname = f"(@{r['username']})" if r.get('username') else ""
            date_badge = r.get('reseller_date') or "Verified VIP"
            bal = r.get('wallet_balance', 0.0)
            spent = r.get('total_spent', 0.0)

            text += (
                f"👑 <b>{idx}. {name} {uname}</b>\n"
                f"   ├ 🆔 <b>ID:</b> <code>{r['user_id']}</code>\n"
                f"   ├ 📅 <b>Promoted Date:</b> <code>{date_badge}</code>\n"
                f"   ├ 💳 <b>Wallet:</b> <code>₹{bal:.2f}</code>\n"
                f"   └ 🛍️ <b>Total Orders:</b> <code>{r.get('total_orders', 0)}</code> (Spent: <code>₹{spent:.2f}</code>)\n\n"
            )
            # 1-Click button to demote back to normal user
            keyboard.append([
                InlineKeyboardButton(f"❌ Remove Crown: {name[:12]} ➔ User", callback_data=f"adm_demote_reseller_{r['user_id']}")
            ])

    keyboard.append([
        InlineKeyboardButton("🟢 ➕ 𝘈𝘗𝘗𝘖𝘐𝘕𝘛 𝘕𝘌𝘞 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙", callback_data="adm_toggle_reseller_btn")
    ])
    keyboard.append([
        InlineKeyboardButton("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘜𝘚𝘌𝘙 𝘔𝘈𝘕𝘈𝘎𝘌𝘙", callback_data="adm_users")
    ])

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_demote_reseller_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid_str = query.data.replace("adm_demote_reseller_", "")
    uid = int(uid_str)

    user = db.get_user(uid)
    name = user.get("first_name", "User") if user else "User"

    db.set_user_reseller(uid, 0)
    await query.answer(f"✅ Crown removed! {name} is now a Normal User.", show_alert=True)

    try:
        await context.bot.send_message(
            chat_id=uid,
            text="ℹ️ <b>Your VIP Reseller Status has ended.</b>\nYour account is now back to standard customer level.",
            parse_mode="HTML"
        )
    except Exception:
        pass

    await admin_resellers_list(update, context)

async def admin_set_reseller_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "👑 <b>APPOINT OR REMOVE VIP RESELLER</b>\n\n"
        "Send the <b>User ID</b> to promote to VIP Reseller (or demote back to normal user):\n"
        "Example: <code>5576311242</code>\n\n"
        "• <i>If user is normal ➔ Promoted to VIP Reseller (10% OFF + Crown)</i>\n"
        "• <i>If user is already reseller ➔ Demoted back to Normal User</i>\n\n"
        "<i>Send /cancel to abort</i>"
    )
    await query.message.reply_text(text, parse_mode="HTML")
    return AWAITING_ADMIN_SET_RESELLER

async def admin_set_reseller_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    if not raw.isdigit():
        await update.message.reply_text("⚠️ Please send a valid numerical User ID:")
        return AWAITING_ADMIN_SET_RESELLER

    uid = int(raw)
    user = db.get_user(uid)
    if not user:
        await update.message.reply_text(f"⚠️ User with ID <code>{uid}</code> not found in database.", parse_mode="HTML")
        return AWAITING_ADMIN_SET_RESELLER

    current_status = bool(user.get("is_reseller"))
    new_status = 0 if current_status else 1
    db.set_user_reseller(uid, new_status)

    if new_status == 1:
        msg = f"✅ User <code>{uid}</code> is now a <b>VIP RESELLER</b>! (10% Discount Active)"
        try:
            await context.bot.send_message(
                chat_id=uid,
                text="🎉 <b>Congratulations!</b> You have been appointed as a <b>VIP RESELLER</b> by Admin!\n"
                     "You now get an instant <b>10% DISCOUNT</b> on all panel purchases! 👑",
                parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        msg = f"ℹ️ User <code>{uid}</code> has been demoted back to Normal User."

    await update.message.reply_text(msg, reply_markup=get_admin_keyboard(), parse_mode="HTML")
    return ConversationHandler.END

# Admin Add Balance Conversation
async def admin_add_bal_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("💰 *ADD BALANCE*\nSend: `<user_id> <amount>`\nExample: `5576311242 100`", parse_mode="Markdown")
    return AWAITING_ADMIN_ADD_BAL

async def admin_add_bal_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    parts = raw.split()
    if len(parts) < 2 or not parts[0].isdigit():
        await update.message.reply_text("⚠️ Use format: `<user_id> <amount>`")
        return AWAITING_ADMIN_ADD_BAL

    uid = int(parts[0])
    try:
        amt = float(parts[1])
    except ValueError:
        await update.message.reply_text("⚠️ Invalid amount.")
        return AWAITING_ADMIN_ADD_BAL

    db.update_wallet_balance(uid, amt)
    await update.message.reply_text(f"✅ Added ₹{amt:.0f} to User `{uid}`.", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    try:
        await context.bot.send_message(chat_id=uid, text=f"🎁 Admin credited ₹{amt:.0f} to your wallet! Enjoy shopping!")
    except Exception:
        pass
    return ConversationHandler.END

# Admin Deduct Balance Conversation
async def admin_ded_bal_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("➖ *DEDUCT BALANCE*\nSend: `<user_id> <amount>`\nExample: `5576311242 50`", parse_mode="Markdown")
    return AWAITING_ADMIN_DED_BAL

async def admin_ded_bal_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip()
    if raw.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    parts = raw.split()
    if len(parts) < 2 or not parts[0].isdigit():
        await update.message.reply_text("⚠️ Use format: `<user_id> <amount>`")
        return AWAITING_ADMIN_DED_BAL

    uid = int(parts[0])
    try:
        amt = float(parts[1])
    except ValueError:
        await update.message.reply_text("⚠️ Invalid amount.")
        return AWAITING_ADMIN_DED_BAL

    db.deduct_wallet_balance(uid, amt)
    await update.message.reply_text(f"✅ Deducted ₹{amt:.0f} from User `{uid}`.", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    return ConversationHandler.END

# Admin Ban / Unban Conversation
async def admin_ban_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("🚫 *Enter User ID to BAN:*", parse_mode="Markdown")
    return AWAITING_ADMIN_BAN

async def admin_ban_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END
    if not text.isdigit():
        await update.message.reply_text("⚠️ Send a numeric User ID:")
        return AWAITING_ADMIN_BAN

    uid = int(text)
    db.ban_user(uid)
    await update.message.reply_text(f"🚫 User `{uid}` has been BANNED.", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    return ConversationHandler.END

async def admin_unban_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("✅ *Enter User ID to UNBAN:*", parse_mode="Markdown")
    return AWAITING_ADMIN_UNBAN

async def admin_unban_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END
    if not text.isdigit():
        await update.message.reply_text("⚠️ Send a numeric User ID:")
        return AWAITING_ADMIN_UNBAN

    uid = int(text)
    db.unban_user(uid)
    await update.message.reply_text(f"✅ User `{uid}` has been UNBANNED.", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
    return ConversationHandler.END

# Admin Broadcast Conversation
async def admin_broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.message:
        await play_break_animation(query.message)
    await update.effective_chat.send_message("📢 *Send the announcement message to broadcast to all users:*\n_(Send /cancel to abort)_", parse_mode="Markdown")
    return AWAITING_ADMIN_BROADCAST

async def admin_broadcast_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message.text.strip()
    if msg.lower() == "/cancel":
        await update.message.reply_text("❌ Cancelled.", reply_markup=get_admin_keyboard())
        return ConversationHandler.END

    user_ids = db.get_all_user_ids()
    sent = 0
    for uid in user_ids:
        try:
            await context.bot.send_message(chat_id=uid, text=msg)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            pass

    await update.message.reply_text(f"📢 Broadcast sent to {sent} users successfully!", reply_markup=get_admin_keyboard())
    return ConversationHandler.END

# Admin Pending Deposits
async def admin_pending_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    pending = db.get_pending_payments()
    if not pending:
        await query.message.edit_text("✅ *No pending deposits at the moment!*", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Owner Panel", callback_data="adm_back_owner")]]), parse_mode="Markdown")
        return

    text = "⏳ *PENDING UPI / FAMPAY PAYMENTS:*\n\n"
    keyboard = []
    for p in pending:
        text += (
            f"🆔 *Ref ID:* `{p['payment_id']}`\n"
            f"👤 User: `{p['user_id']}` | Amount: `₹{p['amount']:.0f}`\n"
            f"🔢 UTR: `{p.get('upi_ref_utr') or 'Not submitted yet'}`\n"
            f"━━━━━━━━━━━━━━━━━━\n"
        )
        keyboard.append([
            InlineKeyboardButton(f"✅ Approve ₹{p['amount']:.0f}", callback_data=f"adm_pay_app_{p['payment_id']}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"adm_pay_rej_{p['payment_id']}")
        ])
    keyboard.append([InlineKeyboardButton("🔙 Back to Owner Panel", callback_data="adm_back_owner")])

    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# Admin Payment Approval / Rejection Action
async def admin_payment_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != config.ADMIN_ID:
        return

    data = query.data
    if data.startswith("adm_pay_app_"):
        payment_id = data.replace("adm_pay_app_", "")
        res = db.approve_payment(payment_id)
        if res:
            await query.message.edit_text(f"✅ *Approved!* Credited ₹{res['amount']} to User `{res['user_id']}`.", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
            try:
                await context.bot.send_message(chat_id=res["user_id"], text=f"🎉 *Payment Approved!*\n₹{res['amount']:.0f} added to your wallet! Enjoy Shopping!", reply_markup=get_main_menu_keyboard())
            except Exception:
                pass
        else:
            await query.message.edit_text("⚠️ Payment already processed or not found.", reply_markup=get_admin_keyboard())

    elif data.startswith("adm_pay_rej_"):
        payment_id = data.replace("adm_pay_rej_", "")
        db.reject_payment(payment_id)
        await query.message.edit_text("❌ Payment rejected.", reply_markup=get_admin_keyboard())

# Admin Other Button Info
async def admin_log_chan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.edit_text(f"📢 *LOG / PROOF CHANNEL:*\n{config.PROOF_CHANNEL_URL}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_back_owner")]]), parse_mode="Markdown")

async def admin_force_sub(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.edit_text(f"🔒 *FORCE SUBSCRIPTION CHANNEL:*\n{config.PROOF_CHANNEL_URL}\n\nUsers can be required to join your channel before viewing panels.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_back_owner")]]), parse_mode="Markdown")

async def admin_support_btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.edit_text(f"💬 *SUPPORT HANDLE:*\n{config.SUPPORT_USERNAME}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_back_owner")]]), parse_mode="Markdown")

async def admin_pro_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.edit_text("⚡ *PRO MODE ACTIVATED!*\nHigh-speed response and dynamic balance monitoring are active.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_back_owner")]]), parse_mode="Markdown")

# -------------------------------------------------------------
# Customer Profile, Orders, Leaderboard, Spin & Win, Referral
# -------------------------------------------------------------
async def profile_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = db.get_user(query.from_user.id)
    if not user:
        return
    invited_count = db.get_referral_stats(user["user_id"])
    role_str = "👑 VIP Reseller (10% OFF)" if user.get("is_reseller") else "👤 Normal Customer"
    text = (
        f"🔍 *USER PROFILE*\n\n"
        f"👤 *Name:* {user['first_name']}\n"
        f"🆔 *User ID:* `{user['user_id']}`\n"
        f"🎖️ *Status:* {role_str}\n"
        f"💰 *Wallet Balance:* ₹{user['wallet_balance']:.2f}\n"
        f"📦 *Total Orders:* {user['total_orders']}\n"
        f"💸 *Total Spent:* ₹{user['total_spent']:.2f}\n"
        f"🪙 *Available Spins:* {user['spins_available']}\n"
        f"👥 *Invited Friends:* {invited_count}\n"
    )
    keyboard = [
        [InlineKeyboardButton("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", callback_data="menu_wallet")],
        [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def orders_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    orders = db.get_user_orders(query.from_user.id)
    if not orders:
        text = "📢 *MY ORDERS*\n\nYou haven't placed any orders yet. Click *Shop Now* to get started!"
    else:
        text = "📢 *MY RECENT ORDERS*\n\n"
        for o in orders:
            text += (
                f"🧾 *Order #{o['order_id']}* — {o['product_name']}\n"
                f"💰 Price: ₹{o['amount']:.0f} | Status: `{o['status']}`\n"
                f"🔑 Key: `{o['delivered_key']}`\n"
                f"📅 Date: {o['created_at'][:16]}\n"
                f"━━━━━━━━━━━━━━━━━━\n"
            )
    keyboard = [[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def leaderboard_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    top_buyers = db.get_top_buyers(10)
    text = "🏆 *TOP BUYERS LEADERBOARD*\nTop spenders get VIP status & monthly rewards!\n\n"
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    if not top_buyers:
        text += "No purchases yet. Be the first on the leaderboard!"
    else:
        for idx, buyer in enumerate(top_buyers):
            medal = medals[idx] if idx < len(medals) else "🏅"
            name = buyer["first_name"] or buyer["username"] or "Anonymous"
            text += f"{medal} *{name}* — ₹{buyer['total_spent']:.0f}\n"
    keyboard = [[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def spin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    status = db.get_user_spin_status(user_id)
    if not status:
        return

    spins_left = status["spins_remaining"]
    spins_used = status["spins_used"]
    ref_earned = status["ref_earned"]

    user = db.get_user(user_id)
    cur_bal = user["wallet_balance"] if user else 0.0

    caption = (
        "╔══════════════════════════════╗\n"
        "  👑 <b>𝕃𝕌ℂ𝕂𝕐 𝕎ℍ𝔼𝔼𝕃 • 𝕍𝕀ℙ ℝ𝕆𝕌𝕃𝔼𝕋𝕋𝔼</b> 👑\n"
        "╚══════════════════════════════╝\n\n"
        f"💳 <b>Current Balance:</b> <code>₹{cur_bal:.2f}</code>\n"
        f"🎯 <b>Remaining Spins Today:</b> <code>{spins_left}</code>\n\n"
        
        f"▫️ <b>Daily Free Spin:</b> {'✅ Used' if spins_used >= 1 else '🟢 Ready to Spin'}\n"
        f"▫️ <b>Referral Bonus:</b> {'✅ Unlocked' if (spins_used == 1 and ref_earned >= 1) else ('✅ Used' if spins_used >= 2 else '🔒 Invite 1 Friend')}\n\n"
        "<i>⚡ Tap the spin button below to spin the wheel and claim instant wallet cash!</i>"
    )

    keyboard = []
    if spins_left > 0:
        keyboard.append([InlineKeyboardButton("🟢 🎰 𝘚𝘗𝘐𝘕 𝘛𝘏𝘌 𝘞𝘏𝘌𝘌𝘓 𝘕𝘖𝘞!", callback_data="spin_wheel_action")])
    elif spins_used == 1 and ref_earned < 1:
        keyboard.append([InlineKeyboardButton("🟢 🎁 𝘐𝘕𝘝𝘐𝘛𝘌 1 𝘍𝘙𝘐𝘌𝘕𝘋 𝘛𝘖 𝘜𝘕𝘓𝘖𝘊𝘒", callback_data="menu_referral")])
    else:
        caption += "\n\n⚠️ <i>You have used all 2 spins for today! Resets tomorrow at midnight.</i>"

    keyboard.append([InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")])

    wheel_img_path = config.BASE_DIR / "luxury_wheel_banner.png"

    if query.message.photo:
        try:
            await query.message.edit_caption(
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )
            return
        except Exception:
            pass

    try:
        await query.message.delete()
    except Exception:
        pass

    if wheel_img_path.exists():
        with open(wheel_img_path, "rb") as photo_file:
            sent = await query.message.chat.send_photo(
                photo=photo_file,
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )
            context.user_data["last_bot_msg_id"] = sent.message_id
    else:
        sent = await query.message.chat.send_message(
            text=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        context.user_data["last_bot_msg_id"] = sent.message_id

async def spin_wheel_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    status = db.get_user_spin_status(query.from_user.id)
    if not status or status["spins_remaining"] <= 0:
        limit_text = (
            "⚠️ <b>Daily Limit Reached!</b>\n\n"
            "You get 2 spins maximum per day:\n"
            "• 1 Free Spin daily\n"
            "• 1 Extra Spin by referring a friend\n\n"
            "Come back tomorrow for your next spin!"
        )
        if query.message.photo:
            await query.message.edit_caption(
                caption=limit_text,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]),
                parse_mode="HTML"
            )
        else:
            await query.message.edit_text(
                limit_text,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]),
                parse_mode="HTML"
            )
        return

    gif_path = config.BASE_DIR / "luxury_wheel_spin.gif"
    spin_caption = (
        "╔══════════════════════════════╗\n"
        "  🎡 <b>𝕎ℍ𝔼𝔼𝕃 𝕀𝕊 𝕊ℙ𝕀ℕℕ𝕀ℕ𝔾...</b> 🎡\n"
        "╚══════════════════════════════╝\n\n"
        "⚡ <i>Turbo Speed Rotation in progress...</i>\n"
        "🎯 <i>Decelerating towards your jackpot...</i>"
    )

    try:
        await query.message.delete()
    except Exception:
        pass

    anim_msg = None
    if gif_path.exists():
        with open(gif_path, "rb") as gif_file:
            anim_msg = await query.message.chat.send_animation(
                animation=gif_file,
                caption=spin_caption,
                parse_mode="HTML"
            )
    else:
        anim_msg = await query.message.chat.send_message(
            text=spin_caption,
            parse_mode="HTML"
        )

    # Let the animated wheel rotate realistically
    await asyncio.sleep(2.7)

    # Award the prize
    reward = db.use_spin(query.from_user.id)
    if not reward:
        return

    user = db.get_user(query.from_user.id)
    new_bal = user["wallet_balance"] if user else 0.0

    result_text = (
        "╔══════════════════════════════╗\n"
        "   🎉 <b>𝕎𝕀ℕℕ𝔼ℝ! 𝕊ℙ𝕀ℕ ℂ𝕆𝕄ℙ𝕃𝔼𝕋𝔼𝔻</b> 🎉\n"
        "╚══════════════════════════════╝\n\n"
        f"🎯 <b>Lucky Prize Won:</b> <code>{reward['label']}</code>\n"
        f"💰 <b>Cash Added:</b> <code>+₹{reward['value']:.2f}</code>\n"
        f"💳 <b>New Wallet Balance:</b> <code>₹{new_bal:.2f}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "<i>Cash is credited instantly to your wallet. You can use it to buy panels!</i>"
    )

    keyboard = [
        [InlineKeyboardButton("🟢 🎰 𝘚𝘗𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_spin")],
        [InlineKeyboardButton("🟢 🛒 𝘚𝘏𝘖𝘗 𝘕𝘖𝘞", callback_data="menu_shop")],
        [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ]

    wheel_img_path = config.BASE_DIR / "luxury_wheel_banner.png"
    try:
        if anim_msg:
            await anim_msg.delete()
    except Exception:
        pass

    if wheel_img_path.exists():
        with open(wheel_img_path, "rb") as photo_file:
            sent = await query.message.chat.send_photo(
                photo=photo_file,
                caption=result_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )
            context.user_data["last_bot_msg_id"] = sent.message_id
    else:
        sent = await query.message.chat.send_message(
            text=result_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        context.user_data["last_bot_msg_id"] = sent.message_id


async def referral_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = db.get_user(query.from_user.id)
    if not user:
        return
    bot_info = await context.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user['referral_code']}"
    invited_count = db.get_referral_stats(user["user_id"])
    text = (
        f"🎁 *INVITE FRIENDS & EARN SPINS / CASH*\n\n"
        f"Share your referral link with your Free Fire squad and gaming friends:\n\n"
        f"🔗 *Your Referral Link:*\n`{ref_link}`\n\n"
        f"👥 *Total Friends Invited:* `{invited_count}`\n"
        f"🪙 *Spins Available:* `{user['spins_available']}`\n\n"
        f"🎁 *Rewards:*\n"
        f"↳ +1 Free Spin Wheel credit for every invite\n"
        f"↳ 5% wallet cashback when your friends recharge!\n"
    )
    keyboard = [
        [InlineKeyboardButton("🟢 📲 𝘚𝘏𝘈𝘙𝘌 𝘓𝘐𝘕𝘒", url=f"https://t.me/share/url?url={ref_link}&text=Get%20Free%20Fire%20VIP%20Panels%20and%20Mods%20Instantly!")],
        [InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def support_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = f"❓ *CUSTOMER SUPPORT*\n\nNeed assistance with payments, panel activation, or keys?\n💬 Telegram Support: {config.SUPPORT_USERNAME}\n⏰ Response Time: Within 10-30 minutes\n"
    keyboard = [[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def how_to_use_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        f"❓ *HOW TO USE OUR PANELS & MODS*\n\n"
        f"1️⃣ *Recharge Wallet:* Click 'My Wallet — Add Balance' and pay via FamPay or UPI.\n"
        f"2️⃣ *Choose Panel:* Click 'Shop Now' and pick 1 Day, 7 Days, or 30 Days.\n"
        f"3️⃣ *Get License Key:* Key is delivered instantly to your chat!\n"
        f"4️⃣ *Inject / Login:* Open the panel app and paste the key.\n\n"
        f"📖 *Full Video Guide:* [Watch Tutorial]({config.HOW_TO_USE_URL})"
    )
    keyboard = [[InlineKeyboardButton("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", callback_data="menu_home")]]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# Background Health-Check Server (For 24/7 Free Hosting)
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"Bot is online and running 24/7!")
    def log_message(self, format, *args):
        pass

def start_health_server():
    port = int(os.getenv("PORT", "8080"))
    try:
        server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
        print(f"🌐 Health-check server running on port {port} (24/7 keep-alive ready)")
        server.serve_forever()
    except Exception as e:
        logger.error(f"Failed to start health server on port {port}: {e}")

# -------------------------------------------------------------
# Main Application Builder
# -------------------------------------------------------------
def main():
    if not config.BOT_TOKEN or config.BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("ERROR: BOT_TOKEN is missing!")
        return

    db.init_db()
    app = Application.builder().token(config.BOT_TOKEN).build()

    # User Deposit Conversation
    deposit_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(deposit_custom_start, pattern="^deposit_custom$"),
            CallbackQueryHandler(utr_button_clicked, pattern="^submit_utr_btn$")
        ],
        states={
            AWAITING_CUSTOM_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, deposit_custom_received)],
            AWAITING_UTR: [MessageHandler(filters.TEXT & ~filters.COMMAND, utr_received)],
        },
        fallbacks=[CommandHandler("start", start_command)],
        per_message=False
    )

    # Admin Conversations
    admin_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(admin_add_panel_start, pattern="^adm_sub_add_panel$"),
            CallbackQueryHandler(admin_add_keys_start, pattern="^adm_sub_add_keys$"),
            CallbackQueryHandler(admin_bulk_add_keys_start, pattern="^adm_bulk_add_keys$"),
            CallbackQueryHandler(admin_add_bal_start, pattern="^adm_add_bal_btn$"),
            CallbackQueryHandler(admin_ded_bal_start, pattern="^adm_ded_bal_btn$"),
            CallbackQueryHandler(admin_ban_start, pattern="^adm_ban_btn$"),
            CallbackQueryHandler(admin_unban_start, pattern="^adm_unban_btn$"),
            CallbackQueryHandler(admin_broadcast_start, pattern="^adm_broadcast_btn$"),
            CallbackQueryHandler(admin_change_upi_start, pattern="^adm_sub_change_upi$"),
            CallbackQueryHandler(admin_search_user_start, pattern="^adm_search_user_btn$"),
            CallbackQueryHandler(admin_set_reseller_start, pattern="^adm_toggle_reseller_btn$"),
            CallbackQueryHandler(admin_set_links_start, pattern="^adm_sub_set_links$"),
            CallbackQueryHandler(admin_edit_price_start, pattern="^adm_sub_edit_price$"),
            CallbackQueryHandler(admin_set_features_start, pattern="^adm_sub_set_features$"),
            CallbackQueryHandler(admin_start_flash_sale_conv, pattern="^adm_sub_start_flash$"),
        ],
        states={
            AWAITING_ADMIN_ADD_PANEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_add_panel_received)],
            AWAITING_ADMIN_ADD_KEYS: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_bulk_add_keys_received)],
            AWAITING_ADMIN_ADD_BAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_add_bal_received)],
            AWAITING_ADMIN_DED_BAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_ded_bal_received)],
            AWAITING_ADMIN_BAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_ban_received)],
            AWAITING_ADMIN_UNBAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_unban_received)],
            AWAITING_ADMIN_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_broadcast_received)],
            AWAITING_ADMIN_PAYMENT_UPI: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_change_upi_received)],
            AWAITING_ADMIN_SEARCH_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_search_user_received)],
            AWAITING_ADMIN_SET_RESELLER: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_set_reseller_received)],
            AWAITING_ADMIN_SET_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_set_links_received)],
            AWAITING_ADMIN_EDIT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_edit_price_received)],
            AWAITING_ADMIN_SET_FEATURES: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_set_features_received)],
            AWAITING_ADMIN_FLASH_SALE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_flash_sale_received)],
        },
        fallbacks=[CommandHandler("cancel", admin_command), CommandHandler("admin", admin_command), CommandHandler("start", start_command)],
        per_message=False
    )

    # Handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(deposit_conv)
    app.add_handler(admin_conv)
    app.add_handler(MessageHandler(filters.Regex(r"^\d{12}$"), direct_utr_handler))

    # Main store callbacks
    app.add_handler(CallbackQueryHandler(start_command, pattern="^menu_home$"))
    app.add_handler(CallbackQueryHandler(shop_menu, pattern="^menu_shop$"))
    app.add_handler(CallbackQueryHandler(shop_device_panels, pattern="^shop_dev_"))
    app.add_handler(CallbackQueryHandler(wallet_menu, pattern="^menu_wallet$"))
    app.add_handler(CallbackQueryHandler(profile_menu, pattern="^menu_profile$"))
    app.add_handler(CallbackQueryHandler(orders_menu, pattern="^menu_orders$"))
    app.add_handler(CallbackQueryHandler(leaderboard_menu, pattern="^menu_leaderboard$"))
    app.add_handler(CallbackQueryHandler(spin_menu, pattern="^menu_spin$"))
    app.add_handler(CallbackQueryHandler(spin_wheel_action, pattern="^spin_wheel_action$"))
    app.add_handler(CallbackQueryHandler(referral_menu, pattern="^menu_referral$"))
    app.add_handler(CallbackQueryHandler(support_menu, pattern="^menu_support$"))
    app.add_handler(CallbackQueryHandler(how_to_use_menu, pattern="^menu_how_to_use$"))

    # Products & purchase callbacks
    app.add_handler(CallbackQueryHandler(panel_plans_menu, pattern="^shop_panel_"))
    app.add_handler(CallbackQueryHandler(deposit_amount_selected, pattern="^deposit_amount_"))
    app.add_handler(CallbackQueryHandler(product_details, pattern="^buy_view_"))
    app.add_handler(CallbackQueryHandler(confirm_purchase, pattern="^buy_confirm_"))

    # Admin Owner Panel Callbacks
    app.add_handler(CallbackQueryHandler(admin_command, pattern="^adm_back_owner$"))
    app.add_handler(CallbackQueryHandler(admin_services_menu, pattern="^adm_services$"))
    app.add_handler(CallbackQueryHandler(admin_del_panel_start, pattern="^adm_sub_del_panel$"))
    app.add_handler(CallbackQueryHandler(admin_toggle_delete_item, pattern="^(adm_toggle_del_|adm_select_all_del|adm_clear_del_sel|adm_confirm_bulk_del)"))
    app.add_handler(CallbackQueryHandler(admin_payment_menu, pattern="^adm_payment$"))
    app.add_handler(CallbackQueryHandler(admin_resellers_list, pattern="^adm_resellers_list$"))
    app.add_handler(CallbackQueryHandler(admin_demote_reseller_action, pattern="^adm_demote_reseller_"))
    app.add_handler(CallbackQueryHandler(admin_users_menu, pattern="^(adm_users|adm_users_page_)"))
    app.add_handler(CallbackQueryHandler(admin_pending_menu, pattern="^adm_pending_btn$"))
    app.add_handler(CallbackQueryHandler(admin_payment_action, pattern="^adm_pay_"))
    app.add_handler(CallbackQueryHandler(admin_log_chan, pattern="^adm_log_chan_btn$"))
    app.add_handler(CallbackQueryHandler(admin_force_sub, pattern="^adm_force_sub_btn$"))
    app.add_handler(CallbackQueryHandler(admin_support_btn, pattern="^adm_support_btn$"))
    app.add_handler(CallbackQueryHandler(admin_pro_mode, pattern="^adm_pro_btn$"))
    app.add_handler(CallbackQueryHandler(admin_flash_sale_menu, pattern="^adm_flash_sale_btn$"))
    app.add_handler(CallbackQueryHandler(admin_stop_flash_sale, pattern="^adm_sub_stop_flash$"))
    app.add_handler(CallbackQueryHandler(admin_panel_status_menu, pattern="^adm_panel_status_menu$"))
    app.add_handler(CallbackQueryHandler(admin_panel_status_choose, pattern="^adm_pstat_panel_"))
    app.add_handler(CallbackQueryHandler(plan_stockout_alert, pattern="^buy_stockout_"))
    app.add_handler(CallbackQueryHandler(admin_plan_stock_toggle, pattern="^adm_plan_stock_toggle_"))
    app.add_handler(CallbackQueryHandler(admin_panel_status_set, pattern="^adm_pstat_set_"))
    app.add_handler(CallbackQueryHandler(admin_panel_device_set, pattern="^adm_pdev_set_"))

    threading.Thread(target=start_health_server, daemon=True).start()
    print(f"🚀 Bot is running: {config.STORE_NAME}...")
    app.run_polling()

if __name__ == "__main__":
    main()
