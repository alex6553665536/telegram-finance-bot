import asyncio
import re
from dotenv import load_dotenv
load_dotenv()

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from app.config import BOT_TOKEN
from app.db import init_db, add_expense, add_income, sum_table
from app.parser import parse_operations

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start(msg: types.Message):
    await msg.answer(
        "👋 Привет! Я твой личный финансовый бот.\n\n"
        "💸 Я умею:\n"
        "• учитывать расходы и доходы\n"
        "• показывать баланс за день / неделю / месяц\n"
        "• считать примеры как калькулятор\n\n"
        "📌 Примеры команд:\n"
        "потратил 450 еда\n"
        "доход 50000 зарплата\n"
        "баланс за месяц\n"
        "5 * (2 + 3)\n\n"
        "Просто пиши — я пойму 🙂"
    )

@dp.message()
async def handle_message(message: Message):
    text = message.text.lower()
    user_id = message.from_user.id

    # 💸 Расходы
    if "потратил" in text or "расход" in text:
        ops = parse_operations(text)

        if not ops:
            await message.answer("🤔 Не понял суммы")
            return

        for amount, category in ops:
            add_expense(user_id, amount, category)

        await message.answer(
            "✅ Расходы добавлены:\n" +
            "\n".join(f"• {amount} — {category}" for amount, category in ops)
        )
        return

    # 💰 Доходы
    if "доход" in text:
        ops = parse_operations(text)

        if not ops:
            await message.answer("🤔 Не понял суммы")
            return

        for amount, category in ops:
            add_income(user_id, amount, category)

        await message.answer(
            "💰 Доходы добавлены:\n" +
            "\n".join(f"• {amount} — {category}" for amount, category in ops)
        )
        return

    # 📊 Баланс
    if "баланс" in text:
        if "месяц" in text:
            days = 30
        elif "недел" in text:
            days = 7
        else:
            days = 1

        income = sum_table("incomes", user_id, days)
        expense = sum_table("expenses", user_id, days)

        await message.answer(
            f"📊 Баланс за {days} дн.\n"
            f"Доходы: {income}\n"
            f"Расходы: {expense}\n"
            f"Итого: {income - expense}"
        )
        return

    # 🧮 Калькулятор
    if re.fullmatch(r"[0-9+\-*/().\s]+", text):
        try:
            result = eval(text)
            await message.answer(f"🧮 {text} = {result}")
        except Exception:
            await message.answer("❌ Ошибка в выражении")
        return


async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

