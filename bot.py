import asyncio
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    FSInputFile,
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)

# =========================
# CONFIG
# =========================

TOKEN = "TOKEN"
ADMIN_ID = 8042425313

CARD = "2200 3803 0239 4937"
BANK = "Россельхозбанк 🏦"

# =========================
# BOT
# =========================

bot = Bot(
    TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML
    )
)

dp = Dispatcher(storage=MemoryStorage())

# =========================
# MEMORY
# =========================

users = {}

# =========================
# STATES
# =========================

class FreeState(StatesGroup):
    nick = State()


class PremiumState(StatesGroup):
    nick = State()

# =========================
# KEYBOARDS
# =========================

menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏌️‍♀️ Free Watermark")],
        [KeyboardButton(text="🔥 Premium Watermark")],
        [KeyboardButton(text="👤 Профиль")],
    ],
    resize_keyboard=True
)

free_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="1️⃣ Первый вариант", callback_data="free1")],
        [InlineKeyboardButton(text="2️⃣ Второй вариант", callback_data="free2")],
    ]
)

premium_buy = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="✅ Я оплатил", callback_data="paid")]
    ]
)

premium_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="1️⃣ Вариант", callback_data="prem1")],
        [InlineKeyboardButton(text="2️⃣ Вариант", callback_data="prem2")],
    ]
)

# =========================
# FUNCTIONS
# =========================


def create_user(user_id, username):
    if user_id not in users:
        users[user_id] = {
            "username": username,
            "premium": False,
            "made": 0,
            "date": datetime.now().strftime("%d.%m.%Y")
        }


def get_user(user_id):
    return users[user_id]

# =========================
# START
# =========================

@dp.message(CommandStart())
async def start(message: Message):
    create_user(
        message.from_user.id,
        message.from_user.username
    )

    await message.answer_photo(
            photo=FSInputFile("prem1.jpg"),
            caption="1️⃣ Premium вариант"
        )

        await message.answer_photo(
            photo=FSInputFile("prem2.jpg"),
            caption="2️⃣ Premium вариант"
        )

        await message.answer(
            "Выберите Premium вариант 👇",
            reply_markup=premium_menu
        )


@dp.callback_query(F.data == "paid")
async def paid(callback: CallbackQuery):
    await callback.message.answer(
        "⏳ Ваша оплата рассматривается админом"
    )

    buttons = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить",
                    callback_data=f"accept_{callback.from_user.id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отказать",
                    callback_data=f"reject_{callback.from_user.id}"
                )
            ]
        ]
    )

    await bot.send_message(
        ADMIN_ID,
        f"""
📥 Новый заказ премиум

@{callback.from_user.username} хочет купить подписку Premium

Проверь оплату и подтверди.
""",
        reply_markup=buttons
    )


@dp.callback_query(F.data.startswith("accept_"))
async def accept(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    users[user_id]["premium"] = True

    await callback.message.answer("✅ Вы подтвердили оплату")

    await bot.send_message(
        user_id,
        """
🎉 Админ одобрил покупку!

Теперь вы обладатель Premium Watermark 🔥

Нажмите заново на Premium раздел.
"""
    )


@dp.callback_query(F.data.startswith("reject_"))
async def reject(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    await bot.send_message(
        user_id,
        "❌ Админ отказал в покупке"
    )


@dp.callback_query(F.data.in_(["prem1", "prem2"]))
async def prem_choose(callback: CallbackQuery, state: FSMContext):
    await state.update_data(variant=callback.data)

    await callback.message.answer(
        "✍️ Напишите ник который нужно вставить в Watermark"
    )

    await state.set_state(PremiumState.nick)


@dp.message(PremiumState.nick)
async def prem_nick(message: Message, state: FSMContext):
    data = await state.get_data()

    await message.answer(
        "⏳ Ваша заявка рассматривается 10-15 минут"
    )

    buttons = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Отправить",
                    callback_data=f"sendprem_{message.from_user.id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отказать",
                    callback_data=f"denyprem_{message.from_user.id}"
                )
            ]
        ]
    )

    await bot.send_message(
        ADMIN_ID,
        f"""
📥 Новый Premium заказ

👤 От: @{message.from_user.username}
🆔 ID: {message.from_user.id}

💎 Подписка: Premium
🎨 Вариант: {data['variant']}
✍️ Ник: {message.text}
""",
        reply_markup=buttons
    )

    user = users[message.from_user.id]

    await state.clear()

# =========================
# ADMIN FREE
# =========================

waiting_free_video = {}
waiting_premium_video = {}


@dp.callback_query(F.data.startswith("sendfree_"))
async def send_free(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    waiting_free_video[callback.from_user.id] = user_id

    await callback.message.answer(
        "📤 Пришли готовое видео для Free заказа"
    )


@dp.callback_query(F.data.startswith("denyfree_"))
async def deny_free(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    await bot.send_message(
        user_id,
        "❌ Админ отказал ваш заказ по неизвестной причине"
    )

    await callback.message.answer("❌ Заказ отклонен")


@dp.message(F.video)
async def get_video(message: Message):
    admin_id = message.from_user.id

    if admin_id in waiting_free_video:
        user_id = waiting_free_video[admin_id]

        await bot.send_video(
            user_id,
            video=message.video.file_id,
            caption="🔥 Ваш Premium заказ готов"
        )

        users[user_id]["made"] += 1

        del waiting_premium_video[admin_id]

        await message.answer("✅ Premium видео отправлено")

# =========================
# ADMIN PREMIUM
# =========================


@dp.callback_query(F.data.startswith("sendprem_"))
async def send_premium(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    waiting_premium_video[callback.from_user.id] = user_id

    await callback.message.answer(
        "📤 Пришли готовое видео для Premium заказа"
    )


@dp.callback_query(F.data.startswith("denyprem_"))
async def deny_premium(callback: CallbackQuery):
    user_id = int(callback.data.split("_")[1])

    await bot.send_message(
        user_id,
        "❌ Админ отказал Premium заказ"
    )

    await callback.message.answer("❌ Premium заказ отклонен")

# =========================
# RUN
# =========================

async def main():
    print("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())