import aiosqlite
from config import DB_NAME

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                is_booked INTEGER DEFAULT 0
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                slot_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                job_id TEXT,
                FOREIGN KEY (slot_id) REFERENCES slots(id)
            )
        ''')
        await db.commit()

async def get_available_dates():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT DISTINCT date FROM slots WHERE is_booked = 0 ORDER BY date') as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def get_available_times(date: str):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT id, time FROM slots WHERE date = ? AND is_booked = 0 ORDER BY time', (date,)) as cursor:
            return await cursor.fetchall()

async def get_slot(slot_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT id, date, time, is_booked FROM slots WHERE id = ?', (slot_id,)) as cursor:
            return await cursor.fetchone()

async def add_slot(date: str, time: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('INSERT INTO slots (date, time) VALUES (?, ?)', (date, time))
        await db.commit()

async def remove_slot(slot_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('DELETE FROM slots WHERE id = ?', (slot_id,))
        await db.commit()

async def book_slot(user_id: int, slot_id: int, name: str, phone: str, job_id: str = None):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('UPDATE slots SET is_booked = 1 WHERE id = ?', (slot_id,))
        await db.execute('INSERT INTO bookings (user_id, slot_id, name, phone, job_id) VALUES (?, ?, ?, ?, ?)', 
                         (user_id, slot_id, name, phone, job_id))
        await db.commit()

async def get_user_booking(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('''
            SELECT b.id, b.slot_id, s.date, s.time, b.job_id 
            FROM bookings b 
            JOIN slots s ON b.slot_id = s.id 
            WHERE b.user_id = ?
        ''', (user_id,)) as cursor:
            return await cursor.fetchone()

async def cancel_booking_by_user(user_id: int):
    booking = await get_user_booking(user_id)
    if not booking:
        return None
    
    booking_id, slot_id, date, time, job_id = booking
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('UPDATE slots SET is_booked = 0 WHERE id = ?', (slot_id,))
        await db.execute('DELETE FROM bookings WHERE id = ?', (booking_id,))
        await db.commit()
    return booking

async def get_all_bookings():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('''
            SELECT b.id, b.user_id, b.name, b.phone, s.date, s.time, b.job_id
            FROM bookings b
            JOIN slots s ON b.slot_id = s.id
            ORDER BY s.date, s.time
        ''') as cursor:
            return await cursor.fetchall()
            
async def cancel_booking_by_id(booking_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('SELECT slot_id, job_id FROM bookings WHERE id = ?', (booking_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            slot_id, job_id = row
        await db.execute('UPDATE slots SET is_booked = 0 WHERE id = ?', (slot_id,))
        await db.execute('DELETE FROM bookings WHERE id = ?', (booking_id,))
        await db.commit()
        return job_id
        
async def get_active_jobs():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('''
            SELECT b.user_id, s.date, s.time, b.job_id
            FROM bookings b
            JOIN slots s ON b.slot_id = s.id
            WHERE b.job_id IS NOT NULL
        ''') as cursor:
            return await cursor.fetchall()

async def get_schedule_for_date(date: str):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute('''
            SELECT s.time, b.name, b.phone
            FROM slots s
            LEFT JOIN bookings b ON s.id = b.slot_id
            WHERE s.date = ?
            ORDER BY s.time
        ''', (date,)) as cursor:
            return await cursor.fetchall()
