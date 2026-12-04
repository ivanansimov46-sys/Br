import asyncio
import logging
import sqlite3
from aiohttp import web
from cryptography.fernet import Fernet
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

# --- ТОКЕН И КЛЮЧ ВНУТРИ КОДА ---
TOKEN = "8677596208:AAGG3LYj_1L_vtLv4Xi30pOjzx4bsDgKTM8"
FERNET_KEY = "X8mP2vN5qR9wT4yU7iL1kJ3hG6fD0sA2cB5vN8mQ4wE="
PORT = 10000

fernet = Fernet(FERNET_KEY.encode())
logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

def init_db():
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    server TEXT,
    nickname TEXT,
    password TEXT,
    lvl TEXT,
    balance TEXT,
    reg_place TEXT,
    provider TEXT,
    car TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

class AddAccount(StatesGroup):
    server = State()
    nickname = State()
    password = State()
    lvl = State()
    balance = State()
    reg_place = State()
    provider = State()
    car = State()

def main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Получить аккаунт (Склад)", callback_data="list_acc")],
        [InlineKeyboardButton(text="➕ Добавить аккаунт", callback_data="add_acc")]
    ])

@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("👋 Здорово! Это твой личный склад аккаунтов Black Russia.\nВыбирай действие:", reply_markup=main_kb())

@dp.callback_query(F.data == "add_acc")
async def start_add(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddAccount.server)
    await callback.message.edit_text("📝 Шаг 1/8: Введи Сервер (например: Tashkent):")
    await callback.answer()

@dp.message(AddAccount.server)
async def process_server(message: Message, state: FSMContext):
    await state.update_data(server=message.text.strip())
    await state.set_state(AddAccount.nickname)
    await message.answer("📝 Шаг 2/8: Введи Никнейм:")

@dp.message(AddAccount.nickname)
async def process_nickname(message: Message, state: FSMContext):
    await state.update_data(nickname=message.text.strip())
    await state.set_state(AddAccount.password)
    await message.answer("📝 Шаг 3/8: Введи Пароль от аккаунта:")

@dp.message(AddAccount.password)
async def process_password(message: Message, state: FSMContext):
    encrypted_pwd = fernet.encrypt(message.text.strip().encode()).decode()
    await state.update_data(password=encrypted_pwd)
    await state.set_state(AddAccount.lvl)
    await message.answer("📝 Шаг 4/8: Введи Уровень (LVL):")

@dp.message(AddAccount.lvl)
async def process_lvl(message: Message, state: FSMContext):
    await state.update_data(lvl=message.text.strip())
    await state.set_state(AddAccount.balance)
    await message.answer("📝 Шаг 5/8: Введи Баланс (например: 1.2кк):")

@dp.message(AddAccount.balance)
async def process_balance(message: Message, state: FSMContext):
    await state.update_data(balance=message.text.strip())
    await state.set_state(AddAccount.reg_place)
    await message.answer("📝 Шаг 6/8: Введи Место регистрации:")

@dp.message(AddAccount.reg_place)
async def process_reg_place(message: Message, state: FSMContext):
    await state.update_data(reg_place=message.text.strip())
    await state.set_state(AddAccount.provider)
    await message.answer("📝 Шаг 7/8: Введи Провайдера:")

@dp.message(AddAccount.provider)
async def process_provider(message: Message, state: FSMContext):
    await state.update_data(provider=message.text.strip())
    await state.set_state(AddAccount.car)
    await message.answer("📝 Шаг 8/8: Введи Машину/Имущество (или напиши «Нет»):")

@dp.message(AddAccount.car)
async def process_car(message: Message, state: FSMContext):
    await state.update_data(car=message.text.strip())
    data = await state.get_data()
    await state.clear()
    
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO accounts (server, nickname, password, lvl, balance, reg_place, provider, car) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                (data['server'], data['nickname'], data['password'], data['lvl'], data['balance'], data['reg_place'], data['provider'], data['car']))
    conn.commit()
    conn.close()
    await message.answer(f"✅ Аккаунт {data['nickname']} сохранён (пароль зашифрован)!", reply_markup=main_kb())

@dp.callback_query(F.data == "list_acc")
async def list_accounts(callback: CallbackQuery):
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("SELECT id, server, nickname FROM accounts")
    rows = cur.fetchall()
    conn.close()
    
    if not rows:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить первый аккаунт", callback_data="add_acc")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="back_main")]
        ])
        await callback.message.edit_text("📭 На складе пусто!", reply_markup=kb)
        await callback.answer()
        return
        
    buttons = []
    for row in rows:
        acc_id, srv, nick = row
        buttons.append([InlineKeyboardButton(text=f"🎮 [{srv}] {nick}", callback_data=f"view_{acc_id}")])
    buttons.append([InlineKeyboardButton(text="➕ Добавить ещё", callback_data="add_acc")])
    buttons.append([InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_main")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("📦 Выбери аккаунт:", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("view_"))
async def view_acc(callback: CallbackQuery):
    acc_id = int(callback.data.split("_")[1])
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("SELECT server, nickname, password, lvl, balance, reg_place, provider, car FROM accounts WHERE id = ?", (acc_id,))
    row = cur.fetchone()
    conn.close()
    
    if not row:
        await callback.answer("Аккаунт удалён!", show_alert=True)
        await list_accounts(callback)
        return
        
    srv, nick, enc_pwd, lvl, bal, reg, prov, car = row
    
    try:
        pwd = fernet.decrypt(enc_pwd.encode()).decode()
    except Exception:
        pwd = "Ошибка расшифровки"

    text = f"📦 Данные аккаунта:\n\n🌐 Сервер: {srv}\n👤 Ник: {nick}\n🔑 Пароль: {pwd}\n⭐ Уровень: {lvl}\n💰 Баланс: {bal}\n🚗 Машина: {car}\n\n📍 Регистрация:\n🏙 Город: {reg}\n📡 Провайдер: {prov}"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Продан (Удалить)", callback_data=f"del_{acc_id}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="list_acc")]
    ])
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("del_"))
async def delete_acc(callback: CallbackQuery):
    acc_id = int(callback.data.split("_")[1])
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM accounts WHERE id = ?", (acc_id,))
    conn.commit()
    conn.close()
    await callback.answer("💥 Аккаунт удалён!", show_alert=True)
    await list_accounts(callback)

@dp.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("👋 Меню склада:", reply_markup=main_kb())
    await callback.answer()

async def handle(request):
    return web.Response(text="Bot is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', PORT)
    await site.start()

async def main():
    asyncio.create_task(start_web_server())
    print("Бот склада запущен с шифрованием!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
