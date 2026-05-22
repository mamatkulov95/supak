import logging
from datetime import datetime, date, timedelta
from telegram import (
    Update, ReplyKeyboardMarkup, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ConversationHandler, filters,
    ContextTypes
)
from database import (
    init_db, add_worker, get_all_workers, get_worker,
    update_worker, deactivate_worker, delete_worker,
    save_daily_record, delete_daily_record,
    get_records_by_date, get_records_by_period, get_dates_in_period
)
from reports_gen import generate_report1, generate_report2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===== CONFIG =====
ADMIN_ID = 249969720
BOT_TOKEN = "8769655428:AAG_Ubpz1k3o2J2gqrK0DG73tzYlQgs4Me4"

# ===== STATES =====
# Worker management
(WM_MENU, WM_ADD_NAME, WM_ADD_POS,
 WM_EDIT_SELECT, WM_EDIT_ACTION, WM_EDIT_NAME, WM_EDIT_POS) = range(7)

# Daily report
(DR_DATE, DR_SELECT_WORKERS, DR_WAGES) = range(10, 13)

# Reports
(REP_START, REP_END) = range(20, 22)

# ===== KEYBOARDS =====
def main_menu_kb():
    return ReplyKeyboardMarkup([
        ["📋 Kunlik hisobot kiritish"],
        ["👷 Xodimlarni boshqarish"],
        ["📊 Hisobotlar"],
    ], resize_keyboard=True)

def cancel_kb():
    return ReplyKeyboardMarkup([["❌ Bekor qilish"]], resize_keyboard=True)

def back_kb():
    return ReplyKeyboardMarkup([["🔙 Orqaga"]], resize_keyboard=True)

def is_admin(update: Update) -> bool:
    return update.effective_user.id == ADMIN_ID

def is_cancel(text: str) -> bool:
    return text in ["❌ Bekor qilish", "/cancel"]

def is_back(text: str) -> bool:
    return text in ["🔙 Orqaga"]

# ===== START =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizga ruxsat yo'q.")
        return
    context.user_data.clear()
    await update.message.reply_text(
        "👋 *Xush kelibsiz, Panjangnim!*\n\nQuyidagi menyulardan birini tanlang:",
        parse_mode="Markdown",
        reply_markup=main_menu_kb()
    )

async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Bosh menyuga qaytildi.", reply_markup=main_menu_kb())
    return ConversationHandler.END

# ===========================
# KUNLIK HISOBOT
# ===========================
async def dr_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    today = date.today().strftime("%d.%m.%Y")
    await update.message.reply_text(
        f"📅 *Ish sanasini kiriting:*\n\nFormat: `KK.OO.YYYY`\nMasalan: `{today}`",
        parse_mode="Markdown",
        reply_markup=cancel_kb()
    )
    return DR_DATE

async def dr_get_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    try:
        d = datetime.strptime(text, "%d.%m.%Y")
        context.user_data["work_date"] = d.strftime("%Y-%m-%d")
        context.user_data["work_date_display"] = text
    except:
        await update.message.reply_text("❗ Format noto'g'ri. Qaytadan kiriting (KK.OO.YYYY):")
        return DR_DATE

    workers = get_all_workers()
    if not workers:
        await update.message.reply_text("⚠️ Hali xodim qo'shilmagan.", reply_markup=main_menu_kb())
        return ConversationHandler.END

    context.user_data["workers"] = workers
    context.user_data["selected_workers"] = []

    # Show inline keyboard with workers
    keyboard = []
    for w in workers:
        keyboard.append([InlineKeyboardButton(f"☐ {w['name']}", callback_data=f"sel_{w['id']}")])
    keyboard.append([InlineKeyboardButton("✅ Tasdiqlash", callback_data="sel_confirm")])

    await update.message.reply_text(
        f"👷 *{text} sana uchun ishga kelgan xodimlarni belgilang:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return DR_SELECT_WORKERS

async def dr_toggle_worker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "sel_confirm":
        selected = context.user_data.get("selected_workers", [])
        if not selected:
            await query.answer("⚠️ Hech kim tanlanmadi!", show_alert=True)
            return DR_SELECT_WORKERS
        context.user_data["wage_index"] = 0
        context.user_data["wages"] = {}
        return await dr_ask_wage(update, context)

    wid = int(data.replace("sel_", ""))
    selected = context.user_data.get("selected_workers", [])
    if wid in selected:
        selected.remove(wid)
    else:
        selected.append(wid)
    context.user_data["selected_workers"] = selected

    workers = context.user_data["workers"]
    keyboard = []
    for w in workers:
        check = "✅" if w["id"] in selected else "☐"
        keyboard.append([InlineKeyboardButton(f"{check} {w['name']}", callback_data=f"sel_{w['id']}")])
    keyboard.append([InlineKeyboardButton(f"✅ Tasdiqlash ({len(selected)} ta)", callback_data="sel_confirm")])

    await query.edit_message_reply_markup(InlineKeyboardMarkup(keyboard))
    return DR_SELECT_WORKERS

async def dr_ask_wage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    selected = context.user_data["selected_workers"]
    workers = context.user_data["workers"]
    idx = context.user_data["wage_index"]

    if idx >= len(selected):
        # Save all
        work_date = context.user_data["work_date"]
        wages = context.user_data["wages"]
        worker_map = {w["id"]: w["name"] for w in workers}
        total = 0
        lines = []
        for wid, wage in wages.items():
            save_daily_record(wid, work_date, wage)
            total += wage
            lines.append(f"• {worker_map.get(wid, '?')}: {int(wage):,} so'm")

        msg = f"✅ *{context.user_data['work_date_display']} saqlandi!*\n\n"
        msg += "\n".join(lines)
        msg += f"\n\n💰 *Jami: {int(total):,} so'm*"

        if update.callback_query:
            await update.callback_query.message.reply_text(msg, parse_mode="Markdown", reply_markup=main_menu_kb())
        else:
            await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=main_menu_kb())
        context.user_data.clear()
        return ConversationHandler.END

    wid = selected[idx]
    worker_map = {w["id"]: w["name"] for w in workers}
    name = worker_map.get(wid, "?")

    msg = f"💵 *{name}* uchun kunlik ish haqini kiriting (so'm):"
    if update.callback_query:
        await update.callback_query.message.reply_text(msg, parse_mode="Markdown", reply_markup=cancel_kb())
    else:
        await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=cancel_kb())
    return DR_WAGES

async def dr_get_wage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    try:
        wage = float(text.replace(" ", "").replace(",", ""))
        if wage <= 0: raise ValueError
    except:
        await update.message.reply_text("❗ To'g'ri summa kiriting (masalan: 55000):")
        return DR_WAGES

    selected = context.user_data["selected_workers"]
    idx = context.user_data["wage_index"]
    wid = selected[idx]
    context.user_data["wages"][wid] = wage
    context.user_data["wage_index"] = idx + 1
    return await dr_ask_wage(update, context)

# ===========================
# XODIMLARNI BOSHQARISH
# ===========================
async def wm_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    context.user_data.clear()
    kb = ReplyKeyboardMarkup([
        ["➕ Yangi xodim qo'shish"],
        ["✏️ Xodimni tahrirlash / o'chirish"],
        ["🔙 Orqaga"],
    ], resize_keyboard=True)
    await update.message.reply_text("👷 *Xodimlarni boshqarish:*", parse_mode="Markdown", reply_markup=kb)
    return WM_MENU

async def wm_handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if is_back(text): return await go_main(update, context)

    if text == "➕ Yangi xodim qo'shish":
        await update.message.reply_text("📝 Xodim ismini kiriting:", reply_markup=cancel_kb())
        return WM_ADD_NAME

    if text == "✏️ Xodimni tahrirlash / o'chirish":
        workers = get_all_workers()
        if not workers:
            await update.message.reply_text("⚠️ Xodimlar yo'q.", reply_markup=main_menu_kb())
            return ConversationHandler.END
        keyboard = []
        for w in workers:
            keyboard.append([InlineKeyboardButton(w["name"], callback_data=f"edit_{w['id']}")])
        await update.message.reply_text("Xodimni tanlang:", reply_markup=InlineKeyboardMarkup(keyboard))
        return WM_EDIT_SELECT
    return WM_MENU

async def wm_add_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    context.user_data["new_name"] = text
    await update.message.reply_text("💼 Lavozimini kiriting (ixtiyoriy, o'tkazib yuborish uchun — kiriting):", reply_markup=cancel_kb())
    return WM_ADD_POS

async def wm_add_pos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    pos = "" if text == "-" else text
    name = context.user_data["new_name"]
    add_worker(name, pos)
    await update.message.reply_text(
        f"✅ *{name}* qo'shildi!",
        parse_mode="Markdown",
        reply_markup=main_menu_kb()
    )
    return await wm_menu(update, context)

async def wm_edit_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    wid = int(query.data.replace("edit_", ""))
    w = get_worker(wid)
    context.user_data["edit_worker_id"] = wid
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Ismini o'zgartirish", callback_data="ea_name")],
        [InlineKeyboardButton("🗑️ O'chirish", callback_data="ea_delete")],
        [InlineKeyboardButton("❌ Bekor", callback_data="ea_cancel")],
    ])
    pos_text = f"\nLavozim: {w['position']}" if w.get("position") else ""
    await query.edit_message_text(
        f"👤 *{w['name']}*{pos_text}\n\nNima qilmoqchisiz?",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    return WM_EDIT_ACTION

async def wm_edit_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "ea_cancel":
        await query.edit_message_text("Bekor qilindi.")
        return ConversationHandler.END

    wid = context.user_data["edit_worker_id"]
    w = get_worker(wid)

    if data == "ea_delete":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Ha, o'chirish", callback_data="ea_confirm_delete")],
            [InlineKeyboardButton("❌ Yo'q", callback_data="ea_cancel")],
        ])
        await query.edit_message_text(
            f"⚠️ *{w['name']}*ni o'chirasizmi?\nBarcha ma'lumotlari ham o'chadi!",
            parse_mode="Markdown",
            reply_markup=keyboard
        )
        return WM_EDIT_ACTION

    if data == "ea_confirm_delete":
        delete_worker(wid)
        await query.edit_message_text(f"🗑️ *{w['name']}* o'chirildi.", parse_mode="Markdown")
        return ConversationHandler.END

    if data == "ea_name":
        await query.edit_message_text(f"Yangi ismini kiriting (hozirgi: *{w['name']}*):", parse_mode="Markdown")
        return WM_EDIT_NAME

    return WM_EDIT_ACTION

async def wm_edit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    wid = context.user_data["edit_worker_id"]
    w = get_worker(wid)
    update_worker(wid, text, w.get("position", ""))
    await update.message.reply_text(f"✅ Ism *{text}* ga o'zgartirildi.", parse_mode="Markdown", reply_markup=main_menu_kb())
    return ConversationHandler.END

# ===========================
# HISOBOTLAR
# ===========================
async def rep_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    today = date.today()
    # Suggest last 15 days
    start_sug = (today - timedelta(days=14)).strftime("%d.%m.%Y")
    end_sug = today.strftime("%d.%m.%Y")
    await update.message.reply_text(
        f"📊 *Hisobot davri*\n\nBoshlang'ich sanani kiriting:\nMasalan: `{start_sug}`",
        parse_mode="Markdown",
        reply_markup=cancel_kb()
    )
    return REP_START

async def rep_get_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    try:
        d = datetime.strptime(text, "%d.%m.%Y")
        context.user_data["rep_start"] = d.strftime("%Y-%m-%d")
        context.user_data["rep_start_display"] = text
    except:
        await update.message.reply_text("❗ Format noto'g'ri. Qaytadan (KK.OO.YYYY):")
        return REP_START
    today = date.today().strftime("%d.%m.%Y")
    await update.message.reply_text(
        f"📅 Tugash sanasini kiriting:\nMasalan: `{today}`",
        parse_mode="Markdown",
        reply_markup=cancel_kb()
    )
    return REP_END

async def rep_get_end(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if is_cancel(text): return await cancel_handler(update, context)
    try:
        d = datetime.strptime(text, "%d.%m.%Y")
        context.user_data["rep_end"] = d.strftime("%Y-%m-%d")
        context.user_data["rep_end_display"] = text
    except:
        await update.message.reply_text("❗ Format noto'g'ri. Qaytadan (KK.OO.YYYY):")
        return REP_END

    start_date = context.user_data["rep_start"]
    end_date = context.user_data["rep_end"]

    await update.message.reply_text("⏳ Hisobotlar tayyorlanmoqda...", reply_markup=ReplyKeyboardRemove())

    records = get_records_by_period(start_date, end_date)
    if not records:
        await update.message.reply_text(
            "⚠️ Bu davr uchun ma'lumot topilmadi.",
            reply_markup=main_menu_kb()
        )
        return ConversationHandler.END

    all_dates = get_dates_in_period(start_date, end_date)
    workers_with_records = []
    seen = set()
    for r in records:
        if r["worker_id"] not in seen:
            w = get_worker(r["worker_id"])
            if w:
                workers_with_records.append(w)
                seen.add(r["worker_id"])

    # Generate report 1
    path1 = generate_report1(records, start_date, end_date, all_dates, workers_with_records)
    if path1:
        with open(path1, "rb") as f:
            await update.message.reply_photo(
                f,
                caption=f"📋 *1-hisobot: Kunlik ish haqlari*\n{context.user_data['rep_start_display']} — {context.user_data['rep_end_display']}",
                parse_mode="Markdown"
            )

    # Generate report 2
    path2 = generate_report2(records, start_date, end_date, workers_with_records)
    if path2:
        with open(path2, "rb") as f:
            await update.message.reply_photo(
                f,
                caption=f"📊 *2-hisobot: Xodimlar umumiy jami*\n{context.user_data['rep_start_display']} — {context.user_data['rep_end_display']}",
                parse_mode="Markdown",
                reply_markup=main_menu_kb()
            )

    context.user_data.clear()
    return ConversationHandler.END

# ===========================
# HELPERS
# ===========================
async def go_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Bosh menyu:", reply_markup=main_menu_kb())
    return ConversationHandler.END

async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update): return
    await update.message.reply_text("Menyudan tanlang:", reply_markup=main_menu_kb())

# ===========================
# MAIN
# ===========================
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    # Daily report conversation
    dr_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📋 Kunlik hisobot kiritish$"), dr_start)],
        states={
            DR_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, dr_get_date)],
            DR_SELECT_WORKERS: [CallbackQueryHandler(dr_toggle_worker, pattern="^sel_")],
            DR_WAGES: [MessageHandler(filters.TEXT & ~filters.COMMAND, dr_get_wage)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler),
                   MessageHandler(filters.Regex("^❌ Bekor qilish$"), cancel_handler)],
        allow_reentry=True
    )

    # Worker management conversation
    wm_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^👷 Xodimlarni boshqarish$"), wm_menu)],
        states={
            WM_MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, wm_handle_menu)],
            WM_ADD_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, wm_add_name)],
            WM_ADD_POS: [MessageHandler(filters.TEXT & ~filters.COMMAND, wm_add_pos)],
            WM_EDIT_SELECT: [CallbackQueryHandler(wm_edit_select, pattern="^edit_")],
            WM_EDIT_ACTION: [CallbackQueryHandler(wm_edit_action, pattern="^ea_")],
            WM_EDIT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, wm_edit_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler),
                   MessageHandler(filters.Regex("^❌ Bekor qilish$"), cancel_handler),
                   MessageHandler(filters.Regex("^🔙 Orqaga$"), go_main)],
        allow_reentry=True
    )

    # Reports conversation
    rep_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📊 Hisobotlar$"), rep_start)],
        states={
            REP_START: [MessageHandler(filters.TEXT & ~filters.COMMAND, rep_get_start)],
            REP_END: [MessageHandler(filters.TEXT & ~filters.COMMAND, rep_get_end)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler),
                   MessageHandler(filters.Regex("^❌ Bekor qilish$"), cancel_handler)],
        allow_reentry=True
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(dr_conv)
    app.add_handler(wm_conv)
    app.add_handler(rep_conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown))

    logger.info("Bot ishga tushdi...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
