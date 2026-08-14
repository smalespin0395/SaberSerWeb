import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "saber-ser-clave-local"
)

DATABASE_URL = os.environ.get("DATABASE_URL")