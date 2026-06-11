import logging
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters, ConversationHandler
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

(VERIFY_NICK,
 FREE_PROS, FREE_COUNTRY,
 PARTNER_LINK,
 TRANSFER_TEXT,
 CHANGE_FIELD, CHANGE_VALUE, TRANSFER_TO) = range(8)

DB_FILE = "db.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"users": {}, "partners": [], "free_agents": [], "admin_id": None}

def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def get_user(db, user_id):
    return db["users"].get(str(user_id))

def is_verified(db, user_id):
    return str(user_id) in db["users"]

def require_verify():
    return "⚠️ Вы не зарегистрированы!\n\nИспользуйте /verify чтобы зарегистрироваться и получить доступ ко всем командам."

ADMIN_IDS = [8214590613]  # Вставь свой Telegram ID сюда

def is_admin(user_id):
    return user_id in ADMIN_IDS

async def notify_admins(bot, text):
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, parse_mode="HTML")
        except Exception:
            pass

# ── /start ──────────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "👋 Здравствуйте, уважаемый!\n\n"
        "🏟 Добро пожаловать в <b>Transfer Market</b>\n"
        "по игре <b>RF Fan Leagues & RFL</b>!\n\n"
        "Здесь вы можете найти клуб, объявить о себе\n"
        "или заключить партнёрство с лигой.\n\n"
        "🔗 <b>Наш трансфермаркет:</b> t.me/rfltgtm\n\n"
        "📋 <b>Команды бота:</b>\n"
        "🔐 /verify — Регистрация\n"
        "🆓 /freeagent — Объявить себя свободным агентом\n"
        "🤝 /partnership — Запрос на партнёрство\n"
        "🔄 /transfer — Запрос на трансфер\n"
        "📋 /list — Список партнёров\n"
        "💰 /addbuy — Реклама проектов\n"
        "👤 /profile — Мой профиль\n\n"
        "Начните с команды /verify ✅"
    )
    await update.message.reply_text(text, parse_mode="HTML")

# ── /verify ──────────────────────────────────────────────────────────
async def verify_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if is_verified(db, update.effective_user.id):
        await update.message.reply_text("✅ Вы уже зарегистрированы! Используйте /profile для просмотра профиля.")
        return ConversationHandler.END
    await update.message.reply_text(
        "🔐 <b>Регистрация</b>\n\nНапишите ваш игровой ник для верификации:",
        parse_mode="HTML"
    )
    return VERIFY_NICK

async def verify_nick(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    nick = update.message.text.strip()
    user = update.effective_user
    db["users"][str(user.id)] = {
        "nick": nick,
        "username": f"@{user.username}" if user.username else "—",
        "country": "—",
        "clubs": "—",
        "value": "—"
    }
    save_db(db)
    await update.message.reply_text(
        f"✅ <b>Верификация пройдена!</b>\n\n👤 Ник: <b>{nick}</b>\n\nТеперь вам доступны все команды бота. Удачи! 🚀",
        parse_mode="HTML"
    )
    await notify_admins(ctx.bot,
        "🔐 <b>Новый игрок зарегистрирован!</b>\n\n"
        f"👤 <b>Ник:</b> {nick}\n"
        f"🔗 <b>Юзернейм:</b> @{user.username if user.username else '—'}\n"
        f"🆔 User ID: <code>{user.id}</code>"
    )
    return ConversationHandler.END

# ── /freeagent ────────────────────────────────────────────────────────
async def freeagent_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if not is_verified(db, update.effective_user.id):
        await update.message.reply_text(require_verify())
        return ConversationHandler.END
    await update.message.reply_text(
        "🆓 <b>Свободный агент</b>\n\nЗаполните анкету — она будет видна всем.\n\n✏️ Напишите ваши <b>сильные стороны / плюсы</b> как игрока:",
        parse_mode="HTML"
    )
    return FREE_PROS

async def freeagent_pros(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["fa_pros"] = update.message.text.strip()
    await update.message.reply_text("🌍 Напишите вашу <b>страну</b>:", parse_mode="HTML")
    return FREE_COUNTRY

async def freeagent_country(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    u = get_user(db, user.id)
    country = update.message.text.strip()
    card = {
        "user_id": user.id,
        "nick": u["nick"],
        "username": u["username"],
        "pros": ctx.user_data["fa_pros"],
        "country": country
    }
    db["free_agents"].append(card)
    save_db(db)

    text = (
        "✅ <b>Анкета свободного агента опубликована!</b>\n\n"
        "━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🌍 <b>Страна:</b> {country}\n"
        f"⚡ <b>Плюсы:</b> {ctx.user_data['fa_pros']}\n"
        "━━━━━━━━━━━━━━━━━"
    )
    await update.message.reply_text(text, parse_mode="HTML")
    await notify_admins(ctx.bot,
        "🆓 <b>Новый свободный агент!</b>\n\n"
        "━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🌍 <b>Страна:</b> {country}\n"
        f"⚡ <b>Плюсы:</b> {ctx.user_data['fa_pros']}\n"
        f"🆔 User ID: <code>{user.id}</code>\n"
        "━━━━━━━━━━━━━━━━━"
    )
    return ConversationHandler.END

# ── /partnership ──────────────────────────────────────────────────────
async def partnership_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if not is_verified(db, update.effective_user.id):
        await update.message.reply_text(require_verify())
        return ConversationHandler.END
    await update.message.reply_text(
        "🤝 <b>Запрос на партнёрство</b>\n\nОтправьте ссылку на вашу лигу (канал/группа):",
        parse_mode="HTML"
    )
    return PARTNER_LINK

async def partnership_link(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    u = get_user(db, user.id)
    link = update.message.text.strip()
    await update.message.reply_text(
        "📨 <b>Запрос отправлен!</b>\n\nАдминистратор рассмотрит вашу заявку в ближайшее время. Ожидайте ответа ✅",
        parse_mode="HTML"
    )
    await notify_admins(ctx.bot,
        "📩 <b>Новый запрос на партнёрство!</b>\n\n"
        f"👤 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🏟 <b>Ссылка на лигу:</b> {link}\n"
        f"🆔 User ID: <code>{user.id}</code>"
    )
    return ConversationHandler.END

# ── /transfer ─────────────────────────────────────────────────────────
async def transfer_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if not is_verified(db, update.effective_user.id):
        await update.message.reply_text(require_verify())
        return ConversationHandler.END
    await update.message.reply_text(
        "🔄 <b>Запрос на трансфер</b>\n\nИз какого клуба уходите?",
        parse_mode="HTML"
    )
    return TRANSFER_TEXT

async def transfer_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["transfer_from"] = update.message.text.strip()
    await update.message.reply_text(
        "➡️ В какой клуб переходите?",
        parse_mode="HTML"
    )
    return TRANSFER_TO
async def transfer_to(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    u = get_user(db, user.id)
    to_club = update.message.text.strip()
    from_club = ctx.user_data["transfer_from"]

    await update.message.reply_text(
        "✅ <b>Запрос на трансфер отправлен!</b>\n\n"
        f"🏟 Из: <b>{from_club}</b>\n"
        f"➡️ В: <b>{to_club}</b>\n\n"
        "Администрация рассмотрит заявку. Ожидайте 🔄",
        parse_mode="HTML"
    )
    await notify_admins(ctx.bot,
        "🔄 <b>Новый запрос на трансфер!</b>\n\n"
        f"👤 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🏟 <b>Откуда:</b> {from_club}\n"
        f"➡️ <b>Куда:</b> {to_club}\n"
        f"🆔 User ID: <code>{user.id}</code>"
    )
    return ConversationHandler.END

async def transfer_to(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    u = get_user(db, user.id)
    to_club = update.message.text.strip()
    from_club = ctx.user_data["transfer_from"]

    await update.message.reply_text(
        "✅ <b>Запрос на трансфер отправлен!</b>\n\n"
        f"🏟 Из: <b>{from_club}</b>\n"
        f"➡️ В: <b>{to_club}</b>\n\n"
        "Администрация рассмотрит заявку. Ожидайте 🔄",
        parse_mode="HTML"
    )
    await notify_admins(ctx.bot,
        "🔄 <b>Новый запрос на трансфер!</b>\n\n"
        f"👤 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🏟 <b>Откуда:</b> {from_club}\n"
        f"➡️ <b>Куда:</b> {to_club}\n"
        f"🆔 User ID: <code>{user.id}</code>"
    )
    return ConversationHandler.END# ── /list ─────────────────────────────────────────────────────────────
async def partner_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if not db["partners"]:
        await update.message.reply_text(
            "📋 <b>Список партнёров</b>\n\nПока партнёров нет. Станьте первым! /partnership",
            parse_mode="HTML"
        )
        return
    lines = ["🏆 <b>Наши партнёры</b>\n━━━━━━━━━━━━━━━━━\n"]
    for i, p in enumerate(db["partners"], 1):
        lines.append(f"{i}. 🏟 <b>{p['name']}</b> — {p['link']}")
    lines.append("\n━━━━━━━━━━━━━━━━━")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")

# ── /addbuy ───────────────────────────────────────────────────────────
async def addbuy(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "💰 <b>Реклама в Transfer Market</b>\n"
        "━━━━━━━━━━━━━━━━━\n\n"
        "📢 <b>Тариф «Стандарт»</b>\n"
        "└ 5 руб / 15 ⭐ Telegram Stars\n"
        "└ Обычное рекламное сообщение\n\n"
        "📌 <b>Тариф «Премиум»</b>\n"
        "└ 20 руб / 25–50 ⭐ Telegram Stars\n"
        "└ Реклама с закрепом в канале\n\n"
        "━━━━━━━━━━━━━━━━━\n"
        "✅ Принимаем заявки от:\n"
        "⚽ Футбольных лиг\n"
        "🏟 Клубов и команд\n\n"
        "📩 Для размещения — обратитесь к администратору"
    )
    await update.message.reply_text(text, parse_mode="HTML")

# ── /profile ──────────────────────────────────────────────────────────
def build_profile_text(u):
    return (
        "👤 <b>ПРОФИЛЬ ИГРОКА</b>\n"
        "━━━━━━━━━━━━━━━━━\n\n"
        f"🎮 <b>Ник:</b> {u['nick']}\n"
        f"🔗 <b>Юзернейм:</b> {u['username']}\n"
        f"🌍 <b>Страна:</b> {u['country']}\n"
        f"🏟 <b>Клубы:</b> {u['clubs']}\n"
        f"💎 <b>Стоимость:</b> {u['value']}\n\n"
        "━━━━━━━━━━━━━━━━━"
    )

async def profile(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    if ctx.args and is_admin(user.id):
        target_username = ctx.args[0].lstrip("@").lower()
        found = None
        for uid, u in db["users"].items():
            if u["username"].lstrip("@").lower() == target_username:
                found = u
                break
        if not found:
            await update.message.reply_text("❌ Игрок не найден.")
            return
        await update.message.reply_text(build_profile_text(found), parse_mode="HTML")
        return
    if not is_verified(db, user.id):
        await update.message.reply_text(require_verify())
        return
    u = get_user(db, user.id)
    keyboard = [[InlineKeyboardButton("✏️ Изменить данные", callback_data="changeinfo")]]
    await update.message.reply_text(
        build_profile_text(u),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ── /changeinfo ───────────────────────────────────────────────────────
async def changeinfo_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    if not is_verified(db, update.effective_user.id):
        await update.message.reply_text(require_verify())
        return ConversationHandler.END
    keyboard = [
        [InlineKeyboardButton("🌍 Страна", callback_data="change_country")],
        [InlineKeyboardButton("🏟 Клубы", callback_data="change_clubs")],
        [InlineKeyboardButton("💎 Стоимость", callback_data="change_value")],
    ]
    await update.message.reply_text(
        "✏️ <b>Что хотите изменить?</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return CHANGE_FIELD

async def changeinfo_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    db = load_db()
    if not is_verified(db, query.from_user.id):
        await quer
async def changeinfo_value(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = load_db()
    user = update.effective_user
    field = ctx.user_data.get("change_field")
    value = update.message.text.strip()
    u = get_user(db, user.id)
    if field and is_verified(db, user.id):
        db["users"][str(user.id)][field] = value
        save_db(db)
        labels = {"country": "Страна", "clubs": "Клубы", "value": "Стоимость"}
        await update.message.reply_text(
            f"✅ <b>{labels.get(field, field)}</b> успешно обновлено!\n\nИспользуйте /profile для просмотра.",
            parse_mode="HTML"
        )
        await notify_admins(ctx.bot,
            f"✏️ <b>Игрок обновил профиль!</b>\n\n"
            f"👤 <b>Ник:</b> {u['nick']}\n"
            f"🔗 <b>Юзернейм:</b> {u['username']}\n"
            f"📝 <b>Изменено:</b> {labels.get(field, field)} → <b>{value}</b>\n"
            f"🆔 User ID: <code>{user.id}</code>"
        )
    return ConversationHandler.END
def main():
    TOKEN = "8874480846:AAF1xbbjU76YaNuq0YZ--KlMiLhV-mlHPSw"  # сюда вставь токен от BotFather
    app = Application.builder().token(TOKEN).build()

    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("verify", verify_start)],
        states={VERIFY_NICK: [MessageHandler(filters.TEXT & ~filters.COMMAND, verify_nick)]},
        fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("freeagent", freeagent_start)],
        states={
            FREE_PROS: [MessageHandler(filters.TEXT & ~filters.COMMAND, freeagent_pros)],
            FREE_COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, freeagent_country)],
        },
        fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("partnership", partnership_start)],
        states={PARTNER_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, partnership_link)]},
        fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
    entry_points=[CommandHandler("transfer", transfer_start)],
    states={
        TRANSFER_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, transfer_text)],
        TRANSFER_TO: [MessageHandler(filters.TEXT & ~filters.COMMAND, transfer_to)],
    },
    fallbacks=[]
))
    app.add_handler(ConversationHandler(
        entry_points=[
            CommandHandler("changeinfo", changeinfo_cmd),
            CallbackQueryHandler(changeinfo_button, pattern="^changeinfo$")
        ],
        states={
            CHANGE_FIELD: [CallbackQueryHandler(changeinfo_button, pattern="^change_")],
            CHANGE_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, changeinfo_value)],
        },
        fallbacks=[]
    ))

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("list", partner_list))
    app.add_handler(CommandHandler("addbuy", addbuy))
    app.add_handler(CommandHandler("profile", profile))

    logger.info("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()