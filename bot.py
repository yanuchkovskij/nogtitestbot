import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

import config
import database as db
import scheduler as sch
from handlers import user, admin

logging.basicConfig(level=logging.INFO)

async def restore_jobs(bot: Bot):
    jobs = await db.get_active_jobs()
    count = 0
    for job in jobs:
        user_id, date_str, time_str, job_id = job
        # Schedule reminder will internally check if time has passed
        new_job_id = sch.schedule_reminder(bot, user_id, date_str, time_str)
        if new_job_id:
            count += 1
            # Update DB with new job_id if we successfully scheduled
            if new_job_id != job_id:
                import aiosqlite
                async with aiosqlite.connect(config.DB_NAME) as conn:
                    await conn.execute("UPDATE bookings SET job_id = ? WHERE job_id = ?", (new_job_id, job_id))
                    await conn.commit()
    logging.info(f"Restored {count} active reminder jobs.")

async def main():
    # Initialize Database
    await db.init_db()

    # Initialize bot and dispatcher
    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Register routers (order matters: admin first if overlapping, though we used distinct commands)
    dp.include_router(admin.router)
    dp.include_router(user.router)

    # Start APScheduler
    sch.scheduler.start()
    
    # Restore active reminder jobs from Database
    await restore_jobs(bot)

    logging.info("Bot is starting...")
    # Skip updates to avoid processing old messages while the bot was offline
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped gracefully.")
