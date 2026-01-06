import asyncio
import re
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile

from app.exporters.csv_export import export_table_to_csv
from app.config import BOT_TOKEN
from app.db import (
    init_db,
    add_expense,
    add_income,
    sum_table,
    reset_user_data,
    get_last_operation, 
    delete_operation,    
)
from app.parser import parse_operations
from app.parsers.date_range import parse_balance_period


bot = Bot(BOT_TOKEN)
dp = Dispatcher()

# -------------------------
# ВСПОМОГАТЕЛЬНЫЕ ДАННЫЕ
# -------------------------

pending_reset = set()
pending_delete = {}

HELP_TEXT = (
    "📘 *Помощь по боту*\n\n"
    "💸 *Примеры записи расходов*\n"
    "• `потратил 450 еда`\n"
    "• `расход 120 такси`\n\n"
    "💰 *Пример записи доходов*\n"
    "• `доход 50000 зарплата`\n\n"
    "📊 *Проверка баланса*\n"
    "• `баланс`\n"
    "• `баланс за неделю`\n"
    "• `баланс (например) с 01.01 по 07.03`\n\n"
    "🧮 *Пример использования калькулятора*\n"
    "• `5 * (2 + 3)`\n\n"
    "🗑 *Удаление последней записи*\n"
    "• `удалить`\n\n"
    "🧹 *Сброс данных*\n"
    "• `/reset` или `сброс` (с подтверждением)\n\n"
    "📁 *Примеры экспорта истории записей*\n"
    "• `экспорт за месяц`\n"
    "• `экспорт (например) с 01.01.2026 по 07.03.2026`\n"
)

# -------------------------
# УДАЛЕНИЕ ОШИБКИ - ИСПРАВЛЕННАЯ ВЕРСИЯ
# -------------------------

@dp.message(lambda m: m.text and m.text.lower().strip() == "удалить")
async def delete_request(message: Message):
    user_id = message.from_user.id

    last = get_last_operation(user_id)
    if not last:
        await message.answer("🤷‍♂️ Записей пока нет")
        return


    op_id, amount, category, date, op_type = last
    pending_delete[user_id] = (op_id, op_type, amount, category, date)

    emoji = "💸" if op_type == "expense" else "💰"
    
    if isinstance(date, datetime):
        date_str = date.strftime("%d.%m.%Y %H:%M")
    else:
        date_str = str(date)

    await message.answer(
        f"⚠ *Удалить последнюю запись?*\n\n"
        f"{emoji} *{amount}* — {category}\n"
        f"📅 {date_str}\n\n"
        "Напиши:\n"
        "• *да* — подтвердить\n"
        "• *нет* — отменить",
        parse_mode="Markdown"
    )


@dp.message(lambda m: m.text and m.text.lower().strip() in {"да", "нет"})
async def delete_confirm(message: Message):
    user_id = message.from_user.id
    text = message.text.lower().strip()

    if user_id not in pending_delete:
        await message.answer("🤔 Нет активного запроса на удаление")
        return

    op_id, op_type, amount, category, date = pending_delete.pop(user_id)

    if text == "да":
        success = delete_operation(op_type, op_id)
        if success:
            await message.answer(f"🗑 Запись удалена:\n{amount} — {category}")
        else:
            await message.answer("❌ Ошибка при удалении записи")
    else:
        await message.answer("✅ Удаление отменено")


# -------------------------
# START / HELP
# -------------------------

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "👋 Привет! Я твой личный финансовый бот.\n\n"
        "Я умею учитывать доходы и расходы, "
        "показывать баланс за период и работать как калькулятор.\n\n"
        "👉 Напиши `помощь`, чтобы увидеть все команды.\n"
    )


@dp.message(Command("help"))
@dp.message(lambda m: m.text and m.text.lower().strip() == "помощь")
async def help_handler(message: Message):
    await message.answer(HELP_TEXT, parse_mode="Markdown")


# -------------------------
# RESET С ПОДТВЕРЖДЕНИЕМ
# -------------------------

@dp.message(Command("reset"))
@dp.message(lambda m: m.text and m.text.lower().strip() == "сброс")
async def reset_request(message: Message):
    user_id = message.from_user.id
    pending_reset.add(user_id)

    await message.answer(
        "⚠ *Ты уверен, что хочешь удалить ВСЕ данные?*\n\n"
        "👉 Напиши:\n"
        "• `сброс да` — подтвердить\n"
        "• `сброс нет` — отменить\n\n"
        "*Внимание:* Это действие необратимо!",
        parse_mode="Markdown",
    )


@dp.message(lambda m: m.text and m.text.lower().strip() in {"сброс да", "сброс нет"})
async def reset_confirm(message: Message):
    user_id = message.from_user.id
    text = message.text.lower().strip()

    if user_id not in pending_reset:
        await message.answer("🤔 Нет активного запроса на сброс")
        return

    pending_reset.remove(user_id)

    if text == "сброс да":
        reset_user_data(user_id)
        await message.answer("🧹 *Все данные удалены.*\nБаланс сброшен до 0.", parse_mode="Markdown")
    else:
        await message.answer("✅ Сброс отменён")


# -------------------------
# ОСНОВНОЙ ХЕНДЛЕР
# -------------------------

@dp.message()
async def handle_message(message: Message):
    if not message.text:
        return
        
    text = message.text.lower().strip()
    user_id = message.from_user.id

    # ---- РАСХОДЫ ----
    if "потратил" in text or "расход" in text:
        ops = parse_operations(text)

        if not ops:
            await message.answer("🤔 Не понял сумму или категорию")
            return

        responses = []
        for amount, category in ops:
            add_expense(user_id, amount, category)
            responses.append(f"• {amount} — {category}")

        await message.answer(
            "✅ *Расходы добавлены:*\n" + "\n".join(responses),
            parse_mode="Markdown"
        )
        return

    # ---- ДОХОДЫ ----
    if "доход" in text:
        ops = parse_operations(text)

        if not ops:
            await message.answer("🤔 Не понял сумму или категорию")
            return

        responses = []
        for amount, category in ops:
            add_income(user_id, amount, category)
            responses.append(f"• {amount} — {category}")

        await message.answer(
            "💰 *Доходы добавлены:*\n" + "\n".join(responses),
            parse_mode="Markdown"
        )
        return

    # ---- БАЛАНС ----
    if "баланс" in text:
        date_from, date_to = parse_balance_period(text)

        income = sum_table("incomes", user_id, date_from, date_to) or 0
        expense = sum_table("expenses", user_id, date_from, date_to) or 0
        total = income - expense

        # Форматируем даты для отображения
        date_from_str = date_from.strftime("%d.%m.%Y") if date_from else "все время"
        date_to_str = date_to.strftime("%d.%m.%Y") if date_to else "сейчас"

        await message.answer(
            f"📊 *Баланс*\n\n"
            f"📅 *Период:* {date_from_str} — {date_to_str}\n"
            f"💰 *Доходы:* {income}\n"
            f"💸 *Расходы:* {expense}\n"
            f"🧮 *Итого:* {total}",
            parse_mode="Markdown",
        )
        return

    # ---- ЭКСПОРТ CSV ----
    if text.startswith("экспорт"):
        date_from, date_to = parse_balance_period(text)

        income_file = export_table_to_csv("incomes", user_id, date_from, date_to)
        expense_file = export_table_to_csv("expenses", user_id, date_from, date_to)

        date_from_str = date_from.strftime("%d.%m.%Y") if date_from else "начала"
        date_to_str = date_to.strftime("%d.%m.%Y") if date_to else "сейчас"

        await message.answer(
            f"📁 *Экспорт данных*\n\n"
            f"📅 Период: {date_from_str} — {date_to_str}\n\n"
            f"Файлы готовы 👇"
        )

        await message.answer_document(
            FSInputFile(income_file),
            caption="💰 *Доходы*"
        )

        await message.answer_document(
            FSInputFile(expense_file),
            caption="💸 *Расходы*"
        )
        return

    # ---- КАЛЬКУЛЯТОР ----
    # Более безопасная проверка выражения
    calc_pattern = r'^[\d+\-*/().\s]+$'
    if re.match(calc_pattern, text):
        # Убираем пробелы для eval
        expr = text.replace(' ', '')
        try:
            # Безопасный eval только для математики
            result = eval(expr, {"__builtins__": None}, {})
            await message.answer(f"🧮 `{text}` = *{result}*", parse_mode="Markdown")
        except ZeroDivisionError:
            await message.answer("❌ Деление на ноль")
        except Exception:
            await message.answer("❌ Ошибка в выражении")
        return

    # ---- НЕ ПОНЯЛ ----
    await message.answer(
        "🤷 *Не понял сообщение.*\n\n"
        "Напиши `помощь` чтобы увидеть все команды.",
        parse_mode="Markdown"
    )


# -------------------------
# ENTRYPOINT
# -------------------------

async def main():
    init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
