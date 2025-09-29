import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN, ADMIN_ID

# Logging sozlamalari
logging.basicConfig(level=logging.INFO)

# Konfiguratsiya tekshiruvi
if not BOT_TOKEN:
    print("❌ BOT_TOKEN topilmadi!")
    print("📝 Environment variable BOT_TOKEN ni sozlang")
    sys.exit(1)

if not ADMIN_ID:
    print("❌ ADMIN_ID topilmadi!")
    print("📝 Environment variable ADMIN_ID ni sozlang")
    sys.exit(1)

# Bot va dispatcher yaratish
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# FSM holatlar
class MessageStates(StatesGroup):
    waiting_for_username = State()
    waiting_for_message = State()

# Foydalanuvchilar ro'yxati (haqiqiy loyihada ma'lumotlar bazasida saqlanadi)
active_users = set()

@dp.message(Command("start"))
async def start_command(message: Message):
    """Botni ishga tushirish"""
    user_id = message.from_user.id
    username = message.from_user.username
    
    # Foydalanuvchini faol foydalanuvchilar ro'yxatiga qo'shish
    active_users.add(user_id)
    
    welcome_text = f"""
👋 Привет! Я бот для анонимных сообщений.

📝 Через меня вы можете отправлять анонимные сообщения другим пользователям.

🔹 Для отправки анонимного сообщения используйте команду /send
🔹 Для помощи используйте команду /help

💡 Бот отправляет сообщения только пользователям, которые нажали /start.
    """
    
    await message.answer(welcome_text)

@dp.message(Command("help"))
async def help_command(message: Message):
    """Yordam xabari"""
    help_text = """
📖 Руководство по боту:

🔸 /start - Запустить бота
🔸 /send - Отправить анонимное сообщение
🔸 /help - Помощь

📝 Как отправить анонимное сообщение:
1. Отправьте команду /send
2. Укажите username получателя в формате @username
3. Напишите и отправьте ваше сообщение

⚠️ Примечание: Сообщения можно отправлять только пользователям, которые нажали /start.
    """
    await message.answer(help_text)

@dp.message(Command("send"))
async def send_message_command(message: Message, state: FSMContext):
    """Anonim xabar yuborishni boshlash"""
    await state.set_state(MessageStates.waiting_for_username)
    await message.answer(
        "👤 Кому вы хотите отправить анонимное сообщение?\n\n"
        "Укажите username в формате @username.\n"
        "Например: @example"
    )

@dp.message(MessageStates.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    """Username ni qayta ishlash"""
    username = message.text.strip()
    
    # Username formatini tekshirish
    if not username.startswith('@'):
        await message.answer(
            "❌ Неправильный формат!\n\n"
            "Укажите username в формате @username.\n"
            "Например: @example"
        )
        return
    
    # @ belgisini olib tashlash
    clean_username = username[1:]
    
    # Username ni saqlash
    await state.update_data(target_username=clean_username)
    await state.set_state(MessageStates.waiting_for_message)
    
    await message.answer(
        f"✅ Готовим анонимное сообщение для {username}.\n\n"
        "📝 Теперь напишите и отправьте ваше сообщение:"
    )

@dp.message(MessageStates.waiting_for_message)
async def process_message(message: Message, state: FSMContext):
    """Xabarni qayta ishlash va yuborish"""
    user_data = await state.get_data()
    target_username = user_data.get('target_username')
    message_text = message.text
    
    # Foydalanuvchini topish
    target_user = None
    for user_id in active_users:
        try:
            user_info = await bot.get_chat(user_id)
            if user_info.username and user_info.username.lower() == target_username.lower():
                target_user = user_info
                break
        except:
            continue
    
    if not target_user:
        await message.answer(
            f"❌ Пользователь {target_username} еще не запустил бота.\n\n"
            "⚠️ Сообщения можно отправлять только пользователям, которые нажали /start."
        )
        await state.clear()
        return
    
    try:
        # Anonim xabarni yuborish
        anonymous_message = f"""
🔔 Вам пришло анонимное сообщение:

💬 {message_text}

---
📱 Это сообщение отправлено через бота для анонимных сообщений
        """
        
        await bot.send_message(
            chat_id=target_user.id,
            text=anonymous_message
        )
        
        # Yuboruvchiga tasdiqlash xabari
        await message.answer(
            f"✅ Анонимное сообщение успешно отправлено {target_username}!"
        )
        
        # Admin ga xabar yuborish
        if ADMIN_ID:
            admin_message = f"""
👤 Админ панель - Новое анонимное сообщение:

📤 Отправитель: @{message.from_user.username} (ID: {message.from_user.id})
📥 Получатель: @{target_username} (ID: {target_user.id})
💬 Сообщение: {message_text}
            """
            await bot.send_message(chat_id=ADMIN_ID, text=admin_message)
        
    except Exception as e:
        await message.answer(
            f"❌ Произошла ошибка: {str(e)}\n\n"
            "Попробуйте еще раз."
        )
    
    # Holatni tozalash
    await state.clear()

@dp.message(Command("admin"))
async def admin_command(message: Message):
    """Admin buyrug'i - faqat admin uchun"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет прав администратора!")
        return
    
    admin_text = f"""
🔧 Админ панель

📊 Статистика бота:
👥 Активные пользователи: {len(active_users)}

🔹 /stats - Полная статистика
🔹 /broadcast - Отправить сообщение всем пользователям
    """
    await message.answer(admin_text)

@dp.message(Command("stats"))
async def stats_command(message: Message):
    """Statistika - faqat admin uchun"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет прав администратора!")
        return
    
    stats_text = f"""
📊 Статистика бота:

👥 Количество активных пользователей: {len(active_users)}
🆔 ID активных пользователей: {list(active_users)}
    """
    await message.answer(stats_text)

@dp.message(Command("broadcast"))
async def broadcast_command(message: Message, state: FSMContext):
    """Barcha foydalanuvchilarga xabar yuborish - faqat admin uchun"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет прав администратора!")
        return
    
    await state.set_state("broadcast_message")
    await message.answer("📢 Напишите сообщение для отправки всем пользователям:")

@dp.message(F.text, lambda message: message.from_user.id == ADMIN_ID)
async def process_broadcast(message: Message, state: FSMContext):
    """Broadcast xabarni qayta ishlash"""
    if await state.get_state() != "broadcast_message":
        return
    
    broadcast_text = message.text
    sent_count = 0
    failed_count = 0
    
    for user_id in active_users:
        try:
            await bot.send_message(
                chat_id=user_id,
                text=f"📢 Сообщение от администратора:\n\n{broadcast_text}"
            )
            sent_count += 1
        except:
            failed_count += 1
    
    await message.answer(
        f"📊 Результат рассылки:\n\n"
        f"✅ Отправлено: {sent_count}\n"
        f"❌ Ошибка: {failed_count}"
    )
    
    await state.clear()

@dp.message()
async def handle_other_messages(message: Message):
    """Boshqa xabarlarni qayta ishlash"""
    await message.answer(
        "🤔 Я не знаю, что делать.\n\n"
        "Для помощи используйте команду /help."
    )

async def main():
    """Asosiy funksiya"""
    print("🚀 Бот запускается...")
    
    try:
        # Botni ishga tushirish
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        print("🔧 Проверьте конфигурацию:")
        print("1. Проверьте правильность BOT_TOKEN")
        print("2. Проверьте интернет-соединение")
        print("3. Проверьте, что токен бота активен")

if __name__ == "__main__":
    asyncio.run(main())
