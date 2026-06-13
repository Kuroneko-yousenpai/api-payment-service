import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://app:secret@localhost:5432/payment_api")
DATABASE_URL_SYNC: str = os.getenv("DATABASE_URL_SYNC", "postgresql://app:secret@localhost:5432/payment_api")
SECRET_KEY: str = os.getenv("SECRET_KEY", "gfdmhghif38yrf9ew0jkf32")
JWT_SECRET: str = os.getenv("JWT_SECRET", "super-secret-jwt-key")
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
