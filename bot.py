import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from config import TELEGRAM_BOT_TOKEN, ADMIN_ID
import database as db
import ai_handler as ai

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# Приветственные подсказки для пользователя
WELCOME_PROMPTS = [
    "💬 Вы можете спросить меня о наличии красок, адресах магазинов или ценах.",
    "🎨 Попробуйте: «Какие краски есть в наличии?» или «Где вы находитесь?»",
    "🛒 Также могу помочь с подбором краски под ваш проект!"
]

def get_main_kb():
    buttons = [
        [types.InlineKeyboardButton(text="📍 Адреса", callback_data="addr")],
        [types.InlineKeyboardButton(text="🎨 Наличие красок", callback_data="stock")],
        [types.InlineKeyboardButton(text="💰 Цены", callback_data="price")],
        [types.InlineKeyboardButton(text="🕐 Режим работы", callback_data="hours")],
    ]
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def get_rating_kb():
    return types.InlineKeyboardMarkup(inline_keyboard=[[
        types.InlineKeyboardButton(text="👍", callback_data="rate_up"),
        types.InlineKeyboardButton(text="👎", callback_data="rate_down")
    ]])

@dp.message(Command("start"))
async def start(message: types.Message):
    await db.log_stat(message.from_user.id, "start")
    
    welcome_text = (
        f"👋 Привет, {message.from_user.first_name}! Я AI-помощник магазина «Центр Красок».\n\n"
        + "\n".join(WELCOME_PROMPTS)
        + "\n\nИли выберите кнопку ниже 👇"
    )
    await message.answer(welcome_text, reply_markup=get_main_kb())

@dp.message(Command("stats"))
async def show_stats(message: types.Message):
    if str(message.from_user.id) != str(ADMIN_ID):
        return
    await message.answer("Аналитика: пользователей — X, сообщений — Y.")

@dp.message(F.voice)
async def handle_voice(message: types.Message):
    await message.answer("🎤 Обрабатываю голосовое сообщение...")
    file = await bot.get_file(message.voice.file_id)
    await bot.download_file(file.file_path, "voice.ogg")
    text = await ai.speech_to_text("voice.ogg")
    await process_and_reply(message, text)

@dp.message()
async def handle_text(message: types.Message):
    await process_and_reply(message, message.text)

# Вынесено в отдельную функцию чтобы переиспользовать для кнопок и голоса
async def process_and_reply(message: types.Message, user_text: str):
    # Показываем "печатает..." пока AI думает
    await bot.send_chat_action(message.chat.id, "typing")
    
    history = await db.get_context(message.from_user.id)
    response = await ai.get_ai_response(message.from_user.id, user_text, history)
    
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": response})
    await db.save_context(message.from_user.id, history)
    await db.log_stat(message.from_user.id, "text_msg")
    
    await message.answer(response, reply_markup=get_rating_kb())

# Кнопки — сразу отправляют текст в AI и получают ответ
@dp.callback_query(F.data.in_({"addr", "stock", "price", "hours"}))
async def process_buttons(callback: types.CallbackQuery):
    queries = {
        "addr": "Где находятся ваши магазины? Дайте адреса.",
        "stock": "Какие краски есть в наличии?",
        "price": "Какие у вас цены на краски?",
        "hours": "Какой у вас режим работы?",
    }
    user_text = queries[callback.data]
    await callback.answer()  # Убирает анимацию кнопки сразу
    
    # Показываем "печатает..."
    await bot.send_chat_action(callback.message.chat.id, "typing")
    
    history = await db.get_context(callback.from_user.id)
    response = await ai.get_ai_response(callback.from_user.id, user_text, history)
    
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": response})
    await db.save_context(callback.from_user.id, history)
    
    await callback.message.answer(response, reply_markup=get_rating_kb())

@dp.callback_query(F.data.startswith("rate_"))
async def process_rating(callback: types.CallbackQuery):
    rating = "👍 Спасибо! Рад помочь." if callback.data == "rate_up" else "👎 Постараюсь лучше! Задайте вопрос снова."
    await callback.answer(rating, show_alert=False)

async def main():
    await db.init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())