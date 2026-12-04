import asyncio
import logging
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

TOKEN = "9158418261:AAGHHf2XR89AnsVAs55cwv0HtGa_h0s_BGs"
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
    await message.answer("👋 Здорово, Вано! Это твой личный склад аккаунтов Black Russia.\nВыбирай действие снизу:", reply_markup=main_kb())

@dp.callback_query(F.data == "add_acc")
async def start_add(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddAccount.server)
    await callback.message.edit_text("📝 Шаг 1/8: Введи Сервер (например: Tashkent, Tambov, Pskov):")
    await callback.answer()

@dp.message(AddAccount.server)
async def process_server(message: Message, state: FSMContext):
    await state.update_data(server=message.text.strip())
    await state.set_state(AddAccount.nickname)
    await message.answer("📝 Шаг 2/8: Введи Никнейм (например: Ivan_Ivanov):")

@dp.message(AddAccount.nickname)
async def process_nickname(message: Message, state: FSMContext):
    await state.update_data(nickname=message.text.strip())
    await state.set_state(AddAccount.password)
    await message.answer("📝 Шаг 3/8: Введи Пароль от аккаунта:")

@dp.message(AddAccount.password)
async def process_password(message: Message, state: FSMContext):
    await state.update_data(password=message.text.strip())
    await state.set_state(AddAccount.lvl)
    await message.answer("📝 Шаг 4/8: Введи Уровень (LVL) (например: 4):")

@dp.message(AddAccount.lvl)
async def process_lvl(message: Message, state: FSMContext):
    await state.update_data(lvl=message.text.strip())
    await state.set_state(AddAccount.balance)
    await message.answer("📝 Шаг 5/8: Введи Баланс виртов (например: 1.2кк или 50к):")

@dp.message(AddAccount.balance)
async def process_balance(message: Message, state: FSMContext):
    await state.update_data(balance=message.text.strip())
    await state.set_state(AddAccount.reg_place)
    await message.answer("📝 Шаг 6/8: Введи Место регистрации (город/область):")

@dp.message(AddAccount.reg_place)
async def process_reg_place(message: Message, state: FSMContext):
    await state.update_data(reg_place=message.text.strip())
    await state.set_state(AddAccount.provider)
    await message.answer("📝 Шаг 7/8: Введи Провайдера при регистрации (МТС, Теле2):")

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
    await message.answer(f"✅ Аккаунт {data['nickname']} успешно сохранён на склад!", reply_markup=main_kb())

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
        await callback.message.edit_text("📭 На складе пусто! Все аккаунты проданы или ещё не добавлены.", reply_markup=kb)
        await callback.answer()
        return
    buttons = []
    for row in rows:
        acc_id, srv, nick = row
        buttons.append([InlineKeyboardButton(text=f"🎮 [{srv}] {nick}", callback_data=f"view_{acc_id}")])
    buttons.append([InlineKeyboardButton(text="➕ Добавить ещё", callback_data="add_acc")])
    buttons.append([InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_main")])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("📦 Выбери аккаунт, чтобы забрать данные для выдачи:", reply_markup=kb)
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
        await callback.answer("Аккаунт уже продан или удалён!", show_alert=True)
        await list_accounts(callback)
        return
    srv, nick, pwd, lvl, bal, reg, prov, car = row
    text = f"📦 Данные аккаунта для выдачи:\n\n🌐 Сервер: {srv}\n👤 Логин / Ник: {nick}\n🔑 Пароль: {pwd}\n⭐ Уровень: {lvl}\n💰 Баланс: {bal}\n🚗 Машина: {car}\n\n📍 Регистрационные данные:\n🏙 Город: {reg}\n📡 Провайдер: {prov}\n\n*(Нажми на ник или пароль, чтобы быстро скопировать)*"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Продан (Удалить со склада навсегда)", callback_data=f"del_{acc_id}")],
        [InlineKeyboardButton(text="◀️ Назад к списку аккаунтов", callback_data="list_acc")]
    ])
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("del_"))
async def delete_acc(callback: CallbackQuery):
    acc_id = int(callback.data.split("_")[1])
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM accounts WHERE id = ?", (acc_id,))
    conn.commit()
    conn.close()
    await callback.answer("💥 Аккаунт продан и моментально стёрт из базы!", show_alert=True)
    await list_accounts(callback)

@dp.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("👋 Меню склада аккаунтов. Что делаем?", reply_markup=main_kb())
    await callback.answer()

async def main():
    print("Бот склада успешно запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
