from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import asyncio
from aiogram import Bot

scheduler = AsyncIOScheduler(timezone='Europe/Moscow')

async def send_reminder(bot: Bot, user_id: int, time_str: str):
    text = f"Напоминаем, что вы записаны на наращивание ресниц завтра в {time_str}. Ждём вас 💅"
    try:
        await bot.send_message(chat_id=user_id, text=text)
    except Exception as e:
        print(f"Failed to send reminder to {user_id}: {e}")

def schedule_reminder(bot: Bot, user_id: int, date_str: str, time_str: str):
    # Parse date and time
    dt_str = f"{date_str} {time_str}"
    try:
        appointment_time = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    except ValueError:
        return None
        
    reminder_time = appointment_time - timedelta(hours=24)
    now = datetime.now()
    
    if reminder_time > now:
        job = scheduler.add_job(
            send_reminder, 
            'date', 
            run_date=reminder_time, 
            kwargs={'bot': bot, 'user_id': user_id, 'time_str': time_str}
        )
        return job.id
    return None

def remove_job(job_id: str):
    if job_id and scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
