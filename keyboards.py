from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import CHANNEL_LINK
from datetime import datetime
import calendar

# -- Main Menu --
def get_main_menu():
    kb = [
        [KeyboardButton(text="📅 Записаться")],
        [KeyboardButton(text="Прайсы"), KeyboardButton(text="Портфолио")],
        [KeyboardButton(text="Мои записи")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

# -- Subscription --
def get_subscription_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="Подписаться", url=CHANNEL_LINK)
    builder.button(text="Проверить подписку", callback_data="check_sub")
    builder.adjust(1)
    return builder.as_markup()

# -- Cancel User Booking --
def get_cancel_booking_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить запись", callback_data="cancel_my_booking")
    return builder.as_markup()

# -- Inline Calendar --
def get_calendar_kb(year: int, month: int, available_dates: list):
    builder = InlineKeyboardBuilder()
    
    # Month/Year header
    month_names = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", 
                   "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
    builder.row(InlineKeyboardButton(text=f"{month_names[month-1]} {year}", callback_data="ignore"))
    
    # Days of week
    week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    builder.row(*[InlineKeyboardButton(text=day, callback_data="ignore") for day in week_days])
    
    cal = calendar.monthcalendar(year, month)
    
    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                if date_str in available_dates:
                    row.append(InlineKeyboardButton(text=str(day), callback_data=f"date_{date_str}"))
                else:
                    row.append(InlineKeyboardButton(text="·", callback_data="ignore"))
        builder.row(*row)
    
    # Navigation
    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)
    builder.row(
        InlineKeyboardButton(text="◀️", callback_data=f"cal_{prev_year}_{prev_month}"),
        InlineKeyboardButton(text="Отмена", callback_data="cancel_fsm"),
        InlineKeyboardButton(text="▶️", callback_data=f"cal_{next_year}_{next_month}")
    )
    return builder.as_markup()

# -- Time slots --
def get_time_slots_kb(slots: list):
    builder = InlineKeyboardBuilder()
    for slot in slots:
        slot_id, time_str = slot
        builder.button(text=time_str, callback_data=f"time_{slot_id}")
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="Назад к датам", callback_data="back_to_dates"))
    return builder.as_markup()

# -- Cancel FSM --
def get_cancel_fsm_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="Отменить запись", callback_data="cancel_fsm")
    return builder.as_markup()

# -- Portfolio --
def get_portfolio_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="Смотреть портфолио", url="https://ru.pinterest.com/crystalwithluv/_created/")
    return builder.as_markup()

# -- Admin Panel --
def get_admin_main_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="Добавить расписание/слоты", callback_data="admin_add_schedule")
    builder.button(text="Удалить слоты", callback_data="admin_remove_slots")
    builder.button(text="Просмотр расписания", callback_data="admin_view_schedule")
    builder.button(text="Закрыть день", callback_data="admin_close_day")
    builder.button(text="Отменить запись клиента", callback_data="admin_cancel_client")
    builder.adjust(1)
    return builder.as_markup()

def get_admin_cancel_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="Отмена", callback_data="admin_cancel")
    return builder.as_markup()
