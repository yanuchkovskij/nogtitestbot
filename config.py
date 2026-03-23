import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
ADMIN_GROUP_ID = int(os.getenv("ADMIN_GROUP_ID", "-1000000000000"))
CHANNEL_ID = os.getenv("CHANNEL_ID", "-1001234567890")
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "https://t.me/your_channel")
SCHEDULE_CHANNEL_ID = os.getenv("SCHEDULE_CHANNEL_ID", "-1001234567890")
DB_NAME = "beauty_bot.db"
