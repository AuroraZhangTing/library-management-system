import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    """Create a new openGauss connection."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "bookdb"),
        user=os.getenv("DB_USER", "gaussdb"),
        password=os.getenv("DB_PASSWORD", "OpenGauss@123"),
    )
