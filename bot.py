
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, ConversationHandler, filters
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
BKASH_NUMBER = os.getenv("BKASH_NUMBER", "01338822404")

SERVICE, DETAILS, AMOUNT, TXID = range(4)

SERVICES = [
    "YouTube Channel Support",
    "Thumbnail Design",
    "Video Editing",
    "YouTube Consultation",
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton(s, callback_data=f"service_{i}")]
        for i, s in enumerate(SERVICES)
    ]
    await update.message.reply_text(
        "Welcome to YT Verified BD!\n\n"
        "আপনার প্রয়োজনীয় সার্ভিস নির্বাচন করুন:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return SERVICE

async def choose_service(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    index = int(query.data.split("_")[1])
    context.user_data["service"] = SERVICES[index]

    await query.edit_message_text(
        f"সার্ভিস: {SERVICES[index]}\n\n"
        "আপনি কী কাজ করাতে চান? বিস্তারিত লিখুন:"
    )
    return DETAILS

async def get_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["details"] = update.message.text

    await update.message.reply_text(
        "এই সার্ভিসের জন্য কত টাকা দিতে চান? শুধু টাকার পরিমাণ লিখুন।"
    )
    return AMOUNT

async def get_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount = update.message.text.strip()

    if not amount.isdigit() or int(amount) < 1:
        await update.message.reply_text("সঠিক টাকার পরিমাণ লিখুন।")
        return AMOUNT

    context.user_data["amount"] = int(amount)

    await update.message.reply_text(
        f"আপনার অর্ডারের পেমেন্ট:\n\n"
        f"বিকাশ Personal: {BKASH_NUMBER}\n"
        f"পরিমাণ: ৳{amount}\n"
        f"পেমেন্টের ধরন: Send Money\n\n"
        "পেমেন্ট করার পর Transaction ID পাঠান।\n"
        "PIN বা OTP কখনো পাঠাবেন না।"
    )
    return TXID

async def get_txid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txid = update.message.text.strip()

    if len(txid) < 5 or len(txid) > 50:
        await update.message.reply_text("সঠিক Transaction ID পাঠান।")
        return TXID

    user = update.effective_user
    service = context.user_data["service"]
    details = context.user_data["details"]
    amount = context.user_data["amount"]

    keyboard = [[
        InlineKeyboardButton("Approve", callback_data=f"approve:{user.id}"),
        InlineKeyboardButton("Reject", callback_data=f"reject:{user.id}")
    ]]

    await context.bot.send_message(
        ADMIN_ID,
        f"নতুন অর্ডার!\n\n"
        f"Customer: {user.full_name}\n"
        f"Telegram ID: {user.id}\n"
        f"Service: {service}\n"
        f"Details: {details}\n"
        f"Amount: ৳{amount}\n"
        f"Transaction ID: {txid}\n\n"
        "বিকাশ অ্যাপে লেনদেন যাচাই করে সিদ্ধান্ত নিন।",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    await update.message.reply_text(
        "আপনার অর্ডার Admin-এর কাছে পাঠানো হয়েছে।\n"
        "পেমেন্ট যাচাইয়ের পর আপনাকে জানানো হবে।"
    )

    context.user_data.clear()
    return ConversationHandler.END

async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.answer("আপনি Admin নন।", show_alert=True)
        return

    action, user_id = query.data.split(":")
    user_id = int(user_id)

    if action == "approve":
        message = "আপনার পেমেন্ট যাচাই করে অর্ডার Approve করা হয়েছে।"
    else:
        message = "আপনার পেমেন্ট যাচাই করা যায়নি। অনুগ্রহ করে Admin-এর সঙ্গে যোগাযোগ করুন।"

    await context.bot.send_message(user_id, message)
    await query.edit_message_reply_markup(reply_markup=None)
    await query.message.reply_text(f"Order {action}d.")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("অর্ডার বাতিল করা হয়েছে।")
    return ConversationHandler.END

def main():
    app = Application.builder().token(TOKEN).build()

    order = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SERVICE: [CallbackQueryHandler(choose_service, pattern=r"^service_\d+$")],
            DETAILS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_details)],
            AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_amount)],
            TXID: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_txid)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(order)
    app.add_handler(CallbackQueryHandler(
        admin_decision, pattern=r"^(approve|reject):\d+$"
    ))

    app.run_polling()

if __name__ == "__main__":
    main()
