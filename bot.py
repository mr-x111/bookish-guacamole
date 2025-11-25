import os
import asyncio
import tempfile
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler
import edge_tts

TELEGRAM_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TEXT_LIMIT = 2000

LANGUAGES = {
    'Arabic': 'ar',
    'Chinese': 'zh',
    'English': 'en', 
    'French': 'fr',
    'Spanish': 'es',
    'Japanese': 'ja',
    'Korean': 'ko'
}

VOICE_OPTIONS = {
    'Arabic': {
        'Female': 'ar-EG-SalmaNeural',
        'Male': 'ar-EG-ShakirNeural'
    },
    'Chinese': {
        'Female': 'zh-CN-XiaoxiaoNeural',
        'Male': 'zh-CN-YunyangNeural'
    },
    'English': {
        'Female': 'en-US-JennyNeural',
        'Male': 'en-US-EricNeural'
    },
    'French': {
        'Female': 'fr-FR-DeniseNeural', 
        'Male': 'fr-FR-HenriNeural'
    },
    'Spanish': {
        'Female': 'es-ES-ElviraNeural',
        'Male': 'es-ES-AlvaroNeural'
    },
    'Japanese': {
        'Female': 'ja-JP-NanamiNeural',
        'Male': 'ja-JP-KeitaNeural'
    },
    'Korean': {
        'Female': 'ko-KR-SunHiNeural',
        'Male': 'ko-KR-InJoonNeural'
    }
}

SELECTING_LANGUAGE, SELECTING_VOICE, PROCESSING_TEXT = range(3)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    keyboard = [
        [InlineKeyboardButton("Join Our Channel", url="https://t.me/yourchannel")],
        [InlineKeyboardButton("Start Conversion", callback_data="start_conversion")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🤖 Welcome to Edge TTS Bot!\n\n"
        "Convert text to high-quality speech in multiple languages.\n"
        "Choose an option below:",
        reply_markup=reply_markup
    )
    return SELECTING_LANGUAGE

async def handle_start_conversion(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    
    keyboard = [[InlineKeyboardButton(lang, callback_data=f"lang_{lang}")] for lang in LANGUAGES.keys()]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "Please select your language:",
        reply_markup=reply_markup
    )
    return SELECTING_LANGUAGE

async def select_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    
    language = query.data.replace("lang_", "")
    context.user_data['language'] = language
    
    voices = VOICE_OPTIONS[language]
    keyboard = [[InlineKeyboardButton(f"{gender} Voice", callback_data=f"voice_{voices[gender]}")] for gender in voices.keys()]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"Language: {language}\nNow select your preferred voice:",
        reply_markup=reply_markup
    )
    return SELECTING_VOICE

async def select_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    
    voice_code = query.data.replace("voice_", "")
    context.user_data['voice'] = voice_code
    
    voice_name = next((gender for gender, code in VOICE_OPTIONS[context.user_data['language']].items() if code == voice_code), "Unknown")
    
    await query.edit_message_text(
        f"✅ Language: {context.user_data['language']}\n"
        f"🎵 Voice: {voice_name}\n\n"
        f"Please send your text to convert (max {TEXT_LIMIT} characters):"
    )
    return PROCESSING_TEXT

async def convert_text_to_speech(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_text = update.message.text.strip()
    
    if len(user_text) > TEXT_LIMIT:
        await update.message.reply_text(f"Text exceeds {TEXT_LIMIT} characters. Current: {len(user_text)}")
        return PROCESSING_TEXT
    
    if not user_text:
        await update.message.reply_text("Please provide text to convert.")
        return PROCESSING_TEXT
    
    await update.message.reply_text("Converting text to speech...")
    
    try:
        voice_code = context.user_data['voice']
        language = context.user_data['language']
        voice_name = next((gender for gender, code in VOICE_OPTIONS[language].items() if code == voice_code), "Unknown")
        
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_path = temp_file.name
        
        communicate = edge_tts.Communicate(user_text, voice_code)
        await communicate.save(temp_path)
        
        with open(temp_path, 'rb') as audio_file:
            await update.message.reply_voice(
                voice=audio_file,
                caption=f"Language: {language} | Voice: {voice_name} | Characters: {len(user_text)}/{TEXT_LIMIT}"
            )
        
        os.unlink(temp_path)
        
    except Exception as e:
        await update.message.reply_text("Error generating speech. Please try again.")
        print(f"TTS Error: {e}")
    
    keyboard = [[InlineKeyboardButton("Start New Conversion", callback_data="start_conversion")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text("Conversion complete! Start another conversion:", reply_markup=reply_markup)
    return SELECTING_LANGUAGE

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Operation cancelled. Send /start to begin.")
    return ConversationHandler.END

def main():
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            SELECTING_LANGUAGE: [
                CallbackQueryHandler(handle_start_conversion, pattern="^start_conversion$"),
                CallbackQueryHandler(select_language, pattern="^lang_")
            ],
            SELECTING_VOICE: [
                CallbackQueryHandler(select_voice, pattern="^voice_")
            ],
            PROCESSING_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, convert_text_to_speech)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )
    
    application.add_handler(conv_handler)
    application.run_polling()

if __name__ == '__main__':
    main()
