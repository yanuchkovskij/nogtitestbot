from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from datetime import datetime
import calendar

# custom imports
from config import CHANNEL_ID, SCHEDULE_CHANNEL_ID, ADMIN_GROUP_ID
from keyboards import (
    get_main_menu, 
    get_subscription_kb, 
    get_calendar_kb, 
    get_time_slots_kb,
    get_cancel_fsm_kb,
    get_cancel_booking_kb,
    get_portfolio_kb
)
import database as db
import scheduler as sch

router = Router()

class BookingState(StatesGroup):
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_name = State()
    waiting_for_phone = State()

async def check_subscription(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        print(f"Error checking sub: {e}")
        return False

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Добро пожаловать к мастеру по наращиванию ресниц! 🌸\nВыберите действие в меню ниже:",
        reply_markup=get_main_menu()
    )

@router.message(F.text == "Прайсы")
async def show_prices(message: Message):
    text = "<b>Френч</b> — 1000₽\n<b>Квадрат</b> — 500₽"
    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "Портфолио")
async def show_portfolio(message: Message):
    await message.answer("Перейдите по ссылке ниже, чтобы посмотреть мои работы:", reply_markup=get_portfolio_kb())

@router.message(F.text == "Мои записи")
async def my_bookings(message: Message):
    booking = await db.get_user_booking(message.from_user.id)
    if not booking:
        await message.answer("У вас нет активных записей.")
        return
    
    _, _, date_str, time_str, _ = booking
    text = f"Ваша текущая запись:\n📅 Дата: {date_str}\n🕒 Время: {time_str}"
    await message.answer(text, reply_markup=get_cancel_booking_kb())

@router.callback_query(F.data == "cancel_my_booking")
async def cancel_my_booking(callback: CallbackQuery, bot: Bot):
    booking = await db.cancel_booking_by_user(callback.from_user.id)
    if not booking:
        await callback.answer("Запись не найдена или уже удалена.", show_alert=True)
        return
    
    _, _, _, _, job_id = booking
    sch.remove_job(job_id)
    
    await callback.message.edit_text("Ваша запись успешно отменена. Слот снова доступен.")
    await bot.send_message(ADMIN_GROUP_ID, f"Свободный слот! Пользователь отменил запись.")

@router.message(F.text == "📅 Записаться")
async def start_booking(message: Message, state: FSMContext, bot: Bot):
    if not await check_subscription(bot, message.from_user.id):
        await message.answer(
            "Для записи необходимо подписаться на канал",
            reply_markup=get_subscription_kb()
        )
        return
    
    # Check constraint: 1 active booking
    booking = await db.get_user_booking(message.from_user.id)
    if booking:
        await message.answer("У вас уже есть активная запись. Сначала отмените её.")
        return
    
    now = datetime.now()
    available_dates = await db.get_available_dates()
    
    await message.answer(
        "Выберите дату для записи:",
        reply_markup=get_calendar_kb(now.year, now.month, available_dates)
    )
    await state.set_state(BookingState.waiting_for_date)
    await state.update_data(current_year=now.year, current_month=now.month)

@router.callback_query(F.data == "check_sub")
async def callback_check_sub(callback: CallbackQuery, bot: Bot):
    if await check_subscription(bot, callback.from_user.id):
        await callback.message.edit_text("Спасибо за подписку! Теперь вы можете записаться.\nНажмите '📅 Записаться' еще раз.")
    else:
        await callback.answer("Вы еще не подписались на канал.", show_alert=True)

@router.callback_query(BookingState.waiting_for_date, F.data.startswith("cal_"))
async def process_calendar_nav(callback: CallbackQuery, state: FSMContext):
    _, year, month = callback.data.split("_")
    year, month = int(year), int(month)
    await state.update_data(current_year=year, current_month=month)
    available_dates = await db.get_available_dates()
    await callback.message.edit_reply_markup(reply_markup=get_calendar_kb(year, month, available_dates))
    await callback.answer()

@router.callback_query(BookingState.waiting_for_date, F.data == "ignore")
async def process_calendar_ignore(callback: CallbackQuery):
    await callback.answer()

@router.callback_query(BookingState.waiting_for_date, F.data.startswith("date_"))
async def process_date_selection(callback: CallbackQuery, state: FSMContext):
    date_str = callback.data.split("_")[1]
    slots = await db.get_available_times(date_str)
    
    if not slots:
        await callback.answer("На эту дату больше нет свободных мест.", show_alert=True)
        return
    
    await state.update_data(selected_date=date_str)
    await callback.message.edit_text(
        f"Выбрана дата: {date_str}\nТеперь выберите время:",
        reply_markup=get_time_slots_kb(slots)
    )
    await state.set_state(BookingState.waiting_for_time)

@router.callback_query(BookingState.waiting_for_time, F.data == "back_to_dates")
async def back_to_dates(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    year = data.get("current_year", datetime.now().year)
    month = data.get("current_month", datetime.now().month)
    available_dates = await db.get_available_dates()
    
    await callback.message.edit_text(
        "Выберите дату для записи:",
        reply_markup=get_calendar_kb(year, month, available_dates)
    )
    await state.set_state(BookingState.waiting_for_date)

@router.callback_query(BookingState.waiting_for_time, F.data.startswith("time_"))
async def process_time_selection(callback: CallbackQuery, state: FSMContext):
    slot_id = int(callback.data.split("_")[1])
    slot = await db.get_slot(slot_id)
    if not slot or slot[3] == 1:
        await callback.answer("Этот слот уже занят, выберите другой.", show_alert=True)
        return
        
    await state.update_data(selected_slot_id=slot_id, time_str=slot[2])
    await callback.message.edit_text("Отлично! Введите ваше имя:", reply_markup=get_cancel_fsm_kb())
    await state.set_state(BookingState.waiting_for_name)

@router.message(BookingState.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Теперь введите ваш номер телефона (в любом формате):", reply_markup=get_cancel_fsm_kb())
    await state.set_state(BookingState.waiting_for_phone)

@router.message(BookingState.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    date_str = user_data["selected_date"]
    time_str = user_data["time_str"]
    slot_id = user_data["selected_slot_id"]
    name = user_data["name"]
    phone = message.text
    user_id = message.from_user.id
    
    # Check if slot is still available
    slot = await db.get_slot(slot_id)
    if not slot or slot[3] == 1:
        await message.answer("К сожалению, кто-то успел занять этот слот перед вами. Начните сначала: /start")
        await state.clear()
        return

    # Save booking to db
    # schedule job
    job_id = sch.schedule_reminder(bot, user_id, date_str, time_str)
    
    await db.book_slot(user_id, slot_id, name, phone, job_id)
    
    success_text = f"🎉 Спасибо, {name}! Вы успешно записаны.\n📅 Дата: {date_str}\n🕒 Время: {time_str}\n📞 Телефон: {phone}"
    await message.answer(success_text)
    
    # Alert admin
    try:
        await bot.send_message(
            ADMIN_GROUP_ID, 
            f"🔔 Новая запись!\n👤 Имя: {name}\n📞 Тел: {phone}\n📅 Дата: {date_str} {time_str}"
        )
    except:
        pass
    
    # Post to channel
    try:
        await bot.send_message(
            SCHEDULE_CHANNEL_ID,
            f"💅 Слот занят: {date_str} в {time_str}"
        )
    except:
        pass
    
    await state.clear()

@router.callback_query(F.data == "cancel_fsm")
async def cancel_fsm_flows(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Действие отменено.")

