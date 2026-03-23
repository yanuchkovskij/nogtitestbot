from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from config import ADMIN_GROUP_ID
from keyboards import get_admin_main_kb, get_admin_cancel_kb
import database as db
import scheduler as sch

router = Router()

class AdminState(StatesGroup):
    waiting_for_add_date = State()
    waiting_for_add_time = State()
    waiting_for_remove_date = State()
    waiting_for_view_date = State()
    waiting_for_close_date = State()
    waiting_for_cancel_id = State()

# New check function based on chat_id
def is_admin_group(chat_id: int) -> bool:
    return chat_id == ADMIN_GROUP_ID

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    # Check message.chat.id
    if not is_admin_group(message.chat.id):
        return
    await state.clear()
    await message.answer("Панель администратора:", reply_markup=get_admin_main_kb())

@router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    # Check callback.message.chat.id
    if not is_admin_group(callback.message.chat.id):
        return
    await state.clear()
    await callback.message.edit_text("Действие отменено.", reply_markup=get_admin_main_kb())

# --- Add slots ---
@router.callback_query(F.data == "admin_add_schedule")
async def admin_add_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin_group(callback.message.chat.id): return
    await callback.message.edit_text(
        "Введите дату для добавления слотов в формате YYYY-MM-DD:",
        reply_markup=get_admin_cancel_kb()
    )
    await state.set_state(AdminState.waiting_for_add_date)

@router.message(AdminState.waiting_for_add_date)
async def admin_add_date(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    date_str = message.text.strip()
    await state.update_data(add_date=date_str)
    await message.answer(
        "Теперь введите время слотов через запятую (например: 10:00, 12:00, 14:00):",
        reply_markup=get_admin_cancel_kb()
    )
    await state.set_state(AdminState.waiting_for_add_time)

@router.message(AdminState.waiting_for_add_time)
async def admin_add_time(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    data = await state.get_data()
    date_str = data["add_date"]
    times = [t.strip() for t in message.text.split(",") if t.strip()]
    
    for t in times:
        await db.add_slot(date_str, t)
        
    await message.answer(f"Добавлены слоты на {date_str}: {', '.join(times)}", reply_markup=get_admin_main_kb())
    await state.clear()

# --- Remove slots ---
@router.callback_query(F.data == "admin_remove_slots")
async def admin_rem_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin_group(callback.message.chat.id): return
    await callback.message.edit_text(
        "Введите дату, на которую нужно удалить СВОБОДНЫЕ слоты (YYYY-MM-DD):",
        reply_markup=get_admin_cancel_kb()
    )
    await state.set_state(AdminState.waiting_for_remove_date)

@router.message(AdminState.waiting_for_remove_date)
async def admin_rem_date(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    date_str = message.text.strip()
    slots = await db.get_available_times(date_str)
    if not slots:
        await message.answer("Нет свободных слотов на эту дату.", reply_markup=get_admin_main_kb())
        await state.clear()
        return
        
    for slot in slots:
        await db.remove_slot(slot[0])
        
    await message.answer(f"Все свободные слоты на {date_str} удалены.", reply_markup=get_admin_main_kb())
    await state.clear()

# --- Close day ---
@router.callback_query(F.data == "admin_close_day")
async def admin_close_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin_group(callback.message.chat.id): return
    await callback.message.edit_text(
        "Введите дату для закрытия дня (YYYY-MM-DD). Это удалит все СВОБОДНЫЕ слоты:",
        reply_markup=get_admin_cancel_kb()
    )
    await state.set_state(AdminState.waiting_for_close_date)

@router.message(AdminState.waiting_for_close_date)
async def admin_close_date(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    date_str = message.text.strip()
    slots = await db.get_available_times(date_str)
    count = 0
    for slot in slots:
        await db.remove_slot(slot[0])
        count += 1
        
    await message.answer(f"День {date_str} закрыт. Удалено {count} свободных слотов.", reply_markup=get_admin_main_kb())
    await state.clear()

# --- Cancel Client Booking ---
@router.callback_query(F.data == "admin_cancel_client")
async def admin_cancel_client_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin_group(callback.message.chat.id): return
    bookings = await db.get_all_bookings()
    if not bookings:
        await callback.message.edit_text("Нет активных записей.", reply_markup=get_admin_main_kb())
        return
        
    text = "Активные записи:\n"
    for b in bookings:
        b_id, u_id, name, phone, date, time, job_id = b
        text += f"ID: {b_id} | {date} {time} | {name} ({phone})\n"
        
    text += "\nВведите ID записи для отмены:"
    await callback.message.edit_text(text, reply_markup=get_admin_cancel_kb())
    await state.set_state(AdminState.waiting_for_cancel_id)

@router.message(AdminState.waiting_for_cancel_id)
async def admin_cancel_client_id(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    try:
        booking_id = int(message.text.strip())
    except ValueError:
        await message.answer("ID должен быть числом.", reply_markup=get_admin_main_kb())
        await state.clear()
        return
        
    job_id = await db.cancel_booking_by_id(booking_id)
    if job_id:
        sch.remove_job(job_id)
        await message.answer(f"Запись ID {booking_id} отменена.", reply_markup=get_admin_main_kb())
    else:
        await message.answer("Запись с таким ID не найдена.", reply_markup=get_admin_main_kb())
    await state.clear()

# --- View Schedule ---
@router.callback_query(F.data == "admin_view_schedule")
async def admin_view_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin_group(callback.message.chat.id): return
    await callback.message.edit_text(
        "Введите дату для просмотра расписания (YYYY-MM-DD):",
        reply_markup=get_admin_cancel_kb()
    )
    await state.set_state(AdminState.waiting_for_view_date)

@router.message(AdminState.waiting_for_view_date)
async def admin_view_date(message: Message, state: FSMContext):
    if not is_admin_group(message.chat.id): return
    date_str = message.text.strip()
    schedule = await db.get_schedule_for_date(date_str)
    
    if not schedule:
        await message.answer(f"На {date_str} расписание пусто.", reply_markup=get_admin_main_kb())
        await state.clear()
        return
        
    text = f"Расписание на {date_str}:\n\n"
    for row in schedule:
        time_str, name, phone = row
        if name:
            text += f"🕒 {time_str} - 👤 {name} (📞 {phone})\n"
        else:
            text += f"🕒 {time_str} - Свободно\n"
            
    await message.answer(text, reply_markup=get_admin_main_kb())
    await state.clear()
