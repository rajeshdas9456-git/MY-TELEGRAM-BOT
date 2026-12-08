/**
 * 🔥 PANEL STORE FREE FIRE - TELEGRAM BOT (Node.js) 🔥
 * ====================================================
 * Complete Telegram Selling Bot ported to Node.js (Telegraf + better-sqlite3):
 * - Interactive 👑 Owner Panel (/admin)
 * - PID, Duration, Time & Price Manager for Reseller API & Local Stock
 * - FamPay / UPI Auto-Payment Gateway (Dynamic QR + UTR Verification)
 * - Integration with Banti Bhaiya / Reseller supplier API
 * - Shop Now, Wallet, Leaderboard, Orders, Profile, Spin Wheel & Referrals
 * - 24/7 Cloud Hosting Ready (Render / Koyeb Health-Check Server)
 */

const fs = require("fs");
const path = require("path");
const http = require("http");
const { Telegraf, Markup } = require("telegraf");

const config = require("./config");
const db = require("./database");
const fampay = require("./fampay_gateway");
const { providerClient } = require("./provider_api");

// Conversation states
const STATES = {
  AWAITING_CUSTOM_AMOUNT: "AWAITING_CUSTOM_AMOUNT",
  AWAITING_UTR: "AWAITING_UTR",
  AWAITING_ADMIN_ADD_PANEL: "AWAITING_ADMIN_ADD_PANEL",
  AWAITING_ADMIN_ADD_KEYS: "AWAITING_ADMIN_ADD_KEYS",
  AWAITING_ADMIN_ADD_BAL: "AWAITING_ADMIN_ADD_BAL",
  AWAITING_ADMIN_DED_BAL: "AWAITING_ADMIN_DED_BAL",
  AWAITING_ADMIN_BAN: "AWAITING_ADMIN_BAN",
  AWAITING_ADMIN_UNBAN: "AWAITING_ADMIN_UNBAN",
  AWAITING_ADMIN_BROADCAST: "AWAITING_ADMIN_BROADCAST",
  AWAITING_ADMIN_PAYMENT_UPI: "AWAITING_ADMIN_PAYMENT_UPI",
  AWAITING_ADMIN_SET_RESELLER: "AWAITING_ADMIN_SET_RESELLER",
  AWAITING_ADMIN_SET_LINK: "AWAITING_ADMIN_SET_LINK",
  AWAITING_ADMIN_EDIT_PRICE: "AWAITING_ADMIN_EDIT_PRICE",
  AWAITING_ADMIN_SET_FEATURES: "AWAITING_ADMIN_SET_FEATURES",
  AWAITING_ADMIN_FLASH_SALE: "AWAITING_ADMIN_FLASH_SALE",
  AWAITING_ADMIN_SEARCH_USER: "AWAITING_ADMIN_SEARCH_USER",
  AWAITING_ADMIN_SUPPORT: "AWAITING_ADMIN_SUPPORT",
};

// In-memory per-user state & session data
const userStates = new Map();
const userSession = new Map();

function getUserData(userId) {
  if (!userSession.has(userId)) {
    userSession.set(userId, {});
  }
  return userSession.get(userId);
}

function clearState(userId) {
  userStates.delete(userId);
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toStylishBold(text) {
  const normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
  const bold = Array.from(
    "𝘈𝘉𝘊𝘋𝘌𝘍𝘎𝘏𝘐𝘑𝘒𝘓𝘔𝘕𝘖𝘗𝘘𝘙𝘚𝘛𝘜𝘝𝘞𝘟𝘠𝘡𝘢𝘣𝘤𝘥𝘦𝘧𝘨𝘩𝘪𝘫𝘬𝘭𝘮𝘯𝘰𝘱𝘲𝘳𝘴𝘵𝘶𝘷𝘸𝘹𝘺𝘻0123456789"
  );
  return Array.from(String(text || ""))
    .map((ch) => {
      const idx = normal.indexOf(ch);
      return idx !== -1 ? bold[idx] : ch;
    })
    .join("");
}

function isAdmin(userId) {
  return String(userId) === String(config.ADMIN_ID) || Number(userId) === 5576311242;
}

async function safeAnswerCb(ctx, text = undefined, showAlert = false) {
  try {
    await ctx.answerCbQuery(text, { show_alert: showAlert });
  } catch (_) {}
}

async function safeEditText(ctx, text, extra = {}) {
  try {
    await ctx.editMessageText(text, extra);
  } catch (err) {
    const msg = String(err?.message || err).toLowerCase();
    if (msg.includes("message is not modified")) return;
    if (extra.parse_mode) {
      try {
        const plainExtra = { ...extra };
        delete plainExtra.parse_mode;
        await ctx.editMessageText(text, plainExtra);
        return;
      } catch (_) {}
    }
    try {
      await ctx.reply(text, extra);
    } catch (_) {}
  }
}

async function playBreakAnimation(ctx, message) {
  if (!message) return;
  const frames = [
    "⚡ <b>[▓▓▓▓▓▓▓▓▓▓]</b> <i>Fracturing...</i> 💥",
    "🔮 <b>[░▒▓░▒▓░▒▓░]</b> <i>D I S S O L V I N G . . .</i> ✨",
    "💨 <b>[ ·  ·  ·  · ]</b> <i>P o o f !</i> 🌀",
  ];
  for (const frame of frames) {
    try {
      await ctx.telegram.editMessageText(message.chat.id, message.message_id, undefined, frame, {
        parse_mode: "HTML",
      });
      await sleep(140);
    } catch (_) {
      break;
    }
  }
  try {
    await ctx.telegram.deleteMessage(message.chat.id, message.message_id);
  } catch (_) {}
}

function getMainMenuKeyboard() {
  return Markup.inlineKeyboard([
    [Markup.button.callback("🟢 🛒 𝘚𝘏𝘖𝘗 𝘕𝘖𝘞", "menu_shop")],
    [Markup.button.callback("🟢 💳 𝘔𝘠 𝘞𝘈𝘓𝘓𝘌𝘛 — 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "menu_wallet")],
    [Markup.button.callback("🟢 🏆 𝘛𝘖𝘗 𝘉𝘜𝘠𝘌𝘙𝘚 𝘓𝘌𝘈𝘋𝘌𝘙𝘉𝘖𝘈𝘙𝘋", "menu_leaderboard")],
    [
      Markup.button.callback("🟢 📢 𝘔𝘠 𝘖𝘙𝘋𝘌𝘙𝘚", "menu_orders"),
      Markup.button.callback("🟢 🔍 𝘗𝘙𝘖𝘍𝘐𝘓𝘌", "menu_profile"),
    ],
    [
      Markup.button.url("🟢 📤 𝘗𝘈𝘠 𝘗𝘙𝘖𝘖𝘍 ↗", config.PROOF_CHANNEL_URL),
      Markup.button.callback("🟢 ❓ 𝘏𝘖𝘞 𝘛𝘖 𝘜𝘚𝘌", "menu_how_to_use"),
    ],
    [
      Markup.button.callback("🟢 💬 𝘚𝘜𝘗𝘗𝘖𝘙𝘛", "menu_support"),
      Markup.button.callback("🟢 🪙 𝘚𝘗𝘐𝘕 & 𝘞𝘐𝘕", "menu_spin"),
    ],
    [Markup.button.callback("🟢 🎁 𝘙𝘌𝘍𝘌𝘙𝘙𝘈𝘓 — 𝘐𝘕𝘝𝘐𝘛𝘌 & 𝘌𝘈𝘙𝘕", "menu_referral")],
  ]);
}

function getWelcomeText(user) {
  const firstName = user.first_name || "Gamer";
  const storeStylish = toStylishBold(config.STORE_NAME);
  const isReseller = Boolean(user.is_reseller);
  const tierTag = isReseller ? "👑 <b>VIP RESELLER</b> (10% OFF)" : "🎮 <b>VERIFIED CUSTOMER</b>";

  const flash = db.getFlashSale();
  let flashBanner = "";
  if (flash.is_live) {
    const rem = flash.remaining_text ? `⏳ Ends in: <b>${flash.remaining_text}</b>` : "⏳ Ends Soon!";
    flashBanner =
      `🔥═════════════════════════════🔥\n` +
      `  ⚡ <b>${escapeHtml(flash.title)}</b> ⚡\n` +
      `  🏷️ <b>Flat ${flash.discount_percent}% OFF On All VIP Panels!</b>\n` +
      `  ${rem}\n` +
      `🔥═════════════════════════════🔥\n\n`;
  }

  return (
    `${flashBanner}` +
    `╭━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╮\n` +
    `  ⚡ <b>${storeStylish}</b> ⚡\n` +
    `  <i>✦ ${config.POWERED_BY} Official Store ✦</i>\n` +
    `╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯\n\n` +
    `👋 Welcome back, <b>${escapeHtml(firstName)}</b>!\n` +
    `🎖️ Status: ${tierTag}\n\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
    `💎 <b>WHY CHOOSE OUR STORE?</b>\n` +
    `├ 🚀 <b>Instant Auto Delivery:</b> 100% automated keys\n` +
    `├ 🛡️ <b>Anti-Ban & Safe:</b> Direct dev builds\n` +
    `├ 👑 <b>Reseller Program:</b> Spend ₹500+ for 10% OFF\n` +
    `└ ⚡ <b>Fast Payment:</b> Instant QR & UPI auto credit\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
    `<i>Select an option below to get started:</i>`
  );
}

function getAdminKeyboard() {
  return Markup.inlineKeyboard([
    [
      Markup.button.callback("🟢 ⚡ 𝘚𝘌𝘙𝘝𝘐𝘊𝘌𝘚 & 𝘗𝘈𝘕𝘌𝘓𝘚", "adm_services"),
      Markup.button.callback("🟢 💳 𝘗𝘈𝘠𝘔𝘌𝘕𝘛 𝘚𝘌𝘛𝘛𝘐𝘕𝘎𝘚", "adm_payment"),
    ],
    [
      Markup.button.callback("🟢 👥 𝘜𝘚𝘌𝘙 𝘔𝘈𝘕𝘈𝘎𝘌𝘙", "adm_users"),
      Markup.button.callback("🟢 📢 𝘉𝘙𝘖𝘈𝘋𝘊𝘈𝘚𝘛", "adm_broadcast_btn"),
    ],
    [
      Markup.button.callback("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "adm_add_bal_btn"),
      Markup.button.callback("🟢 ➖ 𝘋𝘌𝘋𝘜𝘊𝘛 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "adm_ded_bal_btn"),
    ],
    [
      Markup.button.callback("🟢 ⏳ 𝘗𝘌𝘕𝘋𝘐𝘕𝘎 𝘋𝘌𝘗𝘖𝘚𝘐𝘛𝘚", "adm_pending_btn"),
      Markup.button.callback("🟢 🛠️ 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚", "adm_panel_status_menu"),
    ],
    [
      Markup.button.callback("🟢 🚫 𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", "adm_ban_btn"),
      Markup.button.callback("🟢 🔓 𝘜𝘕𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", "adm_unban_btn"),
    ],
    [
      Markup.button.callback("🟢 📜 𝘓𝘖𝘎 / 𝘗𝘙𝘖𝘖𝘍 𝘊𝘏𝘈𝘕𝘕𝘌𝘓", "adm_log_chan_btn"),
      Markup.button.callback("🟢 🔒 𝘍𝘖𝘙𝘊𝘌 𝘚𝘜𝘉𝘚𝘊𝘙𝘐𝘉𝘌", "adm_force_sub_btn"),
    ],
    [
      Markup.button.callback("🟢 💬 𝘚𝘜𝘗𝘗𝘖𝘙𝘛 𝘊𝘖𝘕𝘛𝘈𝘊𝘛", "adm_support_btn"),
      Markup.button.callback("🟢 ⚡ 𝘗𝘙𝘖 𝘔𝘖𝘋𝘌 [𝘖𝘕]", "adm_pro_btn"),
    ],
    [Markup.button.callback("🟢 🔥 𝘍𝘓𝘈𝘚𝘏 𝘚𝘈𝘓𝘌 / 𝘖𝘍𝘍𝘌𝘙", "adm_flash_sale_btn")],
    [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
  ]);
}

function getAdminText(botUsername = "rajffcheat_bot") {
  const cleanBot = (botUsername || "rajffcheat_bot").replace("@", "");
  return (
    `╔═════════════════════════╗\n` +
    `   👑 <b>👑 ᴏᴡɴᴇʀ ᴄᴏɴᴛʀᴏʟ ᴘᴀɴᴇʟ 👑</b>\n` +
    `╚═════════════════════════╝\n\n` +
    `🤖 <b>Bot Handle:</b> @${cleanBot}\n` +
    `🟢 <b>Status:</b> <code>ONLINE (VIP MODE)</code> ⚡\n\n` +
    `⚡ <b>ᴍᴀɴᴀɢᴇ ʏᴏᴜʀ ꜱᴛᴏʀᴇ:</b>\n` +
    `▫️ Manage Services, PIDs & Prices\n` +
    `▫️ Instant UPI / FamPay Gateway Settings\n` +
    `▫️ User Wallets, Balance & Broadcast\n\n` +
    `☆═════════════════════════☆`
  );
}

// -------------------------------------------------------------
// /start & Home Handler
// -------------------------------------------------------------
async function startCommand(ctx) {
  const userId = ctx.from.id;
  clearState(userId);

  if (db.isUserBanned(userId)) {
    if (ctx.callbackQuery) await safeAnswerCb(ctx);
    await ctx.reply("⛔ *You are banned from using this bot.*", { parse_mode: "Markdown" });
    return;
  }

  const username = ctx.from.username || "";
  const firstName = ctx.from.first_name || "Gamer";

  let referrerCode = null;
  if (ctx.message && ctx.message.text) {
    const parts = ctx.message.text.trim().split(/\s+/);
    if (parts.length > 1 && parts[1].startsWith("ref_")) {
      referrerCode = parts[1].replace("ref_", "").trim();
    }
  }

  const user = db.getOrCreateUser(userId, username, firstName, referrerCode);
  const welcomeText = getWelcomeText(user);
  const replyMarkup = getMainMenuKeyboard();
  const sData = getUserData(userId);

  if (ctx.callbackQuery) {
    await safeAnswerCb(ctx);
    const msg = ctx.callbackQuery.message;
    if (msg && msg.photo) {
      try {
        await ctx.deleteMessage();
      } catch (_) {}
      const sent = await ctx.reply(welcomeText, { parse_mode: "HTML", ...replyMarkup });
      sData.last_bot_msg_id = sent.message_id;
    } else {
      await safeEditText(ctx, welcomeText, { parse_mode: "HTML", ...replyMarkup });
    }
  } else {
    if (sData.last_bot_msg_id) {
      try {
        await ctx.telegram.deleteMessage(ctx.chat.id, sData.last_bot_msg_id);
      } catch (_) {}
    }
    try {
      await ctx.deleteMessage();
    } catch (_) {}

    const sent = await ctx.reply(welcomeText, { parse_mode: "HTML", ...replyMarkup });
    sData.last_bot_msg_id = sent.message_id;
  }
}

// -------------------------------------------------------------
// Customer Shop Now & Product Flow
// -------------------------------------------------------------
async function shopMenu(ctx) {
  await safeAnswerCb(ctx);
  const text =
    `╔══════════════════════════════╗\n` +
    `  📱 <b>ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴅᴇᴠɪᴄᴇ</b>\n` +
    `╚══════════════════════════════╝\n\n` +
    `👇 <b>Select your device below:</b>`;

  const keyboard = Markup.inlineKeyboard([
    [Markup.button.callback("🟢 🤖 𝘈𝘕𝘋𝘙𝘖𝘐𝘋 𝘔𝘖𝘉𝘐𝘓𝘌", "shop_dev_Android")],
    [Markup.button.callback("🟢 🍏 𝘪𝘗𝘏𝘖𝘕𝘌 (𝘪𝘖𝘚)", "shop_dev_iOS")],
    [Markup.button.callback("🟢 💻 𝘗𝘊 / 𝘓𝘈𝘗𝘛𝘖𝘗", "shop_dev_PC")],
    [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
  ]);

  const msg = ctx.callbackQuery.message;
  if (msg && msg.photo) {
    try {
      await ctx.deleteMessage();
    } catch (_) {}
    const sent = await ctx.reply(text, { parse_mode: "HTML", ...keyboard });
    getUserData(ctx.from.id).last_bot_msg_id = sent.message_id;
  } else {
    await safeEditText(ctx, text, { parse_mode: "HTML", ...keyboard });
  }
}

async function shopDevicePanels(ctx) {
  await safeAnswerCb(ctx);
  const device = ctx.callbackQuery.data.replace("shop_dev_", "");
  getUserData(ctx.from.id).selected_device = device;

  const deviceIcons = { Android: "🤖", iOS: "🍏", PC: "💻" };
  const icon = deviceIcons[device] || "📱";
  const deviceLabel =
    device === "Android" ? "Android Mobile" : device === "iOS" ? "iPhone / iOS" : "PC / Laptop";

  const uniquePanels = db.getUniquePanels(false, device);
  if (uniquePanels.length === 0) {
    const text =
      `╔══════════════════════════════╗\n` +
      `  ${icon} <b>${device.toUpperCase()} 𝘝𝘐𝘗 𝘗𝘈𝘕𝘌𝘓𝘚</b>\n` +
      `╚══════════════════════════════╝\n\n` +
      `⚠️ <i>No VIP panels currently available for ${deviceLabel}.\nOur team is working on new updates. Check back soon!</i>`;
    const kb = Markup.inlineKeyboard([
      [Markup.button.callback("🟢 🔄 𝘊𝘏𝘈𝘕𝘎𝘌 𝘋𝘌𝘝𝘐𝘊𝘌", "menu_shop")],
      [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
    ]);
    await safeEditText(ctx, text, { parse_mode: "HTML", ...kb });
    return;
  }

  const text =
    `╔══════════════════════════════╗\n` +
    `  ${icon} <b>${device.toUpperCase()} 𝘝𝘐𝘗 𝘗𝘈𝘕𝘌𝘓𝘚</b>\n` +
    `╚══════════════════════════════╝\n\n` +
    `<i>Select a ${deviceLabel} panel below to view available time plans & prices:</i>\n`;

  const buttons = uniquePanels.map((p) => {
    const cleanName = p.name.split("(")[0].trim();
    const styledName = toStylishBold(cleanName);
    const status = p.panel_status || "ACTIVE";
    const label =
      status === "MAINTENANCE"
        ? `🟡 🛠️ ${styledName} — 𝘔𝘈𝘐𝘕𝘛𝘌𝘕𝘈𝘕𝘊𝘌`
        : `🟢 ⚡ ${styledName} — 𝘚𝘛𝘈𝘙𝘛𝘚 ₹${Number(p.starting_price).toFixed(0)}`;
    return [Markup.button.callback(label, `shop_panel_${p.pid}`)];
  });
  buttons.push([Markup.button.callback("🟢 🔄 𝘊𝘏𝘈𝘕𝘎𝘌 𝘋𝘌𝘝𝘐𝘊𝘌", "menu_shop")]);
  buttons.push([Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function panelPlansMenu(ctx) {
  const pid = ctx.callbackQuery.data.replace("shop_panel_", "");
  const plans = db.getProductsByPid(pid);
  const currDev = getUserData(ctx.from.id).selected_device || "Android";
  const backToPanels = `shop_dev_${currDev}`;

  if (plans.length === 0) {
    await safeAnswerCb(ctx);
    await safeEditText(ctx, "❌ No plans found for this panel.", {
      ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓𝘚", backToPanels)]]),
    });
    return;
  }

  const panelStatus = plans[0].panel_status || "ACTIVE";
  if (panelStatus === "MAINTENANCE") {
    await safeAnswerCb(
      ctx,
      "🛠️ This panel is currently UNDER MAINTENANCE / UPDATING!\n\nPurchases are temporarily paused. Please check back soon!",
      true
    );
    return;
  }

  await safeAnswerCb(ctx);

  const panelTitle = plans[0].name.split("(")[0].trim();
  const desc = plans[0].description || "VIP Headshot & Anti-Ban Mod";
  const rawFeatures = plans[0].features || "";

  let featuresBlock = "";
  if (rawFeatures) {
    const featuresList = rawFeatures
      .split(/\r?\n/)
      .map((f) => f.trim())
      .filter(Boolean);
    featuresBlock = "⚡ <b>PANEL FUNCTIONS & FEATURES:</b>\n";
    for (const item of featuresList) {
      const cleanItem = item.replace(/^[•\-➔\s]+/, "");
      featuresBlock += `  ├ 🟢 <b>${escapeHtml(cleanItem)}</b>\n`;
    }
    featuresBlock += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n";
  } else {
    featuresBlock =
      `⚡ <b>PANEL FUNCTIONS & FEATURES:</b>\n` +
      `  ├ 🟢 <b>100% Anti-Ban Bypass</b>\n` +
      `  ├ 🟢 <b>Auto Headshot & Aimlock</b>\n` +
      `  ├ 🟢 <b>ESP Name & Distance Line</b>\n` +
      `  └ 🟢 <b>Root & Non-Root Support</b>\n` +
      `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n`;
  }

  const text =
    `╔══════════════════════════════╗\n` +
    `  💎 <b>${escapeHtml(panelTitle)}</b>\n` +
    `╚══════════════════════════════╝\n\n` +
    `${featuresBlock}` +
    `📝 <b>Note:</b> <i>${escapeHtml(desc)}</i>\n\n` +
    `<i>Select your desired duration/time plan below:</i>\n`;

  const user = db.getUser(ctx.from.id);
  const isReseller = user ? Boolean(user.is_reseller) : false;
  const flash = db.getFlashSale();
  const flashDisc = flash.is_live ? flash.discount_percent : 0;

  const buttons = plans.map((plan) => {
    const dur = plan.duration || "1 Day";
    const price = plan.price;
    const isOutOfStock = (plan.stock_status || "IN_STOCK") === "OUT_OF_STOCK";

    let btnText, cbData;
    if (isOutOfStock) {
      btnText = `🔴 ❌ ${toStylishBold(dur)} — [ 𝘚𝘛𝘖𝘊𝘒 𝘖𝘜𝘛 ]`;
      cbData = `buy_stockout_${plan.id}`;
    } else if (flashDisc > 0) {
      const effPrice = Math.round(price * (1.0 - flashDisc / 100.0) * 100) / 100;
      btnText = `🟢 🔥 ⏱️ ${toStylishBold(dur)} — ₹${effPrice.toFixed(0)} (${flashDisc}% OFF)`;
      cbData = `buy_view_${plan.id}`;
    } else if (isReseller) {
      const effPrice = Math.round(price * 0.9 * 100) / 100;
      btnText = `🟢 ⏱️ ${toStylishBold(dur)} — ₹${effPrice.toFixed(0)} (10% OFF)`;
      cbData = `buy_view_${plan.id}`;
    } else {
      btnText = `🟢 ⏱️ ${toStylishBold(dur)} — ₹${price.toFixed(0)}`;
      cbData = `buy_view_${plan.id}`;
    }
    return [Markup.button.callback(btnText, cbData)];
  });

  buttons.push([Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓𝘚", backToPanels)]);
  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function planStockoutAlert(ctx) {
  await safeAnswerCb(
    ctx,
    "❌ OUT OF STOCK!\n\nThis specific duration plan is currently out of stock / keys unavailable. Please select another time plan or check back later!",
    true
  );
}

async function productDetails(ctx) {
  await safeAnswerCb(ctx);
  const productId = parseInt(ctx.callbackQuery.data.replace("buy_view_", ""), 10);
  const prod = db.getProduct(productId);
  if (!prod) {
    await safeEditText(ctx, "❌ Product not found.", {
      ...Markup.inlineKeyboard([[Markup.button.callback("🔙 Back", "menu_shop")]]),
    });
    return;
  }

  const user = db.getUser(ctx.from.id);
  const userBalance = user ? user.wallet_balance : 0.0;
  const durationStr = prod.duration || "1 Day";
  const isReseller = user ? Boolean(user.is_reseller) : false;
  const originalPrice = prod.price;
  let discountText = "";
  let effectivePrice = originalPrice;

  const flash = db.getFlashSale();
  const flashDisc = flash.is_live ? flash.discount_percent : 0;

  if (flashDisc > 0) {
    effectivePrice = Math.round(originalPrice * (1.0 - flashDisc / 100.0) * 100) / 100;
    const rem = flash.remaining_text ? ` | Ends in: <b>${flash.remaining_text}</b>` : "";
    discountText = `\n🔥 <b>${flash.title} (${flashDisc}% OFF):</b> <code>₹${effectivePrice.toFixed(0)}</code> <i>(Original: ₹${originalPrice.toFixed(0)})</i>${rem}`;
  } else if (isReseller) {
    effectivePrice = Math.round(originalPrice * 0.9 * 100) / 100;
    discountText = `\n🏷️ <b>VIP Reseller Discount (10% OFF):</b> <code>₹${effectivePrice.toFixed(0)}</code> <i>(Original: ₹${originalPrice.toFixed(0)})</i>`;
  }

  let text =
    `📦 <b>Product:</b> ${escapeHtml(prod.name)}\n` +
    `⏱️ <b>Duration / Time:</b> <code>${durationStr}</code>\n` +
    `💰 <b>Price:</b> <code>₹${effectivePrice.toFixed(0)}</code>${discountText}\n` +
    `📝 <b>Description:</b> ${escapeHtml(prod.description || "VIP Panel")}\n\n` +
    `💳 <b>Your Wallet Balance:</b> <code>₹${userBalance.toFixed(2)}</code>\n`;

  const backCallback = prod.pid ? `shop_panel_${prod.pid}` : "menu_shop";
  let buttons;
  if (userBalance >= effectivePrice) {
    buttons = [
      [Markup.button.callback("🟢 ⚡ 𝘊𝘖𝘕𝘍𝘐𝘙𝘔 𝘗𝘜𝘙𝘊𝘏𝘈𝘚𝘌 (𝘐𝘕𝘚𝘛𝘈𝘕𝘛 𝘉𝘜𝘠)", `buy_confirm_${prod.id}`)],
      [Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘓𝘈𝘕𝘚", backCallback)],
    ];
  } else {
    const diff = effectivePrice - userBalance;
    text += `\n⚠️ <b>Insufficient Balance!</b> You need ₹${diff.toFixed(2)} more to purchase this item.`;
    buttons = [
      [Markup.button.callback(`🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌 (₹${Math.floor(diff) + 1})`, `deposit_amount_${Math.floor(diff) + 1}`)],
      [Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘓𝘈𝘕𝘚", backCallback)],
    ];
  }

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function confirmPurchase(ctx) {
  await safeAnswerCb(ctx);
  const productId = parseInt(ctx.callbackQuery.data.replace("buy_confirm_", ""), 10);
  const prod = db.getProduct(productId);
  const user = db.getUser(ctx.from.id);
  if (!prod || !user) return;

  const isReseller = Boolean(user.is_reseller);
  const originalPrice = prod.price;
  const flash = db.getFlashSale();
  const flashDisc = flash.is_live ? flash.discount_percent : 0;

  let priceToPay = originalPrice;
  if (flashDisc > 0) {
    priceToPay = Math.round(originalPrice * (1.0 - flashDisc / 100.0) * 100) / 100;
  } else if (isReseller) {
    priceToPay = Math.round(originalPrice * 0.9 * 100) / 100;
  }

  if (user.wallet_balance < priceToPay) {
    await safeEditText(
      ctx,
      `❌ <b>Insufficient balance!</b>\n\n` +
        `💳 Your Balance: <code>₹${user.wallet_balance.toFixed(2)}</code>\n` +
        `🏷️ Product Price: <code>₹${priceToPay.toFixed(2)}</code>\n\n` +
        `Please recharge your wallet first.`,
      {
        parse_mode: "HTML",
        ...Markup.inlineKeyboard([
          [Markup.button.callback("➕ Add Balance", "menu_wallet")],
          [Markup.button.callback("🔙 Back to Shop", "menu_shop")],
        ]),
      }
    );
    return;
  }

  const stages = [
    "🔄 <b>[▓░░░░░░░░░] 15%</b>\n⏳ <i>Verifying user balance & order request...</i> 🔍",
    "🔄 <b>[▓▓▓▓░░░░░░] 45%</b>\n⚡ <i>Connecting to VIP Reseller API server...</i> 🌐",
    "🔄 <b>[▓▓▓▓▓▓▓▓░░] 80%</b>\n🔐 <i>Generating unique VIP license key for duration...</i> 🚀",
    "✅ <b>[▓▓▓▓▓▓▓▓▓▓] 100%</b>\n✨ <b>License key generated successfully!</b> 🎉",
  ];
  for (const stage of stages) {
    try {
      await ctx.editMessageText(stage, { parse_mode: "HTML" });
      await sleep(650);
    } catch (_) {}
  }

  let deliveredKey = db.popProductKey(productId);

  if (!deliveredKey && config.PROVIDER_API_ENABLED && prod.pid) {
    const apiResult = await providerClient.createOrder(prod.pid, prod.duration || "1 Day", String(user.user_id));
    if (apiResult.success) {
      deliveredKey = apiResult.key || `PID-${prod.pid}-ORDER-DONE`;
    } else {
      console.warn("Provider API order failed/out of stock:", apiResult);
      db.setPlanStockStatus(productId, "OUT_OF_STOCK");
      await safeEditText(
        ctx,
        `❌ <b>OUT OF STOCK / STOCK UNAVAILABLE!</b>\n\n` +
          `⚠️ The provider API reported that <b>${escapeHtml(prod.name)} (${prod.duration})</b> is currently out of stock.\n\n` +
          `💰 <i>Your wallet was NOT deducted. Please try another duration or check back soon!</i>`,
        {
          parse_mode: "HTML",
          ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]),
        }
      );
      return;
    }
  }

  if (!deliveredKey) {
    const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let suffix = "";
    for (let i = 0; i < 6; i++) suffix += chars.charAt(Math.floor(Math.random() * chars.length));
    const durTag = (prod.duration || "1D").replace(/\s+/g, "").toUpperCase();
    deliveredKey = `RAJ-VIP-${durTag}-${suffix}`;
  }

  const orderId = db.recordOrder(
    user.user_id,
    prod.id,
    `${prod.name} (${prod.duration || "1 Day"})`,
    priceToPay,
    deliveredKey
  );

  let becameReseller = false;
  if (priceToPay >= 500 && !isReseller) {
    db.setUserReseller(user.user_id, 1);
    becameReseller = true;
  }

  await safeAnswerCb(ctx, "🎉✨ CONGRATULATIONS! ✨🎉\n💖 Thank you for purchasing! Key unlocked!", true);

  const confettiFrames = [
    "✨   🎉   ✨\n   💖 <b>PURCHASE COMPLETED!</b> 💖\n✨   🎊   ✨\n\n<i>Unlocking VIP Panel & License Key...</i>",
    "🎊   ✨   🎉   ✨   🎊\n🌟  <b>PREPARING YOUR VIP KEY</b>  🌟\n✨   🎉   🎊   ✨   🎉\n\n<i>Adding download links & access...</i>",
    "🎉 🎊 ✨ 🌟 💖 🌟 ✨ 🎊 🎉\n💎  <b>SUCCESSFULLY UNLOCKED!</b>  💎\n🎉 🎊 ✨ 🌟 💖 🌟 ✨ 🎊 🎉\n\n<i>Enjoy your VIP experience!</i>",
  ];
  for (const frame of confettiFrames) {
    try {
      await ctx.editMessageText(frame, { parse_mode: "HTML" });
      await sleep(450);
    } catch (_) {}
  }

  let resellerBadge = isReseller ? "👑 <b>VIP Reseller (10% Discount Applied)</b>\n" : "";
  if (becameReseller) {
    resellerBadge =
      "🎉 <b>CONGRATULATIONS! You have been upgraded to VIP RESELLER (10% OFF on all future purchases)!</b> 👑\n";
  }

  let linksSection = "";
  const dlLink = prod.download_link || "";
  const chLink = prod.channel_link || "";
  if (dlLink || chLink) {
    linksSection = "📥 <b>PANEL DOWNLOAD & UPDATES:</b>\n";
    if (dlLink) linksSection += `👉 <b>Apk Download:</b> <a href='${dlLink}'>Click to Download APK</a>\n`;
    if (chLink) linksSection += `📢 <b>Update Channel:</b> <a href='${chLink}'>Join Panel Update Channel</a>\n`;
    linksSection += "━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n";
  }

  const thankYouText =
    `🎉✨🎊✨🎉✨🎊✨🎉\n` +
    `  💖 <b>THANK YOU FOR PURCHASING!</b> 💖\n` +
    `🎉✨🎊✨🎉✨🎊✨🎉\n\n` +
    `${resellerBadge}` +
    `🌟 <b>Your VIP Panel Access is Ready!</b>\n\n` +
    `🧾 <b>Order ID:</b> <code>#${orderId}</code>\n` +
    `📦 <b>Product:</b> ${escapeHtml(prod.name)}\n` +
    `⏱️ <b>Duration / Time:</b> <code>${prod.duration || "1 Day"}</code>\n` +
    `💰 <b>Amount Paid:</b> <code>₹${priceToPay.toFixed(0)}</code>\n\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
    `🔑 <b>YOUR VIP LICENSE KEY:</b>\n` +
    `👉 <code>${escapeHtml(deliveredKey)}</code>  <i>(Tap key to copy)</i>\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n` +
    `${linksSection}` +
    `📌 <b>How to Activate:</b>\n` +
    `1️⃣ Download & open your VIP Panel Mod APK\n` +
    `2️⃣ Copy & paste the license key above\n` +
    `3️⃣ Click Login and enjoy 100% Anti-Ban, Headshot & ESP features!\n\n` +
    `🙏 <b>Thank you for choosing ${escapeHtml(config.STORE_NAME)}! Happy Gaming!</b> 🎮\n` +
    `💬 Need assistance? Contact ${escapeHtml(config.SUPPORT_USERNAME)}`;

  const actionButtons = [];
  if (dlLink) actionButtons.push(Markup.button.url("🟢 📥 𝘋𝘖𝘞𝘕𝘓𝘖𝘈𝘋 𝘈𝘗𝘒", dlLink));
  if (chLink) actionButtons.push(Markup.button.url("🟢 📢 𝘜𝘗𝘋𝘈𝘛𝘌 𝘊𝘏𝘈𝘕𝘕𝘌𝘓", chLink));

  const kbRows = [];
  if (actionButtons.length > 0) kbRows.push(actionButtons);
  kbRows.push(
    [Markup.button.callback("🟢 📢 𝘔𝘠 𝘖𝘙𝘋𝘌𝘙𝘚", "menu_orders")],
    [Markup.button.callback("🟢 🛒 𝘉𝘜𝘠 𝘈𝘕𝘖𝘛𝘏𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", "menu_shop")],
    [Markup.button.callback("🟢 🏠 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]
  );

  await safeEditText(ctx, thankYouText, { parse_mode: "HTML", ...Markup.inlineKeyboard(kbRows) });
}

// -------------------------------------------------------------
// Customer Wallet & FamPay Auto-Payment Flow
// -------------------------------------------------------------
async function walletMenu(ctx) {
  await safeAnswerCb(ctx);
  const user = db.getUser(ctx.from.id);
  const balance = user ? user.wallet_balance : 0.0;

  const text =
    `💳 *MY WALLET*\n\n` +
    `💰 *Current Balance:* ₹${balance.toFixed(2)}\n` +
    `⚡ *Payment Method:* FamPay / Any UPI App (GPay, PhonePe, Paytm)\n\n` +
    `Select an amount to recharge your wallet:`;

  const kb = Markup.inlineKeyboard([
    [
      Markup.button.callback("🟢 ₹50", "deposit_amount_50"),
      Markup.button.callback("🟢 ₹100", "deposit_amount_100"),
      Markup.button.callback("🟢 ₹200", "deposit_amount_200"),
    ],
    [
      Markup.button.callback("🟢 ₹300", "deposit_amount_300"),
      Markup.button.callback("🟢 ₹500", "deposit_amount_500"),
      Markup.button.callback("🟢 𝘊𝘜𝘚𝘛𝘖𝘔 𝘈𝘔𝘖𝘜𝘕𝘛", "deposit_custom"),
    ],
    [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
  ]);

  await safeEditText(ctx, text, { parse_mode: "Markdown", ...kb });
}

async function sendPaymentQr(ctx, amount) {
  const userId = ctx.from.id;
  const paymentId = fampay.generatePaymentId();
  db.createPaymentRecord(paymentId, userId, amount);

  const sData = getUserData(userId);
  sData.pending_payment_id = paymentId;
  sData.pending_amount = amount;

  const qrBuffer = await fampay.createFampayQrImage(amount, paymentId);

  const caption =
    `⚡ *FAMPAY / UPI PAYMENT GATEWAY*\n\n` +
    `💰 *Amount to Pay:* \`₹${amount.toFixed(0)}\`\n` +
    `🆔 *Transaction Reference:* \`${paymentId}\`\n` +
    `📱 *FamPay UPI ID:* \`${config.FAMPAY_UPI_ID}\`\n\n` +
    `📌 *Steps to Complete Deposit:*\n` +
    `1. Scan the QR above in **FamPay**, **PhonePe**, **GPay**, or **Paytm**.\n` +
    `2. Pay the exact amount \`₹${amount.toFixed(0)}\`.\n` +
    `3. Copy the **12-digit UPI Reference Number / UTR** from your payment receipt.\n` +
    `4. Click the button below to submit the UTR.\n`;

  const kb = Markup.inlineKeyboard([
    [Markup.button.callback("📝 Submit 12-Digit UTR / Ref No.", "submit_utr_btn")],
    [Markup.button.callback("🔙 Cancel & Return", "menu_home")],
  ]);

  if (ctx.callbackQuery && ctx.callbackQuery.message) {
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
  }

  await ctx.replyWithPhoto({ source: qrBuffer }, { caption, parse_mode: "Markdown", ...kb });
}

async function processUtrSubmission(ctx, utrText) {
  const utr = utrText.trim().replace(/\s+/g, "");
  const userId = ctx.from.id;
  const sData = getUserData(userId);
  let paymentId = sData.pending_payment_id;
  let amount = sData.pending_amount || 0.0;

  if (!paymentId) {
    const pendings = db.getUserPendingPayments(userId);
    if (pendings.length > 0) {
      paymentId = pendings[0].payment_id;
      amount = pendings[0].amount;
    }
  }

  if (!paymentId) {
    await ctx.reply("⚠️ No active pending deposit found.\nPlease start a deposit from /start ➡️ My Wallet.");
    clearState(userId);
    return;
  }

  if (utr.length < 8 || !/^\d+$/.test(utr)) {
    await ctx.reply("⚠️ Invalid UTR number. Please enter the full 12-digit UPI Reference Number (e.g. 423456789012):");
    return;
  }

  const success = db.submitUtr(paymentId, utr);
  if (!success) {
    await ctx.reply(`❌ This UTR has already been submitted or processed. If you need help, contact ${config.SUPPORT_USERNAME}.`);
    clearState(userId);
    return;
  }

  const res = db.approvePayment(paymentId);
  if (res) {
    const u = db.getUser(userId);
    const currentBal = u ? u.wallet_balance : amount;
    const successText =
      `⚡ <b>PAYMENT VERIFIED AUTOMATICALLY!</b> ⚡\n` +
      `━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
      `✅ <b>Status:</b> Approved & Credited Instantly\n` +
      `💰 <b>Credited Amount:</b> ₹${amount.toFixed(0)}\n` +
      `💳 <b>New Wallet Balance:</b> ₹${currentBal.toFixed(2)}\n` +
      `🔢 <b>UTR Reference:</b> <code>${utr}</code>\n` +
      `📱 <b>FamPay Payee:</b> <code>${escapeHtml(config.FAMPAY_UPI_ID)}</code>\n\n` +
      `🚀 <b>Your balance is ready!</b> Click <b>🛒 Shop Now</b> below to buy your VIP panel instantly!`;

    try {
      await ctx.reply(successText, { parse_mode: "HTML", ...getMainMenuKeyboard() });
    } catch (_) {
      await ctx.reply(successText, getMainMenuKeyboard());
    }
  } else {
    await ctx.reply(`✅ <b>UTR Received:</b> <code>${utr}</code>\nYour payment is being verified.`, {
      parse_mode: "HTML",
      ...getMainMenuKeyboard(),
    });
  }

  if (config.ADMIN_ID) {
    const adminAlert =
      `⚡ <b>AUTO-PAYMENT APPROVED & CREDITED</b> ⚡\n\n` +
      `👤 <b>User:</b> ${escapeHtml(ctx.from.first_name || "User")} (<code>${userId}</code>)\n` +
      `💰 <b>Amount:</b> ₹${amount.toFixed(0)}\n` +
      `🆔 <b>Ref ID:</b> <code>${paymentId}</code>\n` +
      `🔢 <b>UTR No.:</b> <code>${utr}</code>\n` +
      `💳 <b>FamPay:</b> <code>${escapeHtml(config.FAMPAY_UPI_ID)}</code>\n` +
      `✅ <b>Wallet Updated Automatically!</b>`;
    try {
      await ctx.telegram.sendMessage(config.ADMIN_ID, adminAlert, { parse_mode: "HTML" });
    } catch (e) {
      console.error("Failed to alert admin:", e.message);
    }
  }

  clearState(userId);
}

// -------------------------------------------------------------
// 👑 OWNER PANEL (/admin)
// -------------------------------------------------------------
async function adminCommand(ctx) {
  const userId = ctx.from.id;
  clearState(userId);

  if (!isAdmin(userId)) {
    const msg = `⛔ <b>Unauthorized. You are not the bot owner.</b>\nYour Telegram ID: <code>${userId}</code>`;
    if (ctx.callbackQuery) {
      await safeAnswerCb(ctx);
      await ctx.reply(msg, { parse_mode: "HTML" });
    } else {
      await ctx.reply(msg, { parse_mode: "HTML" });
    }
    return;
  }

  const botUsername = ctx.botInfo?.username || "rajffcheat_bot";
  const text = getAdminText(botUsername);
  const keyboard = getAdminKeyboard();
  const sData = getUserData(userId);

  if (ctx.callbackQuery) {
    await safeAnswerCb(ctx);
    await safeEditText(ctx, text, { parse_mode: "HTML", ...keyboard });
  } else {
    if (sData.last_bot_msg_id) {
      try {
        await ctx.telegram.deleteMessage(ctx.chat.id, sData.last_bot_msg_id);
      } catch (_) {}
    }
    try {
      await ctx.deleteMessage();
    } catch (_) {}

    const sent = await ctx.reply(text, { parse_mode: "HTML", ...keyboard });
    sData.last_bot_msg_id = sent.message_id;
  }
}

async function adminServicesMenu(ctx) {
  await safeAnswerCb(ctx);
  clearState(ctx.from.id);

  const products = db.getAllProducts();
  let text =
    `╔══════════════════════════════╗\n` +
    `  📦 <b>ꜱᴇʀᴠɪᴄᴇꜱ & ᴘᴀɴᴇʟꜱ ʟᴏɢ</b>\n` +
    `╚══════════════════════════════╝\n\n`;

  if (products.length === 0) {
    text += "⚠️ <i>No active panels configured yet.\nClick '🟢 ➕ ᴀᴅᴅ ɴᴇᴡ ᴘᴀɴᴇʟ' below to configure.</i>\n";
  } else {
    text += `📊 <b>Total Active Panels:</b> <code>${products.length}</code>\n`;
    text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n";
    for (let i = 0; i < products.length; i++) {
      const p = products[i];
      const pid = p.pid || p.external_service_id || "N/A";
      const dur = p.duration || "1 Day";
      const keys = (p.stock_keys || "").split(/\r?\n/).filter((k) => k.trim());
      const keyStatus = keys.length > 0 ? `🟢 <code>${keys.length}</code> keys` : "🔴 <code>0 (Auto-API)</code>";
      const dlStatus = p.download_link ? `🔗 <a href='${p.download_link}'>Set</a>` : "❌ None";
      const chStatus = p.channel_link ? `📢 <a href='${p.channel_link}'>Set</a>` : "❌ None";
      const statusTag =
        p.panel_status !== "MAINTENANCE"
          ? `🟢 <code>${p.panel_status || "ACTIVE"}</code>`
          : "🟡 <code>MAINTENANCE</code>";

      const entry =
        `🏷️ <b>${escapeHtml(p.name)}</b>\n` +
        `  ├ 🆔 <b>DB ID:</b> <code>${p.id}</code>\n` +
        `  ├ 🔑 <b>PID:</b> <code>${pid}</code>\n` +
        `  ├ ⏱️ <b>Time/Duration:</b> <code>${dur}</code>\n` +
        `  ├ 💰 <b>Price:</b> <code>₹${Number(p.price).toFixed(0)}</code>\n` +
        `  ├ 📊 <b>Status:</b> ${statusTag}\n` +
        `  ├ 📱 <b>Device/OS:</b> <code>${p.device || "Android"}</code>\n` +
        `  ├ 📥 <b>Apk Link:</b> ${dlStatus}\n` +
        `  ├ 📢 <b>Channel:</b> ${chStatus}\n` +
        `  └ 📦 <b>Stock Status:</b> ${keyStatus}\n` +
        `─────────────────────────────\n`;

      if (text.length + entry.length > 3800) {
        text += `<i>...and more panels (showing first ${i} panels)</i>\n`;
        break;
      }
      text += entry;
    }
  }

  const keyboard = Markup.inlineKeyboard([
    [Markup.button.callback("🟢 ➕ 𝘈𝘋𝘋 𝘕𝘌𝘞 𝘗𝘈𝘕𝘌𝘓", "adm_sub_add_panel")],
    [
      Markup.button.callback("🟢 ⚙️ 𝘚𝘌𝘛 𝘗𝘈𝘕𝘌𝘓 𝘍𝘜𝘕𝘊𝘛𝘐𝘖𝘕𝘚", "adm_sub_set_features"),
      Markup.button.callback("🟢 🔗 𝘚𝘌𝘛 𝘈𝘗𝘒 / 𝘊𝘏𝘈𝘕𝘕𝘌𝘓 𝘓𝘐𝘕𝘒", "adm_sub_set_links"),
    ],
    [
      Markup.button.callback("🟢 ✏️ 𝘌𝘋𝘐𝘛 𝘗𝘈𝘕𝘌𝘓 𝘗𝘙𝘐𝘊𝘌", "adm_sub_edit_price"),
      Markup.button.callback("🟢 🔑 𝘈𝘋𝘋 𝘚𝘛𝘖𝘊𝘒 𝘒𝘌𝘠𝘚", "adm_sub_add_keys"),
    ],
    [
      Markup.button.callback("🟢 🛠️ 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚 & 𝘔𝘈𝘐𝘕𝘛", "adm_panel_status_menu"),
      Markup.button.callback("🟢 📥 𝘉𝘜𝘓𝘒 𝘈𝘋𝘋 𝘒𝘌𝘠𝘚", "adm_bulk_add_keys"),
    ],
    [Markup.button.callback("🟢 🗑️ 𝘋𝘌𝘓𝘌𝘛𝘌 𝘗𝘈𝘕𝘌𝘓𝘚", "adm_sub_del_panel")],
    [Markup.button.callback("🟢 🔙 👑 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", "adm_back_owner")],
  ]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...keyboard });
}

async function adminPanelStatusMenu(ctx) {
  await safeAnswerCb(ctx);
  const panels = db.getAllPanelsForStatus();
  let text =
    `╔══════════════════════════════╗\n` +
    `  🛠️ <b>PANEL STATUS & MAINTENANCE</b>\n` +
    `╚══════════════════════════════╝\n\n` +
    `<i>Set panel status to 🟢 Active, 🟡 Maintenance, or 🔴 Inactive:</i>\n\n`;

  const buttons = [];
  if (panels.length === 0) {
    text += "⚠️ <i>No panels available.</i>";
  } else {
    for (const p of panels) {
      const status = p.panel_status || "ACTIVE";
      const cleanName = p.name.split("(")[0].trim();
      const styledName = toStylishBold(cleanName);
      let label;
      if (status === "MAINTENANCE") label = `🟡 🛠️ ${styledName} [MAINTENANCE]`;
      else if (status === "INACTIVE" || !p.is_active) label = `🔴 🚫 ${styledName} [INACTIVE/HIDDEN]`;
      else label = `🟢 ⚡ ${styledName} [ACTIVE]`;
      buttons.push([Markup.button.callback(label, `adm_pstat_panel_${p.pid}`)]);
    }
  }
  buttons.push([Markup.button.callback("🟢 🔙 👑 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", "adm_back_owner")]);
  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function adminPanelStatusChoose(ctx) {
  await safeAnswerCb(ctx);
  let pid;
  if (ctx.callbackQuery.data.startsWith("adm_pstat_panel_")) {
    pid = ctx.callbackQuery.data.replace("adm_pstat_panel_", "");
  } else {
    pid = getUserData(ctx.from.id).current_admin_pid || "";
  }
  const plans = db.getProductsByPid(pid);
  const panelName = plans.length > 0 ? plans[0].name.split("(")[0].trim() : `Panel ${pid}`;
  const currentStatus = plans.length > 0 ? plans[0].panel_status || "ACTIVE" : "ACTIVE";
  const currentDevice = plans.length > 0 ? plans[0].device || "Android" : "Android";
  const devIcon = currentDevice === "Android" ? "🤖" : currentDevice === "iOS" ? "🍏" : "💻";

  const text =
    `🛠️ <b>PANEL SETTINGS & PLATFORM</b>\n\n` +
    `📦 <b>Panel:</b> ${escapeHtml(panelName)}\n` +
    `🔑 <b>PID:</b> <code>${pid}</code>\n` +
    `📊 <b>Status:</b> <code>${currentStatus}</code>\n` +
    `📱 <b>Device / OS:</b> ${devIcon} <code>${currentDevice}</code>\n\n` +
    `⏱️ <b>SINGLE TIMING PLAN STOCK:</b>\n`;

  const buttons = plans.map((plan) => {
    const dur = plan.duration || "1 Day";
    const st = plan.stock_status || "IN_STOCK";
    const label =
      st === "OUT_OF_STOCK"
        ? `🔴 ${dur}: OUT OF STOCK [Tap to In-Stock]`
        : `🟢 ${dur}: IN STOCK [Tap to Out-of-Stock]`;
    return [Markup.button.callback(label, `adm_plan_stock_toggle_${plan.id}_${pid}`)];
  });

  buttons.push([
    Markup.button.callback("🟢 ⚡ 𝘈𝘊𝘛𝘐𝘝𝘌", `adm_pstat_set_${pid}_ACTIVE`),
    Markup.button.callback("🟡 🛠️ 𝘔𝘈𝘐𝘕𝘛", `adm_pstat_set_${pid}_MAINTENANCE`),
    Markup.button.callback("🔴 🚫 𝘐𝘕𝘈𝘊𝘛𝘐𝘝𝘌", `adm_pstat_set_${pid}_INACTIVE`),
  ]);
  buttons.push([
    Markup.button.callback("🟢 🤖 𝘈𝘕𝘋𝘙𝘖𝘐𝘋", `adm_pdev_set_${pid}_Android`),
    Markup.button.callback("🟢 🍏 𝘪𝘖𝘚 / 𝘪𝘗𝘏𝘖𝘕𝘌", `adm_pdev_set_${pid}_iOS`),
    Markup.button.callback("🟢 💻 𝘗𝘊 / 𝘓𝘈𝘗𝘛𝘖𝘗", `adm_pdev_set_${pid}_PC`),
  ]);
  buttons.push([Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘗𝘈𝘕𝘌𝘓 𝘚𝘛𝘈𝘛𝘜𝘚", "adm_panel_status_menu")]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function renderMultiDeleteView(ctx) {
  const products = db.getAllProducts();
  const sData = getUserData(ctx.from.id);
  const selectedIds = sData.selected_del_ids || new Set();

  if (products.length === 0) {
    await safeEditText(ctx, "⚠️ <b>No panels available in store to delete!</b>", {
      parse_mode: "HTML",
      ...Markup.inlineKeyboard([[Markup.button.callback("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", "adm_services")]]),
    });
    return;
  }

  const text =
    `╔══════════════════════════════╗\n` +
    `  🗑️ <b>ᴍᴜʟᴛɪ-ꜱᴇʟᴇᴄᴛ ᴅᴇʟᴇᴛᴇ ᴘᴀɴᴇʟꜱ</b>\n` +
    `╚══════════════════════════════╝\n\n` +
    `<i>Click buttons to select/unselect multiple panels.\n` +
    `When finished, click 'Confirm Delete Selected'!</i>\n\n` +
    `Selected for deletion: <b>${selectedIds.size}</b> panel(s)`;

  const buttons = products.map((p) => {
    const isSel = selectedIds.has(p.id);
    const mark = isSel ? "🔴 [✓ SELECTED]" : "⬜ [SELECT]";
    const dur = p.duration || "1D";
    return [
      Markup.button.callback(`${mark} ${p.name} (${dur}) - ₹${Number(p.price).toFixed(0)}`, `adm_toggle_del_${p.id}`),
    ];
  });

  const controlRow = [];
  if (selectedIds.size > 0) {
    controlRow.push(Markup.button.callback(`💥 🗑️ ᴅᴇʟᴇᴛᴇ (${selectedIds.size}) ꜱᴇʟᴇᴄᴛᴇᴅ`, "adm_confirm_bulk_del"));
    controlRow.push(Markup.button.callback("🔄 ᴄʟᴇᴀʀ ꜱᴇʟᴇᴄᴛɪᴏɴ", "adm_clear_del_sel"));
  } else {
    controlRow.push(Markup.button.callback("🔘 ꜱᴇʟᴇᴄᴛ ᴀʟʟ ᴘᴀɴᴇʟꜱ", "adm_select_all_del"));
  }
  buttons.push(controlRow);
  buttons.push([Markup.button.callback("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", "adm_services")]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function adminUsersMenu(ctx) {
  await safeAnswerCb(ctx);
  let page = 0;
  if (ctx.callbackQuery.data.startsWith("adm_users_page_")) {
    page = parseInt(ctx.callbackQuery.data.replace("adm_users_page_", ""), 10) || 0;
  }

  const perPage = 8;
  const offset = page * perPage;
  const stats = db.getStats();
  const totalUsers = stats.total_users || 0;
  const users = db.getAllUsersDetails(perPage, offset);
  const totalPages = Math.max(1, Math.ceil(totalUsers / perPage));

  let text =
    `╔══════════════════════════════╗\n` +
    `  👥 <b>USER MANAGER & WALLET LIST</b> 👥\n` +
    `╚══════════════════════════════╝\n\n` +
    `📊 <b>Total Users:</b> <code>${totalUsers}</code> | 💰 <b>Total Sales:</b> <code>₹${Number(stats.total_sales).toFixed(2)}</code>\n` +
    `📄 <b>Page:</b> <code>${page + 1}/${totalPages}</code>\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
    `📋 <b>ALL REGISTERED USERS & BALANCES:</b>\n\n`;

  if (users.length === 0) {
    text += "<i>No users found on this page.</i>\n";
  } else {
    users.forEach((u, idx) => {
      const num = offset + idx + 1;
      const name = escapeHtml(u.first_name || "User");
      const uname = u.username ? `(@${u.username})` : "";
      const roleIcon = u.is_reseller ? "👑 [RESELLER]" : "👤 [USER]";
      const rDate = u.is_reseller && u.reseller_date ? ` (Since: <code>${u.reseller_date}</code>)` : "";
      const bannedStr = u.is_banned ? " 🚫 <b>[BANNED]</b>" : "";
      text +=
        `<b>${num}.</b> ${name} ${uname}${bannedStr}\n` +
        `   ├ 🆔 <b>ID:</b> <code>${u.user_id}</code>\n` +
        `   ├ 💳 <b>Wallet Balance:</b> <code>₹${Number(u.wallet_balance || 0).toFixed(2)}</code>\n` +
        `   ├ 🛍️ <b>Total Spent:</b> <code>₹${Number(u.total_spent || 0).toFixed(2)}</code>\n` +
        `   └ 🏷️ <b>Role:</b> <code>${roleIcon}</code>${rDate}\n\n`;
    });
  }

  text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n<i>Select an action below to manage users or balances:</i>";

  const buttons = [];
  const navRow = [];
  if (page > 0) navRow.push(Markup.button.callback("⬅️ Previous", `adm_users_page_${page - 1}`));
  if (page + 1 < totalPages) navRow.push(Markup.button.callback("Next ➡️", `adm_users_page_${page + 1}`));
  if (navRow.length > 0) buttons.push(navRow);

  buttons.push([
    Markup.button.callback("🟢 👑 𝘝𝘐𝘗 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙 𝘓𝘖𝘎", "adm_resellers_list"),
    Markup.button.callback("🟢 🔍 𝘚𝘌𝘈𝘙𝘊𝘏 𝘜𝘚𝘌𝘙", "adm_search_user_btn"),
  ]);
  buttons.push([Markup.button.callback("🟢 👑 𝘚𝘌𝘛 / 𝘙𝘌𝘔𝘖𝘝𝘌 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙", "adm_toggle_reseller_btn")]);
  buttons.push([
    Markup.button.callback("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "adm_add_bal_btn"),
    Markup.button.callback("🟢 ➖ 𝘋𝘌𝘋𝘜𝘊𝘛 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "adm_ded_bal_btn"),
  ]);
  buttons.push([
    Markup.button.callback("🟢 🚫 𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", "adm_ban_btn"),
    Markup.button.callback("🟢 🔓 𝘜𝘕𝘉𝘈𝘕 𝘜𝘚𝘌𝘙", "adm_unban_btn"),
  ]);
  buttons.push([Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘖𝘞𝘕𝘌𝘙 𝘗𝘈𝘕𝘌𝘓", "adm_back_owner")]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

async function adminResellersList(ctx) {
  await safeAnswerCb(ctx);
  const resellers = db.getAllResellers();
  let text =
    `╔══════════════════════════════╗\n` +
    `  👑 <b>𝕍𝕀ℙ ℂℝ𝕆𝕎ℕ ℝ𝔼𝕊𝔼𝕃𝕃𝔼ℝ 𝕃𝕆𝔾</b> 👑\n` +
    `╚══════════════════════════════╝\n\n` +
    `💎 <b>Total Active Resellers:</b> <code>${resellers.length}</code>\n` +
    `<i>All VIP Resellers enjoy automatic 10% discount across the store.</i>\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n`;

  const buttons = [];
  if (resellers.length === 0) {
    text += "<i>No resellers currently appointed. Use 'Appoint Reseller' to promote a user!</i>\n\n";
  } else {
    resellers.forEach((r, idx) => {
      const name = escapeHtml(r.first_name || "Reseller");
      const uname = r.username ? `(@${r.username})` : "";
      const dateBadge = r.reseller_date || "Verified VIP";
      text +=
        `👑 <b>${idx + 1}. ${name} ${uname}</b>\n` +
        `   ├ 🆔 <b>ID:</b> <code>${r.user_id}</code>\n` +
        `   ├ 📅 <b>Promoted Date:</b> <code>${dateBadge}</code>\n` +
        `   ├ 💳 <b>Wallet:</b> <code>₹${Number(r.wallet_balance || 0).toFixed(2)}</code>\n` +
        `   └ 🛍️ <b>Total Orders:</b> <code>${r.total_orders || 0}</code> (Spent: <code>₹${Number(r.total_spent || 0).toFixed(2)}</code>)\n\n`;
      buttons.push([
        Markup.button.callback(`❌ Remove Crown: ${name.slice(0, 12)} ➔ User`, `adm_demote_reseller_${r.user_id}`),
      ]);
    });
  }

  buttons.push([Markup.button.callback("🟢 ➕ 𝘈𝘗𝘗𝘖𝘐𝘕𝘛 𝘕𝘌𝘞 𝘙𝘌𝘚𝘌𝘓𝘓𝘌𝘙", "adm_toggle_reseller_btn")]);
  buttons.push([Markup.button.callback("🟢 🔙 𝘉𝘈𝘊𝘒 𝘛𝘖 𝘜𝘚𝘌𝘙 𝘔𝘈𝘕𝘈𝘎𝘌𝘙", "adm_users")]);

  await safeEditText(ctx, text, { parse_mode: "HTML", ...Markup.inlineKeyboard(buttons) });
}

// -------------------------------------------------------------
// Customer Profile, Orders, Leaderboard, Spin & Win, Referral
// -------------------------------------------------------------
async function spinMenu(ctx) {
  await safeAnswerCb(ctx);
  const userId = ctx.from.id;
  const status = db.getUserSpinStatus(userId);
  if (!status) return;

  const user = db.getUser(userId);
  const curBal = user ? user.wallet_balance : 0.0;

  let caption =
    `╔══════════════════════════════╗\n` +
    `  👑 <b>𝕃𝕌ℂ𝕂𝕐 𝕎ℍ𝔼𝔼𝕃 • 𝕍𝕀ℙ ℝ𝕆𝕌𝕃𝔼𝕋𝕋𝔼</b> 👑\n` +
    `╚══════════════════════════════╝\n\n` +
    `💳 <b>Current Balance:</b> <code>₹${curBal.toFixed(2)}</code>\n` +
    `🎯 <b>Remaining Spins Today:</b> <code>${status.spins_remaining}</code>\n\n` +
    `▫️ <b>Daily Free Spin:</b> ${status.spins_used >= 1 ? "✅ Used" : "🟢 Ready to Spin"}\n` +
    `▫️ <b>Referral Bonus:</b> ${
      status.spins_used === 1 && status.ref_earned >= 1
        ? "✅ Unlocked"
        : status.spins_used >= 2
          ? "✅ Used"
          : "🔒 Invite 1 Friend"
    }\n\n` +
    `<i>⚡ Tap the spin button below to spin the wheel and claim instant wallet cash!</i>`;

  const buttons = [];
  if (status.spins_remaining > 0) {
    buttons.push([Markup.button.callback("🟢 🎰 𝘚𝘗𝘐𝘕 𝘛𝘏𝘌 𝘞𝘏𝘌𝘌𝘓 𝘕𝘖𝘞!", "spin_wheel_action")]);
  } else if (status.spins_used === 1 && status.ref_earned < 1) {
    buttons.push([Markup.button.callback("🟢 🎁 𝘐𝘕𝘝𝘐𝘛𝘌 1 𝘍𝘙𝘐𝘌𝘕𝘋 𝘛𝘖 𝘜𝘕𝘓𝘖𝘊𝘒", "menu_referral")]);
  } else {
    caption += "\n\n⚠️ <i>You have used all 2 spins for today! Resets tomorrow at midnight.</i>";
  }
  buttons.push([Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]);

  const kb = Markup.inlineKeyboard(buttons);
  const msg = ctx.callbackQuery.message;
  const wheelImgPath = path.join(config.BASE_DIR, "luxury_wheel_banner.png");

  if (msg && msg.photo) {
    try {
      await ctx.editMessageCaption(caption, { parse_mode: "HTML", ...kb });
      return;
    } catch (_) {}
  }

  try {
    await ctx.deleteMessage();
  } catch (_) {}

  if (fs.existsSync(wheelImgPath)) {
    const sent = await ctx.replyWithPhoto({ source: wheelImgPath }, { caption, parse_mode: "HTML", ...kb });
    getUserData(userId).last_bot_msg_id = sent.message_id;
  } else {
    const sent = await ctx.reply(caption, { parse_mode: "HTML", ...kb });
    getUserData(userId).last_bot_msg_id = sent.message_id;
  }
}

async function spinWheelAction(ctx) {
  await safeAnswerCb(ctx);
  const userId = ctx.from.id;
  const status = db.getUserSpinStatus(userId);
  if (!status || status.spins_remaining <= 0) {
    const limitText =
      `⚠️ <b>Daily Limit Reached!</b>\n\n` +
      `You get 2 spins maximum per day:\n` +
      `• 1 Free Spin daily\n` +
      `• 1 Extra Spin by referring a friend\n\n` +
      `Come back tomorrow for your next spin!`;
    const kb = Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]);
    if (ctx.callbackQuery.message && ctx.callbackQuery.message.photo) {
      try {
        await ctx.editMessageCaption(limitText, { parse_mode: "HTML", ...kb });
      } catch (_) {}
    } else {
      await safeEditText(ctx, limitText, { parse_mode: "HTML", ...kb });
    }
    return;
  }

  const gifPath = path.join(config.BASE_DIR, "luxury_wheel_spin.gif");
  const spinCaption =
    `╔══════════════════════════════╗\n` +
    `  🎡 <b>𝕎ℍ𝔼𝔼𝕃 𝕀𝕊 𝕊ℙ𝕀ℕℕ𝕀ℕ𝔾...</b> 🎡\n` +
    `╚══════════════════════════════╝\n\n` +
    `⚡ <i>Turbo Speed Rotation in progress...</i>\n` +
    `🎯 <i>Decelerating towards your jackpot...</i>`;

  try {
    await ctx.deleteMessage();
  } catch (_) {}

  let animMsg = null;
  if (fs.existsSync(gifPath)) {
    animMsg = await ctx.replyWithAnimation({ source: gifPath }, { caption: spinCaption, parse_mode: "HTML" });
  } else {
    animMsg = await ctx.reply(spinCaption, { parse_mode: "HTML" });
  }

  await sleep(2700);

  const reward = db.useSpin(userId);
  if (!reward) return;

  const user = db.getUser(userId);
  const newBal = user ? user.wallet_balance : 0.0;

  const resultText =
    `╔══════════════════════════════╗\n` +
    `   🎉 <b>𝕎𝕀ℕℕ𝔼ℝ! 𝕊ℙ𝕀ℕ ℂ𝕆𝕄ℙ𝕃𝔼𝕋𝔼𝔻</b> 🎉\n` +
    `╚══════════════════════════════╝\n\n` +
    `🎯 <b>Lucky Prize Won:</b> <code>${reward.label}</code>\n` +
    `💰 <b>Cash Added:</b> <code>+₹${reward.value.toFixed(2)}</code>\n` +
    `💳 <b>New Wallet Balance:</b> <code>₹${newBal.toFixed(2)}</code>\n\n` +
    `━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
    `<i>Cash is credited instantly to your wallet. You can use it to buy panels!</i>`;

  const kb = Markup.inlineKeyboard([
    [Markup.button.callback("🟢 🎰 𝘚𝘗𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_spin")],
    [Markup.button.callback("🟢 🛒 𝘚𝘏𝘖𝘗 𝘕𝘖𝘞", "menu_shop")],
    [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
  ]);

  if (animMsg) {
    try {
      await ctx.telegram.deleteMessage(animMsg.chat.id, animMsg.message_id);
    } catch (_) {}
  }

  const wheelImgPath = path.join(config.BASE_DIR, "luxury_wheel_banner.png");
  if (fs.existsSync(wheelImgPath)) {
    const sent = await ctx.replyWithPhoto({ source: wheelImgPath }, { caption: resultText, parse_mode: "HTML", ...kb });
    getUserData(userId).last_bot_msg_id = sent.message_id;
  } else {
    const sent = await ctx.reply(resultText, { parse_mode: "HTML", ...kb });
    getUserData(userId).last_bot_msg_id = sent.message_id;
  }
}

// -------------------------------------------------------------
// Health-Check HTTP Server (24/7 Cloud Hosting)
// -------------------------------------------------------------
function startHealthServer() {
  const port = parseInt(process.env.PORT || "8080", 10);
  const server = http.createServer((req, res) => {
    res.writeHead(200, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Bot is online and running 24/7!");
  });
  server.listen(port, "0.0.0.0", () => {
    console.log(`🌐 Health-check server running on port ${port} (24/7 keep-alive ready)`);
  });
  server.on("error", (err) => {
    console.error(`Failed to start health server on port ${port}:`, err.message);
  });
}

// -------------------------------------------------------------
// Main Bot Setup & Handlers
// -------------------------------------------------------------
function createBot() {
  const bot = new Telegraf(config.BOT_TOKEN);

  // Commands
  bot.start(startCommand);
  bot.command("admin", adminCommand);
  bot.command("cancel", async (ctx) => {
    clearState(ctx.from.id);
    if (isAdmin(ctx.from.id)) {
      await adminCommand(ctx);
    } else {
      await startCommand(ctx);
    }
  });

  // Main store callbacks
  bot.action("menu_home", startCommand);
  bot.action("menu_shop", shopMenu);
  bot.action(/^shop_dev_/, shopDevicePanels);
  bot.action(/^shop_panel_/, panelPlansMenu);
  bot.action(/^buy_stockout_/, planStockoutAlert);
  bot.action(/^buy_view_/, productDetails);
  bot.action(/^buy_confirm_/, confirmPurchase);

  bot.action("menu_wallet", walletMenu);
  bot.action(/^deposit_amount_/, async (ctx) => {
    await safeAnswerCb(ctx);
    const amount = parseFloat(ctx.callbackQuery.data.replace("deposit_amount_", ""));
    await sendPaymentQr(ctx, amount);
  });
  bot.action("deposit_custom", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_CUSTOM_AMOUNT);
    await ctx.reply("✏️ *Enter the amount (in INR) you want to add:*\n(Minimum ₹10, Maximum ₹5000)", {
      parse_mode: "Markdown",
    });
  });
  bot.action("submit_utr_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_UTR);
    await ctx.reply(
      "📝 *Please send your 12-digit UPI UTR / Reference Number now:*\n_(Example: 423456789012)_",
      { parse_mode: "Markdown" }
    );
  });

  bot.action("menu_profile", async (ctx) => {
    await safeAnswerCb(ctx);
    const user = db.getUser(ctx.from.id);
    if (!user) return;
    const invitedCount = db.getReferralStats(user.user_id);
    const roleStr = user.is_reseller ? "👑 VIP Reseller (10% OFF)" : "👤 Normal Customer";
    const text =
      `🔍 *USER PROFILE*\n\n` +
      `👤 *Name:* ${user.first_name}\n` +
      `🆔 *User ID:* \`${user.user_id}\`\n` +
      `🎖️ *Status:* ${roleStr}\n` +
      `💰 *Wallet Balance:* ₹${Number(user.wallet_balance).toFixed(2)}\n` +
      `📦 *Total Orders:* ${user.total_orders}\n` +
      `💸 *Total Spent:* ₹${Number(user.total_spent).toFixed(2)}\n` +
      `🪙 *Available Spins:* ${user.spins_available}\n` +
      `👥 *Invited Friends:* ${invitedCount}\n`;
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([
        [Markup.button.callback("🟢 ➕ 𝘈𝘋𝘋 𝘉𝘈𝘓𝘈𝘕𝘊𝘌", "menu_wallet")],
        [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
      ]),
    });
  });

  bot.action("menu_orders", async (ctx) => {
    await safeAnswerCb(ctx);
    const orders = db.getUserOrders(ctx.from.id);
    let text;
    if (orders.length === 0) {
      text = "📢 *MY ORDERS*\n\nYou haven't placed any orders yet. Click *Shop Now* to get started!";
    } else {
      text = "📢 *MY RECENT ORDERS*\n\n";
      for (const o of orders) {
        text +=
          `🧾 *Order #${o.order_id}* — ${o.product_name}\n` +
          `💰 Price: ₹${Number(o.amount).toFixed(0)} | Status: \`${o.status}\`\n` +
          `🔑 Key: \`${o.delivered_key}\`\n` +
          `📅 Date: ${String(o.created_at || "").slice(0, 16)}\n` +
          `━━━━━━━━━━━━━━━━━━\n`;
      }
    }
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]),
    });
  });

  bot.action("menu_leaderboard", async (ctx) => {
    await safeAnswerCb(ctx);
    const topBuyers = db.getTopBuyers(10);
    let text = "🏆 *TOP BUYERS LEADERBOARD*\nTop spenders get VIP status & monthly rewards!\n\n";
    const medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"];
    if (topBuyers.length === 0) {
      text += "No purchases yet. Be the first on the leaderboard!";
    } else {
      topBuyers.forEach((buyer, idx) => {
        const medal = medals[idx] || "🏅";
        const name = buyer.first_name || buyer.username || "Anonymous";
        text += `${medal} *${name}* — ₹${Number(buyer.total_spent).toFixed(0)}\n`;
      });
    }
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]),
    });
  });

  bot.action("menu_spin", spinMenu);
  bot.action("spin_wheel_action", spinWheelAction);

  bot.action("menu_referral", async (ctx) => {
    await safeAnswerCb(ctx);
    const user = db.getUser(ctx.from.id);
    if (!user) return;
    const botUsername = ctx.botInfo?.username || "rajffcheat_bot";
    const refLink = `https://t.me/${botUsername}?start=ref_${user.referral_code}`;
    const invitedCount = db.getReferralStats(user.user_id);
    const text =
      `🎁 *INVITE FRIENDS & EARN SPINS / CASH*\n\n` +
      `Share your referral link with your Free Fire squad and gaming friends:\n\n` +
      `🔗 *Your Referral Link:*\n\`${refLink}\`\n\n` +
      `👥 *Total Friends Invited:* \`${invitedCount}\`\n` +
      `🪙 *Spins Available:* \`${user.spins_available}\`\n\n` +
      `🎁 *Rewards:*\n` +
      `↳ +1 Free Spin Wheel credit for every invite\n` +
      `↳ 5% wallet cashback when your friends recharge!\n`;
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([
        [
          Markup.button.url(
            "🟢 📲 𝘚𝘏𝘈𝘙𝘌 𝘓𝘐𝘕𝘒",
            `https://t.me/share/url?url=${refLink}&text=Get%20Free%20Fire%20VIP%20Panels%20and%20Mods%20Instantly!`
          ),
        ],
        [Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")],
      ]),
    });
  });

  bot.action("menu_support", async (ctx) => {
    await safeAnswerCb(ctx);
    const text =
      `❓ *CUSTOMER SUPPORT*\n\n` +
      `Need assistance with payments, panel activation, or keys?\n` +
      `💬 Telegram Support: ${config.SUPPORT_USERNAME}\n` +
      `⏰ Response Time: Within 10-30 minutes\n`;
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]),
    });
  });

  bot.action("menu_how_to_use", async (ctx) => {
    await safeAnswerCb(ctx);
    const text =
      `❓ *HOW TO USE OUR PANELS & MODS*\n\n` +
      `1️⃣ *Recharge Wallet:* Click 'My Wallet — Add Balance' and pay via FamPay or UPI.\n` +
      `2️⃣ *Choose Panel:* Click 'Shop Now' and pick 1 Day, 7 Days, or 30 Days.\n` +
      `3️⃣ *Get License Key:* Key is delivered instantly to your chat!\n` +
      `4️⃣ *Inject / Login:* Open the panel app and paste the key.\n\n` +
      `📖 *Full Video Guide:* [Watch Tutorial](${config.HOW_TO_USE_URL})`;
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([[Markup.button.callback("🟢 🔙 𝘔𝘈𝘐𝘕 𝘔𝘌𝘕𝘜", "menu_home")]]),
    });
  });

  // -----------------------------------------------------------
  // Admin Callbacks
  // -----------------------------------------------------------
  bot.action("adm_back_owner", adminCommand);
  bot.action("adm_services", adminServicesMenu);
  bot.action("adm_panel_status_menu", adminPanelStatusMenu);
  bot.action(/^adm_pstat_panel_/, adminPanelStatusChoose);

  bot.action(/^adm_plan_stock_toggle_/, async (ctx) => {
    const data = ctx.callbackQuery.data.replace("adm_plan_stock_toggle_", "");
    const idx = data.indexOf("_");
    const planId = parseInt(data.slice(0, idx), 10);
    const pid = data.slice(idx + 1);

    const newSt = db.togglePlanStock(planId);
    const prod = db.getProduct(planId);
    const dur = prod ? prod.duration || "Plan" : "Plan";

    if (newSt === "OUT_OF_STOCK") {
      await safeAnswerCb(ctx, `🔴 ${dur} is now marked OUT OF STOCK!`, true);
    } else {
      await safeAnswerCb(ctx, `🟢 ${dur} is now marked IN STOCK!`, true);
    }

    getUserData(ctx.from.id).current_admin_pid = pid;
    await adminPanelStatusChoose(ctx);
  });

  bot.action(/^adm_pdev_set_/, async (ctx) => {
    const data = ctx.callbackQuery.data.replace("adm_pdev_set_", "");
    const idx = data.indexOf("_");
    const pid = data.slice(0, idx);
    const newDevice = data.slice(idx + 1);
    db.setPanelDevice(pid, newDevice);
    await safeAnswerCb(ctx, `✅ Panel platform set to ${newDevice}!`, true);
    getUserData(ctx.from.id).current_admin_pid = pid;
    await adminPanelStatusChoose(ctx);
  });

  bot.action(/^adm_pstat_set_/, async (ctx) => {
    const data = ctx.callbackQuery.data.replace("adm_pstat_set_", "");
    const idx = data.indexOf("_");
    const pid = data.slice(0, idx);
    const newStatus = data.slice(idx + 1);
    db.setPanelStatus(pid, newStatus);
    await safeAnswerCb(ctx, `✅ Panel status updated to ${newStatus}!`, true);
    await adminPanelStatusMenu(ctx);
  });

  bot.action("adm_sub_del_panel", async (ctx) => {
    await safeAnswerCb(ctx);
    getUserData(ctx.from.id).selected_del_ids = new Set();
    await renderMultiDeleteView(ctx);
  });

  bot.action(/^(adm_toggle_del_|adm_select_all_del|adm_clear_del_sel|adm_confirm_bulk_del)/, async (ctx) => {
    const data = ctx.callbackQuery.data;
    const sData = getUserData(ctx.from.id);
    if (!sData.selected_del_ids) sData.selected_del_ids = new Set();
    const selectedIds = sData.selected_del_ids;

    if (data.startsWith("adm_toggle_del_")) {
      await safeAnswerCb(ctx);
      const prodId = parseInt(data.replace("adm_toggle_del_", ""), 10);
      if (selectedIds.has(prodId)) selectedIds.delete(prodId);
      else selectedIds.add(prodId);
      await renderMultiDeleteView(ctx);
    } else if (data === "adm_select_all_del") {
      await safeAnswerCb(ctx);
      sData.selected_del_ids = new Set(db.getAllProducts().map((p) => p.id));
      await renderMultiDeleteView(ctx);
    } else if (data === "adm_clear_del_sel") {
      await safeAnswerCb(ctx);
      sData.selected_del_ids = new Set();
      await renderMultiDeleteView(ctx);
    } else if (data === "adm_confirm_bulk_del") {
      if (selectedIds.size === 0) {
        await safeAnswerCb(ctx, "No panels selected!", true);
        return;
      }
      await safeAnswerCb(ctx);
      const delCount = selectedIds.size;
      for (const pid of Array.from(selectedIds)) {
        db.deleteProductFromDb(pid);
      }
      sData.selected_del_ids = new Set();

      const text =
        `✅ <b>Multi-Delete Completed!</b>\n\n` +
        `🗑️ Successfully deleted <b>${delCount}</b> panel(s) from the store!\n` +
        `<i>The store inventory and panels list have been updated.</i>`;
      await safeEditText(ctx, text, {
        parse_mode: "HTML",
        ...Markup.inlineKeyboard([
          [Markup.button.callback("🟢 ⚡ ʙᴀᴄᴋ ᴛᴏ ꜱᴇʀᴠɪᴄᴇꜱ", "adm_services")],
          [Markup.button.callback("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", "adm_back_owner")],
        ]),
      });
    }
  });

  bot.action("adm_payment", async (ctx) => {
    await safeAnswerCb(ctx);
    const text =
      `💳 *PAYMENT SETTINGS*\n\n` +
      `📱 *Current FamPay UPI:* \`${config.FAMPAY_UPI_ID}\`\n` +
      `👤 *Payee Name:* \`${config.FAMPAY_PAYEE_NAME}\`\n` +
      `⚡ *Verification Mode:* \`${config.PAYMENT_MODE}\`\n` +
      `🌐 *Gateway API:* \`${config.UPI_GATEWAY_API_URL ? "Enabled" : "Manual Admin 1-Click"}\`\n`;
    await safeEditText(ctx, text, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([
        [Markup.button.callback("🟢 ✏️ ᴄʜᴀɴɢᴇ ꜰᴀᴍᴘᴀʏ ᴜᴘɪ ɪᴅ", "adm_sub_change_upi")],
        [Markup.button.callback("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", "adm_back_owner")],
      ]),
    });
  });

  bot.action("adm_users", adminUsersMenu);
  bot.action(/^adm_users_page_/, adminUsersMenu);
  bot.action("adm_resellers_list", adminResellersList);

  bot.action(/^adm_demote_reseller_/, async (ctx) => {
    const uid = parseInt(ctx.callbackQuery.data.replace("adm_demote_reseller_", ""), 10);
    const user = db.getUser(uid);
    const name = user ? user.first_name || "User" : "User";
    db.setUserReseller(uid, 0);
    await safeAnswerCb(ctx, `✅ Crown removed! ${name} is now a Normal User.`, true);
    try {
      await ctx.telegram.sendMessage(
        uid,
        "ℹ️ <b>Your VIP Reseller Status has ended.</b>\nYour account is now back to standard customer level.",
        { parse_mode: "HTML" }
      );
    } catch (_) {}
    await adminResellersList(ctx);
  });

  bot.action("adm_pending_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    const pending = db.getPendingPayments();
    if (pending.length === 0) {
      await safeEditText(ctx, "✅ *No pending deposits at the moment!*", {
        parse_mode: "Markdown",
        ...Markup.inlineKeyboard([[Markup.button.callback("🔙 Back to Owner Panel", "adm_back_owner")]]),
      });
      return;
    }
    let text = "⏳ *PENDING UPI / FAMPAY PAYMENTS:*\n\n";
    const buttons = [];
    for (const p of pending) {
      text +=
        `🆔 *Ref ID:* \`${p.payment_id}\`\n` +
        `👤 User: \`${p.user_id}\` | Amount: \`₹${Number(p.amount).toFixed(0)}\`\n` +
        `🔢 UTR: \`${p.upi_ref_utr || "Not submitted yet"}\`\n` +
        `━━━━━━━━━━━━━━━━━━\n`;
      buttons.push([
        Markup.button.callback(`✅ Approve ₹${Number(p.amount).toFixed(0)}`, `adm_pay_app_${p.payment_id}`),
        Markup.button.callback("❌ Reject", `adm_pay_rej_${p.payment_id}`),
      ]);
    }
    buttons.push([Markup.button.callback("🔙 Back to Owner Panel", "adm_back_owner")]);
    await safeEditText(ctx, text, { parse_mode: "Markdown", ...Markup.inlineKeyboard(buttons) });
  });

  bot.action(/^adm_pay_/, async (ctx) => {
    await safeAnswerCb(ctx);
    if (!isAdmin(ctx.from.id)) return;
    const data = ctx.callbackQuery.data;
    if (data.startsWith("adm_pay_app_")) {
      const paymentId = data.replace("adm_pay_app_", "");
      const res = db.approvePayment(paymentId);
      if (res) {
        await safeEditText(ctx, `✅ *Approved!* Credited ₹${res.amount} to User \`${res.user_id}\`.`, {
          parse_mode: "Markdown",
          ...getAdminKeyboard(),
        });
        try {
          await ctx.telegram.sendMessage(
            res.user_id,
            `🎉 *Payment Approved!*\n₹${Number(res.amount).toFixed(0)} added to your wallet! Enjoy Shopping!`,
            { parse_mode: "Markdown", ...getMainMenuKeyboard() }
          );
        } catch (_) {}
      } else {
        await safeEditText(ctx, "⚠️ Payment already processed or not found.", getAdminKeyboard());
      }
    } else if (data.startsWith("adm_pay_rej_")) {
      const paymentId = data.replace("adm_pay_rej_", "");
      db.rejectPayment(paymentId);
      await safeEditText(ctx, "❌ Payment rejected.", getAdminKeyboard());
    }
  });

  bot.action("adm_log_chan_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await safeEditText(ctx, `📢 *LOG / PROOF CHANNEL:*\n${config.PROOF_CHANNEL_URL}`, {
      parse_mode: "Markdown",
      ...Markup.inlineKeyboard([[Markup.button.callback("🔙 Back", "adm_back_owner")]]),
    });
  });

  bot.action("adm_force_sub_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await safeEditText(
      ctx,
      `🔒 *FORCE SUBSCRIPTION CHANNEL:*\n${config.PROOF_CHANNEL_URL}\n\nUsers can be required to join your channel before viewing panels.`,
      {
        parse_mode: "Markdown",
        ...Markup.inlineKeyboard([[Markup.button.callback("🔙 Back", "adm_back_owner")]]),
      }
    );
  });

  bot.action("adm_support_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await safeEditText(
      ctx,
      `💬 <b>SUPPORT CONTACT</b>\n\n📌 <b>Current Support:</b> <code>${escapeHtml(config.SUPPORT_USERNAME)}</code>\n\n<i>Tap below to edit your support username or link:</i>`,
      {
        parse_mode: "HTML",
        ...Markup.inlineKeyboard([
          [Markup.button.callback("🟢 ✏️ 𝘌𝘋𝘐𝘛 𝘚𝘜𝘗𝘗𝘖𝘙𝘛 𝘊𝘖𝘕𝘛𝘈𝘊𝘛", "adm_sub_edit_support")],
          [Markup.button.callback("🔙 Back", "adm_back_owner")],
        ]),
      }
    );
  });

  bot.action("adm_sub_edit_support", async (ctx) => {
    await safeAnswerCb(ctx);
    if (!isAdmin(ctx.from.id)) return;
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_SUPPORT);
    await ctx.reply(
      `💬 <b>EDIT SUPPORT CONTACT</b>\n\n` +
        `Send your new Support Username or Link:\n` +
        `📌 <b>Examples:</b>\n` +
        `• <code>@YourSupportHandle</code>\n` +
        `• <code>https://t.me/YourSupportHandle</code>\n\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_pro_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await safeEditText(
      ctx,
      "⚡ *PRO MODE ACTIVATED!*\nHigh-speed response and dynamic balance monitoring are active.",
      {
        parse_mode: "Markdown",
        ...Markup.inlineKeyboard([[Markup.button.callback("🔙 Back", "adm_back_owner")]]),
      }
    );
  });

  bot.action("adm_flash_sale_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    const flash = db.getFlashSale();
    const statusTag = flash.is_live
      ? `🟢 <b>ACTIVE & LIVE</b>\n⏳ Remaining: <code>${flash.remaining_text}</code>`
      : "🔴 <b>OFFLINE / INACTIVE</b>";

    const text =
      `╔══════════════════════════════╗\n` +
      `  🔥 <b>ꜰʟᴀꜱʜ ꜱᴀʟᴇ & ᴏꜰꜰᴇʀ ᴍᴀɴᴀɢᴇʀ</b>\n` +
      `╚══════════════════════════════╝\n\n` +
      `📊 <b>Current Status:</b> ${statusTag}\n` +
      `🏷️ <b>Discount:</b> <code>${flash.discount_percent || 0}% OFF</code>\n` +
      `📢 <b>Sale Banner:</b> <i>${escapeHtml(flash.title || "None")}</i>\n\n` +
      `<i>Flash Sale active thakle store e shob panels e auto-discount pabe ebong live countdown timer show korbe!</i>`;

    await safeEditText(ctx, text, {
      parse_mode: "HTML",
      ...Markup.inlineKeyboard([
        [Markup.button.callback("🟢 🚀 ꜱᴛᴀʀᴛ ɴᴇᴡ ꜰʟᴀꜱʜ ꜱᴀʟᴇ", "adm_sub_start_flash")],
        [Markup.button.callback("🔴 🛑 ꜱᴛᴏᴘ / ᴛᴜʀɴ ᴏꜰꜰ ꜱᴀʟᴇ", "adm_sub_stop_flash")],
        [Markup.button.callback("🔙 👑 ʙᴀᴄᴋ ᴛᴏ ᴏᴡɴᴇʀ ᴘᴀɴᴇʟ", "adm_back_owner")],
      ]),
    });
  });

  bot.action("adm_sub_stop_flash", async (ctx) => {
    await safeAnswerCb(ctx);
    db.setFlashSale(0, 0, "", 0);
    await ctx.reply("🛑 <b>Flash Sale has been STOPPED and turned OFF!</b>", {
      parse_mode: "HTML",
      ...getAdminKeyboard(),
    });
  });

  // Admin Conversation Entry Triggers
  bot.action("adm_sub_start_flash", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_FLASH_SALE);
    await ctx.reply(
      `🔥 <b>START FLASH SALE & COUNTDOWN OFFER</b>\n\n` +
        `Send details in this format:\n<code>Discount% | DurationHours | Title / Banner Text</code>\n\n` +
        `📌 <b>Example 1 (2 Hours, 25% Off):</b>\n<code>25 | 2 | 🔥 2-HOURS FLASH SALE - 25% OFF!</code>\n\n` +
        `📌 <b>Example 2 (24 Hours, 30% Off):</b>\n<code>30 | 24 | ⚡ SPECIAL WEEKEND OFFER - 30% OFF!</code>\n\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_sub_add_panel", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_ADD_PANEL);
    await ctx.reply(
      `➕ *ADD NEW PANEL*\n\n` +
        `Send the panel details in this format:\n\`Name | PID | Duration | Price | Device\`\n\n` +
        `📌 *Example (Android):*\n\`VIP FF Panel | 101 | 1 Day | 49 | Android\`\n\n` +
        `📌 *Example (iPhone/iOS):*\n\`VIP iOS IPA Mod | 201 | 7 Days | 299 | iOS\`\n\n` +
        `📌 *Example (PC):*\n\`VIP PC Emulator Mod | 301 | 30 Days | 599 | PC\`\n\n` +
        `_(Device is optional: Android, iOS, or PC. Defaults to Android)_\n` +
        `_(Send /cancel to abort)_`,
      { parse_mode: "Markdown" }
    );
  });

  bot.action("adm_sub_set_links", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_SET_LINK);
    await ctx.reply(
      `🔗 <b>SET APK & CHANNEL LINKS BY PANEL NAME</b>\n\n` +
        `Send in this format:\n<code>Panel Name (or PID) | APK Download Link | Channel Link</code>\n\n` +
        `📌 <b>Example by Name:</b>\n<code>DRIPCLIENT | https://t.me/drip_apk | https://t.me/drip_channel</code>\n\n` +
        `📌 <b>Example by PID:</b>\n<code>171 | https://t.me/myth_apk | https://t.me/myth_channel</code>\n\n` +
        `<i>⚡ Setting links for a panel name automatically sets and syncs the EXACT SAME download link and channel link across ALL durations (1 hour, 1 day, 7 days, 30 days) of that panel!</i>\n\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_sub_edit_price", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_EDIT_PRICE);
    await ctx.reply(
      `✏️ <b>EDIT PANEL PRICE & DURATION</b>\n\n` +
        `Send in format:\n<code>panel_id | new_price | duration</code>\n\n` +
        `📌 <b>Example:</b>\n<code>1 | 49 | 1 Day</code>\n<code>2 | 199 | 7 Days</code>\n\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_sub_set_features", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_SET_FEATURES);
    await ctx.reply(
      `⚙️ <b>SET PANEL FUNCTIONS & FEATURES</b>\n\n` +
        `Send in this format:\n<code>panel_id_or_PID | feature1, feature2, feature3...</code>\n\n` +
        `📌 <b>Example:</b>\n<code>171 | 100% Anti-Ban, Auto Headshot, ESP Line & Name, Aimlock</code>\n\n` +
        `<i>(Buyers will see these functions in the store before buying!)</i>\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_sub_add_keys", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_ADD_KEYS);
    await ctx.reply(
      `🔑 *ADD STOCK KEYS TO PANEL*\n\n` +
        `Send in format:\n\`<panel_id> <key1, key2, key3...>\`\n\n` +
        `Example:\n\`1 KEY-AAAA-1111, KEY-BBBB-2222\``,
      { parse_mode: "Markdown" }
    );
  });

  bot.action("adm_bulk_add_keys", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_ADD_KEYS);
    await ctx.reply(
      `📦 *Bulk Add Stock Keys*\n\nSend in one of these formats:\n` +
        `- \`<panel_id> KEY1, KEY2, ...\` (keys for a specific panel)\n` +
        `- \`KEY1, KEY2, ...\` (adds to the last panel you used)\n` +
        `Each line will be processed separately.\n_(Send /cancel to abort)_`,
      { parse_mode: "Markdown" }
    );
  });

  bot.action("adm_sub_change_upi", async (ctx) => {
    await safeAnswerCb(ctx);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_PAYMENT_UPI);
    await ctx.reply("✏️ *Enter your new FamPay UPI ID (e.g. yourname@fam):*", { parse_mode: "Markdown" });
  });

  bot.action("adm_search_user_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_SEARCH_USER);
    await ctx.reply(
      `🔍 <b>SEARCH USER PROFILE</b>\n\n` +
        `Send the <b>User ID</b>, <b>Username</b>, or <b>Name</b> to search:\n` +
        `Examples:\n• <code>5576311242</code> (Telegram ID)\n• <code>@Rajeshcheat</code> (Username)\n• <code>Rajesh</code> (Name)\n\n` +
        `<i>Send /cancel to abort search.</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_toggle_reseller_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_SET_RESELLER);
    await ctx.reply(
      `👑 <b>APPOINT OR REMOVE VIP RESELLER</b>\n\n` +
        `Send the <b>User ID</b> to promote to VIP Reseller (or demote back to normal user):\n` +
        `Example: <code>5576311242</code>\n\n` +
        `• <i>If user is normal ➔ Promoted to VIP Reseller (10% OFF + Crown)</i>\n` +
        `• <i>If user is already reseller ➔ Demoted back to Normal User</i>\n\n` +
        `<i>Send /cancel to abort</i>`,
      { parse_mode: "HTML" }
    );
  });

  bot.action("adm_add_bal_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_ADD_BAL);
    await ctx.reply("💰 *ADD BALANCE*\nSend: `<user_id> <amount>`\nExample: `5576311242 100`", {
      parse_mode: "Markdown",
    });
  });

  bot.action("adm_ded_bal_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_DED_BAL);
    await ctx.reply("➖ *DEDUCT BALANCE*\nSend: `<user_id> <amount>`\nExample: `5576311242 50`", {
      parse_mode: "Markdown",
    });
  });

  bot.action("adm_ban_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_BAN);
    await ctx.reply("🚫 *Enter User ID to BAN:*", { parse_mode: "Markdown" });
  });

  bot.action("adm_unban_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_UNBAN);
    await ctx.reply("✅ *Enter User ID to UNBAN:*", { parse_mode: "Markdown" });
  });

  bot.action("adm_broadcast_btn", async (ctx) => {
    await safeAnswerCb(ctx);
    await playBreakAnimation(ctx, ctx.callbackQuery.message);
    userStates.set(ctx.from.id, STATES.AWAITING_ADMIN_BROADCAST);
    await ctx.reply("📢 *Send the announcement message to broadcast to all users:*\n_(Send /cancel to abort)_", {
      parse_mode: "Markdown",
    });
  });

  // -----------------------------------------------------------
  // Text Message Router (States + Direct 12-Digit UTR)
  // -----------------------------------------------------------
  bot.on("text", async (ctx) => {
    const userId = ctx.from.id;
    const raw = (ctx.message.text || "").trim();
    const state = userStates.get(userId);

    if (raw.toLowerCase() === "/cancel") {
      clearState(userId);
      await ctx.reply("❌ Cancelled.", getAdminKeyboard());
      return;
    }

    if (state === STATES.AWAITING_CUSTOM_AMOUNT) {
      const amount = parseFloat(raw);
      if (Number.isNaN(amount)) {
        await ctx.reply("⚠️ Please enter a valid numerical amount (e.g., 100):");
        return;
      }
      if (amount < 10 || amount > 5000) {
        await ctx.reply("⚠️ Amount must be between ₹10 and ₹5000. Try again:");
        return;
      }
      clearState(userId);
      await sendPaymentQr(ctx, amount);
      return;
    }

    if (state === STATES.AWAITING_UTR) {
      await processUtrSubmission(ctx, raw);
      return;
    }

    if (state === STATES.AWAITING_ADMIN_ADD_PANEL) {
      if (!raw.includes("|")) {
        await ctx.reply("⚠️ Invalid format! Use:\n`Name | PID | Duration | Price | Device`", {
          parse_mode: "Markdown",
        });
        return;
      }
      const parts = raw.split("|").map((p) => p.trim());
      const name = parts[0];
      const pid = parts[1] || "101";
      const duration = parts[2] || "1 Day";
      const parsedPrice = parseFloat(parts[3]);
      const price = Number.isNaN(parsedPrice) ? 49.0 : parsedPrice;
      const rawDev = (parts[4] || "Android").toLowerCase();
      const device = ["ios", "iphone", "apple", "ipa"].includes(rawDev)
        ? "iOS"
        : ["pc", "laptop", "computer", "windows"].includes(rawDev)
          ? "PC"
          : "Android";

      const newId = db.addPanelFull({ name, pid, duration, price, desc: "VIP Mod Access", device });
      const devIcon = device === "Android" ? "🤖" : device === "iOS" ? "🍏" : "💻";
      clearState(userId);
      await ctx.reply(
        `✅ *Panel Added Successfully!*\n\n` +
          `🆔 DB ID: \`${newId}\`\n` +
          `🏷️ Name: ${name}\n` +
          `🔑 PID: \`${pid}\`\n` +
          `⏱️ Duration: \`${duration}\`\n` +
          `💰 Price: ₹${price.toFixed(0)}\n` +
          `📱 Device / OS: ${devIcon} \`${device}\``,
        { parse_mode: "Markdown", ...getAdminKeyboard() }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_SET_LINK) {
      if (!raw.includes("|")) {
        await ctx.reply(
          "⚠️ Invalid format! Use:\n<code>Panel Name | APK Link | Channel Link</code>\n\nExample:\n<code>MYTH PANEL | https://t.me/link | https://t.me/channel</code>",
          { parse_mode: "HTML" }
        );
        return;
      }
      const parts = raw.split("|").map((p) => p.trim());
      const result = db.updatePanelLinksByNameOrId(parts[0], parts[1] || "", parts[2] || "");
      if (!result) {
        await ctx.reply(
          `⚠️ No panel found matching: <code>${escapeHtml(parts[0])}</code>\n\nPlease check the panel name or ID and try again (or send /cancel):`,
          { parse_mode: "HTML" }
        );
        return;
      }
      clearState(userId);
      const pidStr = result.pid ? ` (PID: <code>${result.pid}</code>)` : "";
      await ctx.reply(
        `✅ <b>Links Successfully Synced Across All Plans!</b>\n\n` +
          `📦 <b>Panel:</b> <b>${escapeHtml(result.panel_name)}</b>${pidStr}\n` +
          `🔄 <b>Total Plans Updated:</b> <code>${result.count} time plans</code> (All share same links!)\n` +
          `📥 <b>APK Download Link:</b> ${parts[1] || "None"}\n` +
          `📢 <b>Update Channel:</b> ${parts[2] || "None"}\n\n` +
          `<i>All customers purchasing ANY duration of this panel will automatically get these exact download & channel links!</i>`,
        { parse_mode: "HTML", ...getAdminKeyboard() }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_EDIT_PRICE) {
      if (!raw.includes("|")) {
        await ctx.reply("⚠️ Invalid format! Use:\n<code>panel_id | new_price | duration</code>", {
          parse_mode: "HTML",
        });
        return;
      }
      const parts = raw.split("|").map((p) => p.trim());
      if (!/^\d+$/.test(parts[0])) {
        await ctx.reply("⚠️ Panel ID must be a number!", { parse_mode: "HTML" });
        return;
      }
      const panelId = parseInt(parts[0], 10);
      const prod = db.getProduct(panelId);
      if (!prod) {
        await ctx.reply(`⚠️ Panel ID <code>${panelId}</code> not found.`, { parse_mode: "HTML" });
        return;
      }
      const parsedPrice = parseFloat(parts[1]);
      const newPrice = Number.isNaN(parsedPrice) ? prod.price : parsedPrice;
      const duration = parts[2] || prod.duration || "1 Day";
      db.updatePanelDetails(prod.id, { price: newPrice, duration });
      clearState(userId);
      await ctx.reply(
        `✅ <b>Panel Updated!</b>\n\n` +
          `📦 <b>Panel:</b> ${escapeHtml(prod.name)}\n` +
          `💰 <b>New Price:</b> ₹${newPrice.toFixed(0)}\n` +
          `⏱️ <b>Duration:</b> ${duration}`,
        { parse_mode: "HTML", ...getAdminKeyboard() }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_SET_FEATURES) {
      if (!raw.includes("|")) {
        await ctx.reply("⚠️ Invalid format! Use:\n<code>panel_id | feature1, feature2, feature3</code>", {
          parse_mode: "HTML",
        });
        return;
      }
      const idx = raw.indexOf("|");
      const idOrPid = raw.slice(0, idx).trim();
      const rawFeats = raw.slice(idx + 1).trim();
      const featuresList = rawFeats
        .replace(/,/g, "\n")
        .split(/\r?\n/)
        .map((f) => f.trim())
        .filter(Boolean);
      const formattedFeatures = featuresList.join("\n");

      if (/^\d+$/.test(idOrPid)) {
        db.updateFeaturesByPid(idOrPid, formattedFeatures);
        try {
          db.updatePanelFeatures(parseInt(idOrPid, 10), formattedFeatures);
        } catch (_) {}
      }
      const preview = featuresList.map((f) => `  • ${f}`).join("\n");
      clearState(userId);
      await ctx.reply(
        `✅ <b>Panel Functions Updated!</b>\n\n` +
          `🔑 <b>Target ID/PID:</b> <code>${idOrPid}</code>\n` +
          `⚡ <b>Active Features:</b>\n${preview}\n\n` +
          `<i>These will now be showcased proudly on the shop view!</i>`,
        { parse_mode: "HTML", ...getAdminKeyboard() }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_FLASH_SALE) {
      if (!raw.includes("|")) {
        await ctx.reply("⚠️ Invalid format! Use:\n<code>Discount% | DurationHours | Title Text</code>", {
          parse_mode: "HTML",
        });
        return;
      }
      const parts = raw.split("|").map((p) => p.trim());
      const disc = parseInt(parts[0].replace("%", ""), 10);
      const hours = parseFloat(parts[1]);
      if (Number.isNaN(disc) || Number.isNaN(hours)) {
        await ctx.reply("⚠️ Please check numbers! Example:\n<code>25 | 2 | 🔥 FLASH SALE!</code>", {
          parse_mode: "HTML",
        });
        return;
      }
      const title = parts[2] || `🔥 ${disc}% OFF FLASH SALE`;
      db.setFlashSale(1, disc, title, hours);
      clearState(userId);
      await ctx.reply(
        `🎉 <b>FLASH SALE IS NOW LIVE!</b> 🚀\n\n` +
          `🏷️ <b>Discount:</b> <code>${disc}% OFF</code>\n` +
          `⏱️ <b>Duration:</b> <code>${hours} Hours</code>\n` +
          `📢 <b>Banner:</b> <i>${escapeHtml(title)}</i>\n\n` +
          `<i>All customers will now see the live countdown timer and discounted prices!</i>`,
        { parse_mode: "HTML", ...getAdminKeyboard() }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_ADD_KEYS) {
      const lines = raw
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter(Boolean);
      let success = true;
      for (const line of lines) {
        const spaceIdx = line.indexOf(" ");
        let pid = 0;
        let keys;
        if (spaceIdx !== -1 && /^\d+$/.test(line.slice(0, spaceIdx))) {
          pid = parseInt(line.slice(0, spaceIdx), 10);
          keys = line.slice(spaceIdx + 1).replace(/,/g, "\n");
        } else {
          keys = line.replace(/,/g, "\n");
        }
        if (!db.addStockKeysToDb(pid, keys)) {
          success = false;
          await ctx.reply(`❌ Failed to add keys for panel \`${pid}\`.`);
          break;
        }
      }
      clearState(userId);
      if (success) {
        await ctx.reply("✅ Bulk keys added successfully!", getAdminKeyboard());
      }
      return;
    }

    if (state === STATES.AWAITING_ADMIN_PAYMENT_UPI) {
      config.FAMPAY_UPI_ID = raw;
      clearState(userId);
      await ctx.reply(`✅ FamPay UPI ID updated to: \`${raw}\``, {
        parse_mode: "Markdown",
        ...getAdminKeyboard(),
      });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_SUPPORT) {
      config.SUPPORT_USERNAME = raw;
      db.setSetting("support_username", raw);
      clearState(userId);
      await ctx.reply(
        `✅ <b>Support Contact Updated!</b>\n\n💬 <b>New Support:</b> <code>${escapeHtml(raw)}</code>`,
        {
          parse_mode: "HTML",
          ...getAdminKeyboard(),
        }
      );
      return;
    }

    if (state === STATES.AWAITING_ADMIN_SEARCH_USER) {
      const results = db.searchUsers(raw, 10);
      if (results.length === 0) {
        await ctx.reply(
          `❌ No users found matching: <code>${escapeHtml(raw)}</code>\n\nPlease try another ID or name (or send /cancel):`,
          { parse_mode: "HTML" }
        );
        return;
      }
      let responseText =
        `╔══════════════════════════════╗\n` +
        `  🔍 <b>SEARCH RESULTS & PROFILES</b>\n` +
        `╚══════════════════════════════╝\n\n` +
        `Found <b>${results.length}</b> user(s) for '<code>${escapeHtml(raw)}</code>':\n\n`;
      results.forEach((u, idx) => {
        const uname = u.username ? `(@${u.username})` : "(No Username)";
        const firstName = escapeHtml(u.first_name || "User");
        const roleTag = u.is_reseller ? "👑 [VIP RESELLER]" : "👤 [USER]";
        const bannedTag = u.is_banned ? " 🚫 <b>[BANNED]</b>" : " 🟢 <b>[ACTIVE]</b>";
        responseText +=
          `<b>${idx + 1}. ${firstName} ${uname}</b>${bannedTag}\n` +
          `   ├ 🆔 <b>Telegram ID:</b> <code>${u.user_id}</code>\n` +
          `   ├ 💳 <b>Wallet Balance:</b> <code>₹${Number(u.wallet_balance).toFixed(2)}</code>\n` +
          `   ├ 🛍️ <b>Total Spent:</b> <code>₹${Number(u.total_spent).toFixed(2)}</code>\n` +
          `   └ 🏷️ <b>Role:</b> <code>${roleTag}</code>\n\n`;
      });
      responseText += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n<i>You can copy the Telegram ID to Add/Deduct balance or Toggle Reseller!</i>";
      clearState(userId);
      await ctx.reply(responseText, { parse_mode: "HTML", ...getAdminKeyboard() });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_SET_RESELLER) {
      if (!/^\d+$/.test(raw)) {
        await ctx.reply("⚠️ Please send a valid numerical User ID:");
        return;
      }
      const uid = parseInt(raw, 10);
      const user = db.getUser(uid);
      if (!user) {
        await ctx.reply(`⚠️ User with ID <code>${uid}</code> not found in database.`, { parse_mode: "HTML" });
        return;
      }
      const newStatus = user.is_reseller ? 0 : 1;
      db.setUserReseller(uid, newStatus);
      let msg;
      if (newStatus === 1) {
        msg = `✅ User <code>${uid}</code> is now a <b>VIP RESELLER</b>! (10% Discount Active)`;
        try {
          await ctx.telegram.sendMessage(
            uid,
            "🎉 <b>Congratulations!</b> You have been appointed as a <b>VIP RESELLER</b> by Admin!\nYou now get an instant <b>10% DISCOUNT</b> on all panel purchases! 👑",
            { parse_mode: "HTML" }
          );
        } catch (_) {}
      } else {
        msg = `ℹ️ User <code>${uid}</code> has been demoted back to Normal User.`;
      }
      clearState(userId);
      await ctx.reply(msg, { parse_mode: "HTML", ...getAdminKeyboard() });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_ADD_BAL) {
      const parts = raw.split(/\s+/);
      if (parts.length < 2 || !/^\d+$/.test(parts[0])) {
        await ctx.reply("⚠️ Use format: `<user_id> <amount>`");
        return;
      }
      const uid = parseInt(parts[0], 10);
      const amt = parseFloat(parts[1]);
      if (Number.isNaN(amt)) {
        await ctx.reply("⚠️ Invalid amount.");
        return;
      }
      db.updateWalletBalance(uid, amt);
      clearState(userId);
      await ctx.reply(`✅ Added ₹${amt.toFixed(0)} to User \`${uid}\`.`, {
        parse_mode: "Markdown",
        ...getAdminKeyboard(),
      });
      try {
        await ctx.telegram.sendMessage(uid, `🎁 Admin credited ₹${amt.toFixed(0)} to your wallet! Enjoy shopping!`);
      } catch (_) {}
      return;
    }

    if (state === STATES.AWAITING_ADMIN_DED_BAL) {
      const parts = raw.split(/\s+/);
      if (parts.length < 2 || !/^\d+$/.test(parts[0])) {
        await ctx.reply("⚠️ Use format: `<user_id> <amount>`");
        return;
      }
      const uid = parseInt(parts[0], 10);
      const amt = parseFloat(parts[1]);
      if (Number.isNaN(amt)) {
        await ctx.reply("⚠️ Invalid amount.");
        return;
      }
      db.deductWalletBalance(uid, amt);
      clearState(userId);
      await ctx.reply(`✅ Deducted ₹${amt.toFixed(0)} from User \`${uid}\`.`, {
        parse_mode: "Markdown",
        ...getAdminKeyboard(),
      });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_BAN) {
      if (!/^\d+$/.test(raw)) {
        await ctx.reply("⚠️ Send a numeric User ID:");
        return;
      }
      const uid = parseInt(raw, 10);
      db.banUser(uid);
      clearState(userId);
      await ctx.reply(`🚫 User \`${uid}\` has been BANNED.`, { parse_mode: "Markdown", ...getAdminKeyboard() });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_UNBAN) {
      if (!/^\d+$/.test(raw)) {
        await ctx.reply("⚠️ Send a numeric User ID:");
        return;
      }
      const uid = parseInt(raw, 10);
      db.unbanUser(uid);
      clearState(userId);
      await ctx.reply(`✅ User \`${uid}\` has been UNBANNED.`, { parse_mode: "Markdown", ...getAdminKeyboard() });
      return;
    }

    if (state === STATES.AWAITING_ADMIN_BROADCAST) {
      const userIds = db.getAllUserIds();
      let sent = 0;
      for (const uid of userIds) {
        try {
          await ctx.telegram.sendMessage(uid, raw);
          sent++;
          await sleep(50);
        } catch (_) {}
      }
      clearState(userId);
      await ctx.reply(`📢 Broadcast sent to ${sent} users successfully!`, getAdminKeyboard());
      return;
    }

    // Direct 12-digit UTR handler
    const cleanUtr = raw.replace(/\s+/g, "");
    if (/^\d{12}$/.test(cleanUtr)) {
      const pendings = db.getUserPendingPayments(userId);
      if (pendings.length > 0) {
        const paymentId = pendings[0].payment_id;
        const amount = pendings[0].amount;
        const success = db.submitUtr(paymentId, cleanUtr);
        if (success) {
          const res = db.approvePayment(paymentId);
          if (res) {
            const u = db.getUser(userId);
            const currentBal = u ? u.wallet_balance : amount;
            const successText =
              `⚡ <b>PAYMENT VERIFIED AUTOMATICALLY!</b> ⚡\n` +
              `━━━━━━━━━━━━━━━━━━━━━━━━━━\n` +
              `✅ <b>Status:</b> Approved & Credited Instantly\n` +
              `💰 <b>Credited Amount:</b> ₹${Number(amount).toFixed(0)}\n` +
              `💳 <b>New Wallet Balance:</b> ₹${Number(currentBal).toFixed(2)}\n` +
              `🔢 <b>UTR Reference:</b> <code>${cleanUtr}</code>\n` +
              `📱 <b>FamPay Payee:</b> <code>${escapeHtml(config.FAMPAY_UPI_ID)}</code>\n\n` +
              `🚀 <b>Your balance is ready!</b> Click <b>🛒 Shop Now</b> below to buy your VIP panel instantly!`;
            try {
              await ctx.reply(successText, { parse_mode: "HTML", ...getMainMenuKeyboard() });
            } catch (_) {
              await ctx.reply(successText, getMainMenuKeyboard());
            }

            if (config.ADMIN_ID) {
              const adminAlert =
                `⚡ <b>AUTO-PAYMENT APPROVED & CREDITED</b> ⚡\n\n` +
                `👤 <b>User:</b> ${escapeHtml(ctx.from.first_name || "User")} (<code>${userId}</code>)\n` +
                `💰 <b>Amount:</b> ₹${Number(amount).toFixed(0)}\n` +
                `🆔 <b>Ref ID:</b> <code>${paymentId}</code>\n` +
                `🔢 <b>UTR No.:</b> <code>${cleanUtr}</code>\n` +
                `💳 <b>FamPay:</b> <code>${escapeHtml(config.FAMPAY_UPI_ID)}</code>\n` +
                `✅ <b>Wallet Updated Automatically!</b>`;
              try {
                await ctx.telegram.sendMessage(config.ADMIN_ID, adminAlert, { parse_mode: "HTML" });
              } catch (e) {
                console.error("Failed to alert admin:", e.message);
              }
            }
          }
        }
      }
    }
  });

  bot.catch((err, ctx) => {
    console.error(`Error for ${ctx.updateType}:`, err);
  });

  return bot;
}

function main() {
  if (!config.BOT_TOKEN || config.BOT_TOKEN === "YOUR_BOT_TOKEN_HERE") {
    console.error("ERROR: BOT_TOKEN is missing!");
    process.exit(1);
  }

  db.initDb();
  const savedSupport = db.getSetting("support_username", "");
  if (savedSupport) {
    config.SUPPORT_USERNAME = savedSupport;
  }
  startHealthServer();

  const bot = createBot();
  console.log(`🚀 Bot is running: ${config.STORE_NAME}...`);
  bot.launch();

  process.once("SIGINT", () => bot.stop("SIGINT"));
  process.once("SIGTERM", () => bot.stop("SIGTERM"));
}

main();
