import os
from dotenv import load_dotenv

load_dotenv()

BB_SERVER_URL = os.getenv("BB_SERVER_URL", "http://localhost:1234")
BB_PASSWORD = os.getenv("BB_PASSWORD", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

RELEVANCE_THRESHOLD = int(os.getenv("RELEVANCE_THRESHOLD", "5"))

USER_CONTEXT = os.getenv(
    "USER_CONTEXT",
    "I'm a software engineer. Respond to messages from friends, family, "
    "and coworkers. Ignore spam, promotions, and unknown marketing texts. "
    "Keep replies casual and friendly.",
)

DATABASE_PATH = os.getenv("DATABASE_PATH", "imessenger.db")
