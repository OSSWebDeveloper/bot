# bot.py - Complete Telegram Bot for Test System

import logging
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration
BOT_TOKEN = "8372618431:AAGUrjsz_nl2hYu6lP19LWsbL2zdgplslts"
WEBAPP_URL = "https://s6rknhhv-8000.euw.devtunnels.ms"

# Store test IDs (in production, use database)
# Format: {chat_id: test_id}
user_tests = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message when /start is issued"""
    user = update.effective_user
    
    welcome_text = (
        f"👋 Salom, {user.first_name}!\n\n"
        f"Test tizimiga xush kelibsiz!\n\n"
        f"Test boshlash uchun:\n"
        f"📝 /test TEST_ID - Test ID kiriting\n\n"
        f"Masalan: /test 123456"
    )
    
    await update.message.reply_text(welcome_text)


async def test_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /test command with test_id"""
    user = update.effective_user
    
    # Check if test_id was provided
    if not context.args or len(context.args) == 0:
        await update.message.reply_text(
            "❌ Test ID kiritilmagan!\n\n"
            "To'g'ri format: /test 123456"
        )
        return
    
    test_id = context.args[0].strip()
    
    # Validate test_id (should be 6 digits)
    if not test_id.isdigit() or len(test_id) != 6:
        await update.message.reply_text(
            "❌ Noto'g'ri Test ID!\n\n"
            "Test ID 6 raqamdan iborat bo'lishi kerak.\n"
            "Masalan: /test 123456"
        )
        return
    
    # Show loading message
    loading_msg = await update.message.reply_text("⏳ Test tekshirilmoqda...")
    
    try:
        # Authenticate with Django
        auth_response = requests.post(
            f"{WEBAPP_URL}/student/auth/",
            json={
                "telegram_id": user.id,
                "first_name": user.first_name or "",
                "last_name": user.last_name or "",
                "username": user.username or ""
            },
            timeout=10
        )
        
        if auth_response.status_code == 200:
            data = auth_response.json()
            session_key = data['session_key']
            student_name = data['student_name']
            
            # Generate test URL
            test_url = f"{WEBAPP_URL}/student/start/{session_key}/{test_id}/"
            
            # Store test_id for this user
            user_tests[update.effective_chat.id] = test_id
            
            # Delete loading message
            await loading_msg.delete()
            
            # Send success message with link
            success_text = (
                f"✅ Autentifikatsiya muvaffaqiyatli!\n\n"
                f"👤 Talaba: {student_name}\n"
                f"📝 Test ID: {test_id}\n\n"
                f"Testni boshlash uchun quyidagi tugmani bosing:\n"
                f"👇👇👇\n\n"
                f"{test_url}\n\n"
                f"⏰ Vaqt testni ochganingizdan boshlanadi!\n"
                f"🍀 Omad yor bo'lsin!"
            )
            
            await update.message.reply_text(success_text)
            
        elif auth_response.status_code == 404:
            await loading_msg.edit_text(
                "❌ Test topilmadi!\n\n"
                f"Test ID: {test_id}\n"
                "Test ID ni tekshiring va qayta urinib ko'ring."
            )
        else:
            await loading_msg.edit_text(
                "❌ Serverda xatolik yuz berdi!\n\n"
                "Iltimos, keyinroq qayta urinib ko'ring."
            )
            
    except requests.exceptions.Timeout:
        await loading_msg.edit_text(
            "⏱️ Server javob bermadi!\n\n"
            "Internet aloqangizni tekshiring va qayta urinib ko'ring."
        )
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error: {e}")
        await loading_msg.edit_text(
            "❌ Serverga ulanishda xatolik!\n\n"
            "Iltimos, keyinroq qayta urinib ko'ring."
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        await loading_msg.edit_text(
            "❌ Kutilmagan xatolik yuz berdi!\n\n"
            "Iltimos, /start buyrug'ini qayta yuboring."
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send help message"""
    help_text = (
        "🤖 Bot buyruqlari:\n\n"
        "/start - Botni ishga tushirish\n"
        "/test TEST_ID - Testni boshlash\n"
        "/help - Yordam\n\n"
        "📝 Test topish:\n"
        "1. O'qituvchingizdan 6 raqamli Test ID oling\n"
        "2. /test buyrug'i bilan test ID ni yuboring\n"
        "3. Havolani bosing va testni boshlang!\n\n"
        "💡 Masalan: /test 123456"
    )
    
    await update.message.reply_text(help_text)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log errors"""
    logger.error(f"Update {update} caused error {context.error}")
    
    if update and update.message:
        await update.message.reply_text(
            "❌ Xatolik yuz berdi!\n\n"
            "Iltimos, /start buyrug'ini qayta yuboring."
        )


def main() -> None:
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("test", test_command))
    application.add_handler(CommandHandler("help", help_command))
    
    # Register error handler
    application.add_error_handler(error_handler)
    
    # Start bot
    logger.info("🤖 Bot ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()