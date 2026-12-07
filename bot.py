"""Бот для заказов шаурмы. pip install aiogram

Переменные окружения:
  BOT_TOKEN      — токен от @BotFather
  WEBAPP_URL     — HTTPS-адрес, где лежит index.html
  ADMIN_CHAT_ID  — id чата/пользователя, куда приходят заказы
"""
import asyncio, html, json, os, time

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, WebAppInfo

BOT_TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ["WEBAPP_URL"]
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"])

DELIVERY_FEE, FREE_FROM = 100, 700
# Цены берём с сервера, а не из мини-аппа: клиенту доверять нельзя.
MENU = {
    "cls": ("Классическая", 280), "chz": ("Сырная", 320), "bef": ("Говядина", 350),
    "chi": ("Острая", 310), "fal": ("Фалафель", 270), "fry": ("Картофель фри", 150),
    "sg": ("Чесночный соус", 40), "sc": ("Сырный соус", 40),
    "mrs": ("Морс", 100), "ayr": ("Айран", 110), "col": ("Кола", 120),
}

bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()


@dp.message(CommandStart())
async def start(m: Message):
    kb = ReplyKeyboardMarkup(
        # sendData() работает только если мини-апп открыт с кнопки reply-клавиатуры
        keyboard=[[KeyboardButton(text="🌯 Заказать шаурму", web_app=WebAppInfo(url=WEBAPP_URL))]],
        resize_keyboard=True,
    )
    await m.answer("Привет! Жми кнопку ниже и собирай заказ 👇", reply_markup=kb)


@dp.message(F.web_app_data)
async def order(m: Message):
    try:
        data = json.loads(m.web_app_data.data)
        lines, total = [], 0
        for it in data["items"]:
            name, price = MENU[it["id"]]
            q = max(1, min(int(it["qty"]), 50))
            total += price * q
            lines.append(f"• {name} × {q} — {price * q} ₽")
        delivery = data["mode"] == "delivery"
        fee = DELIVERY_FEE if delivery and total < FREE_FROM else 0
    except (KeyError, ValueError, TypeError):
        await m.answer("Не получилось разобрать заказ, попробуйте ещё раз.")
        return

    esc = lambda s: html.escape(str(s))
    num = int(time.time()) % 100000
    user = m.from_user
    text = (
        f"<b>Заказ №{num}</b>\n" + "\n".join(lines) +
        f"\n\nДоставка: {fee} ₽\n<b>Итого: {total + fee} ₽</b> ({esc(data.get('pay', ''))})\n\n"
        + (f"Адрес: {esc(data.get('address'))}\n" if delivery else "Самовывоз\n")
        + f"Телефон: {esc(data.get('phone'))}\n"
        + (f"Комментарий: {esc(data['note'])}\n" if data.get("note") else "")
        + f"\nОт: {esc(user.full_name)}" + (f" (@{user.username})" if user.username else "")
    )
    await bot.send_message(ADMIN_CHAT_ID, text)
    await m.answer(f"✅ Заказ №{num} принят! Сумма: {total + fee} ₽. Скоро свяжемся.")


if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
