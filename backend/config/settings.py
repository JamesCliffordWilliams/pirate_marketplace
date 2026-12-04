import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY is not set.")
    DATABASE_URL = os.getenv("DATABASE_URL", "")
