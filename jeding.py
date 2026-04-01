from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, MessageHandler, CallbackQueryHandler, Filters, CallbackContext
import pandas as pd
from barcode import Code128
from barcode.writer import ImageWriter
import datetime
import io

# URL of the published Google Sheet (replace YOUR_SHEET_ID)
SHEET_URL = "https://docs.google.com/spreadsheets/d/REDACTED/gviz/tq?tqx=out:csv"

def start(update: Update, context: CallbackContext):
    # Create inline buttons for confirmation
    keyboard = [
        [InlineKeyboardButton("Yes", callback_data="confirm_yes"),
         InlineKeyboardButton("No", callback_data="confirm_no")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    update.message.reply_text("Can you confirm that you're from PLACEHOLDER_CSSB?", reply_markup=reply_markup)

def handle_confirmation(update: Update, context: CallbackContext):
    query = update.callback_query
    query.answer()

    if query.data == "confirm_yes":
        query.edit_message_text("Thank you! Please enter your NRIC (e.g., 6247Z).")
    elif query.data == "confirm_no":
        query.edit_message_text("Please find your correct unit.")

def handle_message(update: Update, context: CallbackContext):
    user_input = update.message.text.strip()

    # Validate NRIC format (4 numbers followed by 1 letter)
    if not (len(user_input) == 5 and user_input[:4].isdigit() and user_input[4].isalpha()):
        update.message.reply_text("Invalid input. Please enter 4 numbers followed by 1 letter (e.g., 6247Z).")
        return

    try:
        # Load the Google Sheet data directly as a DataFrame
        data = pd.read_csv(SHEET_URL)
        print("Columns in the DataFrame:", data.columns)  # Debugging line to print column names

        # Normalize column names
        data.columns = data.columns.str.strip().str.lower().str.replace(' ', '_')

        # Search for the NRIC in the DataFrame
        match = data[data['nric'] == user_input.upper()]  # Assuming 'nric' is the column name

        if not match.empty:
            record = match.iloc[0]
            full_name = record['full_name']
            rank = record['rank']
            company = record['company']
            number = record['number']

            # Reply with details
            reply = f"Full Name: {full_name}\nRank: {rank}\nCompany: {company}\nNumber: {number}"
            update.message.reply_text(reply)

            # Generate barcode in memory
            barcode = Code128(str(number), writer=ImageWriter())  # Convert number to string
            barcode_buffer = io.BytesIO()
            barcode.write(barcode_buffer)
            barcode_buffer.seek(0)  # Reset buffer position

            # Send the barcode directly from memory
            context.bot.send_photo(chat_id=update.effective_chat.id, photo=barcode_buffer)
            barcode_buffer.close()  # Clean up the buffer

            # Prompt for ICT confirmation
            keyboard = [
                [InlineKeyboardButton("Confirm", callback_data="confirm_ict"),
                 InlineKeyboardButton("Cancel", callback_data="cancel_ict")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            update.message.reply_text(
                "Can you confirm you are physically here for ICT? Do note that false declaration of Inpro can result in disciplinary actions.",
                reply_markup=reply_markup
            )
            context.user_data['details'] = {
                'full_name': full_name,
                'rank': rank,
                'company': company,
                'number': number,
                'timestamp': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        else:
            update.message.reply_text("NRIC not found. Please try again.")

    except Exception as e:
        update.message.reply_text(f"An error occurred: {e}")

def handle_ict_confirmation(update: Update, context: CallbackContext):
    query = update.callback_query
    query.answer()

    if query.data == "confirm_ict":
        query.edit_message_text("Welcome to ICT, I hope you have an enjoyable time.")
    elif query.data == "cancel_ict":
        query.edit_message_text("Confirmation cancelled. Please restart by typing /start.")

def main():
    # Replace 'YOUR_BOT_TOKEN' with the bot token from BotFather
    updater = Updater("Redacted", use_context=True)

    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CallbackQueryHandler(handle_confirmation, pattern="^confirm_yes|confirm_no$"))
    dp.add_handler(CallbackQueryHandler(handle_ict_confirmation, pattern="^confirm_ict|cancel_ict$"))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
