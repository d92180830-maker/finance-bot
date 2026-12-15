import os
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import os

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")
    def log_message(self, *a):
        pass

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), H).serve_forever()

threading.Thread(target=run_server, daemon=True).start()

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("finance.db")
cur = conn.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS ops (user_id INTEGER, type TEXT, amount REAL, category TEXT)")
conn.commit()

kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="➕ Расход"), KeyboardButton(text="💰 Доход")],
    [KeyboardButton(text="📊 Баланс"), KeyboardButton(text="📋 История")]
], resize_keyboard=True)

@dp.message(Command("start"))
async def start(m: types.Message):
    await m.answer("Привет! Я бот финансов 💸\n\nНапиши так:\n500 еда - расход\n1000 зарплата - доход\n\nИли жми кнопки ниже.", reply_markup=kb, parse_mode="Markdown")

@dp.message(F.text == "📊 Баланс")
async def balance(m: types.Message):
    cur.execute("SELECT type, SUM(amount) FROM ops WHERE user_id=? GROUP BY type", (m.from_user.id,))
    d = dict(cur.fetchall())
    income = d.get("income", 0) or 0
    expense = d.get("expense", 0) or 0
    await m.answer(f"💰 Доход: {income}\n💸 Расход: {expense}\n📊 Баланс: {income - expense}")

@dp.message(F.text == "📋 История")
async def history(m: types.Message):
    cur.execute("SELECT type, amount, category FROM ops WHERE user_id=? ORDER BY rowid DESC LIMIT 10", (m.from_user.id,))
    rows = cur.fetchall()
    if not rows:
        await m.answer("Пока пусто")
        return
    txt = "\n".join([f"{'➕' if r[0]=='income' else '➖'} {r[1]} - {r[2]}" for r in rows])
    await m.answer(txt)

@dp.message(F.text == "➕ Расход")
async def ask_expense(m: types.Message):
    await m.answer("Напиши расход так: 500 еда")

@dp.message(F.text == "💰 Доход")
async def ask_income(m: types.Message):
    await m.answer("Напиши доход так: 1000 зарплата")

@dp.message(F.text)
async def add(m: types.Message):
    try:
        parts = m.text.split(maxsplit=1)
        amount = float(parts[0])
        category = parts[1] if len(parts) > 1 else "без категории"
        # если первое слово не число - пропускаем
    except:
        await m.answer("Напиши так: 500 еда")
        return
    # По умолчанию считаем расходом, доход - если категория зарплата/доход
    typ = "income" if category.lower() in ["зарплата", "доход", "зарплата "] else "expense"
    cur.execute("INSERT INTO ops VALUES (?,?,?,?)", (m.from_user.id, typ, amount, category))
    conn.commit()
    await m.answer(f"✅ Записал: {amount} - {category}")

import asyncio
asyncio.run(dp.start_polling(bot))
